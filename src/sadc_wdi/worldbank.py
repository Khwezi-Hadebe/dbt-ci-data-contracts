"""Small client for the public World Bank Indicators API (v2, no key needed).

Docs: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392

Every response is a two element JSON array: `[page_info, rows]`. The parsing helpers
below are pure functions so they can be tested without the network.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import httpx

BASE_URL = "https://api.worldbank.org/v2"
PAGE_SIZE = 1000


@dataclass(frozen=True)
class Observation:
    country_iso3: str
    indicator_code: str
    year: str
    value: str  # kept as text in the raw layer; dbt staging casts it
    obs_status: str


@dataclass(frozen=True)
class Country:
    iso3: str
    iso2: str
    name: str
    region: str
    income_level: str
    lending_type: str
    capital_city: str
    longitude: str
    latitude: str


@dataclass(frozen=True)
class Indicator:
    indicator_code: str
    name: str
    unit: str
    source_note: str
    source_organization: str


class WorldBankError(RuntimeError):
    """The API returned an error message instead of data."""


def _split_response(payload: Any) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Return (page_info, rows) and raise if the API sent back an error message."""
    if not isinstance(payload, list) or not payload:
        raise WorldBankError(f"Unexpected response shape: {payload!r:.200}")
    page_info = payload[0]
    if "message" in page_info:
        raise WorldBankError(str(page_info["message"]))
    rows = payload[1] if len(payload) > 1 and payload[1] is not None else []
    return page_info, rows


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def parse_observation(row: dict[str, Any]) -> Observation:
    return Observation(
        country_iso3=_text(row["countryiso3code"]),
        indicator_code=_text(row["indicator"]["id"]),
        year=_text(row["date"]),
        value=_text(row["value"]),
        obs_status=_text(row.get("obs_status")),
    )


def parse_country(row: dict[str, Any]) -> Country:
    return Country(
        iso3=_text(row["id"]),
        iso2=_text(row["iso2Code"]),
        name=_text(row["name"]),
        region=_text(row["region"]["value"]),
        income_level=_text(row["incomeLevel"]["value"]),
        lending_type=_text(row["lendingType"]["value"]),
        capital_city=_text(row["capitalCity"]),
        longitude=_text(row["longitude"]),
        latitude=_text(row["latitude"]),
    )


def parse_indicator(row: dict[str, Any]) -> Indicator:
    return Indicator(
        indicator_code=_text(row["id"]),
        name=_text(row["name"]),
        unit=_text(row.get("unit")),
        source_note=_text(row.get("sourceNote")),
        source_organization=_text(row.get("sourceOrganization")),
    )


class WorldBankClient:
    """Fetches countries, indicator metadata and observations, following pagination."""

    def __init__(self, http: httpx.Client, attempts: int = 4, backoff_seconds: float = 2.0) -> None:
        self._http = http
        self._attempts = attempts
        self._backoff_seconds = backoff_seconds

    def _get_json(self, url: str, params: dict[str, str]) -> Any:
        """GET with retries on timeouts and server errors, backing off between attempts."""
        for attempt in range(1, self._attempts + 1):
            try:
                response = self._http.get(url, params=params)
                if response.status_code < 500:
                    response.raise_for_status()
                    return response.json()
                error: Exception = httpx.HTTPStatusError(
                    f"Server error {response.status_code}",
                    request=response.request,
                    response=response,
                )
            except httpx.TimeoutException as exc:
                error = exc
            if attempt == self._attempts:
                raise error
            time.sleep(self._backoff_seconds * attempt)
        raise AssertionError("unreachable")

    def _paged_rows(self, path: str, params: dict[str, str]) -> Iterator[dict[str, Any]]:
        page = 1
        while True:
            query = {**params, "format": "json", "per_page": str(PAGE_SIZE), "page": str(page)}
            page_info, rows = _split_response(self._get_json(f"{BASE_URL}/{path}", query))
            yield from rows
            if page >= int(page_info.get("pages", 1)):
                return
            page += 1

    def countries(self, iso3_codes: list[str]) -> list[Country]:
        rows = self._paged_rows(f"country/{';'.join(iso3_codes)}", {})
        return [parse_country(row) for row in rows]

    def indicator(self, indicator_code: str) -> Indicator:
        rows = list(self._paged_rows(f"indicator/{indicator_code}", {}))
        if not rows:
            raise WorldBankError(f"Unknown indicator {indicator_code}")
        return parse_indicator(rows[0])

    def observations(
        self, indicator_code: str, iso3_codes: list[str], start_year: int, end_year: int
    ) -> list[Observation]:
        path = f"country/{';'.join(iso3_codes)}/indicator/{indicator_code}"
        rows = self._paged_rows(path, {"date": f"{start_year}:{end_year}"})
        return [parse_observation(row) for row in rows]


def build_http_client(timeout_seconds: float = 60.0) -> httpx.Client:
    """HTTP client with retries on connection errors (the API is occasionally slow)."""
    transport = httpx.HTTPTransport(retries=3)
    return httpx.Client(
        transport=transport,
        timeout=timeout_seconds,
        headers={"User-Agent": "sadc-wdi-portfolio-loader"},
        follow_redirects=True,
    )
