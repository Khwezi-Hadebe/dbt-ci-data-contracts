from pathlib import Path

import pytest

from sadc_wdi import reference
from sadc_wdi.raw_files import COUNTRIES, OBSERVATIONS, read_rows, write_records
from sadc_wdi.worldbank import Observation


def test_observations_round_trip_through_csv(tmp_path: Path) -> None:
    path = tmp_path / OBSERVATIONS.file_name
    records = [
        Observation("ZAF", "SL.UEM.TOTL.ZS", "2024", "33.168", ""),
        Observation("LSO", "SI.POV.GINI", "2017", "", ""),
    ]

    assert write_records(path, OBSERVATIONS, records) == 2
    assert read_rows(path, OBSERVATIONS) == [
        ("ZAF", "SL.UEM.TOTL.ZS", "2024", "33.168", ""),
        ("LSO", "SI.POV.GINI", "2017", "", ""),
    ]


def test_reading_a_file_with_the_wrong_header_fails(tmp_path: Path) -> None:
    path = tmp_path / "wdi_countries.csv"
    write_records(path, OBSERVATIONS, [])

    with pytest.raises(ValueError, match="expected columns"):
        read_rows(path, COUNTRIES)


def test_seeds_list_all_sadc_members_and_unique_indicators() -> None:
    countries = reference.sadc_country_codes()
    indicators = reference.indicator_codes()

    assert len(countries) == 16
    assert "ZAF" in countries
    assert len(indicators) == len(set(indicators))
