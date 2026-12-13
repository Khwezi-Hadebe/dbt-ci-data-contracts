"""Loader tests. They use a throwaway schema and skip when Postgres is not reachable."""

from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest

from sadc_wdi.config import load_database_settings
from sadc_wdi.loader import load_all
from sadc_wdi.raw_files import COUNTRIES, INDICATORS, OBSERVATIONS, write_records
from sadc_wdi.worldbank import Country, Indicator, Observation

TEST_SCHEMA = "raw_pytest"


@pytest.fixture
def conninfo() -> Iterator[str]:
    info = load_database_settings().conninfo()
    try:
        with psycopg.connect(info, connect_timeout=3):
            pass
    except psycopg.OperationalError:
        pytest.skip("Postgres is not reachable")
    yield info
    with psycopg.connect(info, autocommit=True) as conn:
        conn.execute(f"drop schema if exists {TEST_SCHEMA} cascade")


def write_sample_files(raw_dir: Path, observations: list[Observation]) -> None:
    country = Country("ZAF", "ZA", "South Africa", "SSA", "UMC", "IBRD", "Pretoria", "28", "-25")
    indicator = Indicator("SL.UEM.TOTL.ZS", "Unemployment", "", "", "ILO")
    write_records(raw_dir / COUNTRIES.file_name, COUNTRIES, [country])
    write_records(raw_dir / INDICATORS.file_name, INDICATORS, [indicator])
    write_records(raw_dir / OBSERVATIONS.file_name, OBSERVATIONS, observations)


def test_load_replaces_previous_rows(conninfo: str, tmp_path: Path) -> None:
    first = [Observation("ZAF", "SL.UEM.TOTL.ZS", str(year), "30", "") for year in (2022, 2023)]
    write_sample_files(tmp_path, first)
    load_all(conninfo, tmp_path, schema=TEST_SCHEMA)

    write_sample_files(tmp_path, [Observation("ZAF", "SL.UEM.TOTL.ZS", "2024", "", "")])
    counts = load_all(conninfo, tmp_path, schema=TEST_SCHEMA)

    with psycopg.connect(conninfo) as conn:
        rows = conn.execute(
            f"select year, value, _loaded_at is not null from {TEST_SCHEMA}.wdi_observations"
        ).fetchall()
    assert counts["wdi_observations"] == 1
    assert rows == [("2024", "", True)]


def test_missing_files_are_reported(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match=r"wdi_observations\.csv"):
        load_all("host=unused", tmp_path)
