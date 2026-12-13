from typing import Any

import httpx
import pytest

from sadc_wdi.worldbank import (
    Observation,
    WorldBankClient,
    WorldBankError,
    parse_country,
    parse_observation,
)


def observation_row(country: str, year: str, value: float | None) -> dict[str, Any]:
    return {
        "indicator": {"id": "SL.UEM.TOTL.ZS", "value": "Unemployment"},
        "country": {"id": country[:2], "value": country},
        "countryiso3code": country,
        "date": year,
        "value": value,
        "obs_status": "",
    }


def test_parse_observation_keeps_missing_values_as_empty_text() -> None:
    parsed = parse_observation(observation_row("ZAF", "2024", None))

    assert parsed == Observation("ZAF", "SL.UEM.TOTL.ZS", "2024", "", "")


def test_parse_country_flattens_nested_fields() -> None:
    row = {
        "id": "ZAF",
        "iso2Code": "ZA",
        "name": "South Africa",
        "region": {"id": "SSF", "value": "Sub-Saharan Africa "},
        "incomeLevel": {"id": "UMC", "value": "Upper middle income"},
        "lendingType": {"id": "IBD", "value": "IBRD"},
        "capitalCity": "Pretoria",
        "longitude": "28.1871",
        "latitude": "-25.746",
    }

    country = parse_country(row)

    assert country.region == "Sub-Saharan Africa"
    assert country.income_level == "Upper middle income"


def test_observations_follow_every_page() -> None:
    pages = {
        "1": [{"page": 1, "pages": 2}, [observation_row("ZAF", "2024", 33.2)]],
        "2": [{"page": 2, "pages": 2}, [observation_row("BWA", "2024", 23.8)]],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert "country/ZAF;BWA/indicator/SL.UEM.TOTL.ZS" in request.url.path
        assert request.url.params["date"] == "2020:2024"
        return httpx.Response(200, json=pages[request.url.params["page"]])

    client = WorldBankClient(httpx.Client(transport=httpx.MockTransport(handler)))

    rows = client.observations("SL.UEM.TOTL.ZS", ["ZAF", "BWA"], 2020, 2024)

    assert [row.country_iso3 for row in rows] == ["ZAF", "BWA"]
    assert rows[0].value == "33.2"


def test_api_error_message_raises() -> None:
    error_body = [{"message": [{"id": "120", "value": "Invalid value"}]}]
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json=error_body))
    client = WorldBankClient(httpx.Client(transport=transport))

    with pytest.raises(WorldBankError, match="Invalid value"):
        client.indicator("NOT.A.CODE")


def test_server_errors_are_retried_then_succeed() -> None:
    calls = {"count": 0}
    body = [{"page": 1, "pages": 1}, [{"id": "SP.POP.TOTL", "name": "Population, total"}]]

    def handler(_: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(502) if calls["count"] == 1 else httpx.Response(200, json=body)

    client = WorldBankClient(
        httpx.Client(transport=httpx.MockTransport(handler)), backoff_seconds=0
    )

    assert client.indicator("SP.POP.TOTL").name == "Population, total"
    assert calls["count"] == 2


def test_server_errors_give_up_after_the_last_attempt() -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(503))
    client = WorldBankClient(httpx.Client(transport=transport), attempts=2, backoff_seconds=0)

    with pytest.raises(httpx.HTTPStatusError):
        client.indicator("SP.POP.TOTL")
