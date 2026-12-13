"""Download the SADC countries, indicator metadata and observations into data/raw."""

from __future__ import annotations

from pathlib import Path

from sadc_wdi.raw_files import COUNTRIES, INDICATORS, OBSERVATIONS, write_records
from sadc_wdi.worldbank import Observation, WorldBankClient


def download_all(
    client: WorldBankClient,
    country_codes: list[str],
    indicator_codes: list[str],
    start_year: int,
    end_year: int,
    raw_dir: Path,
) -> dict[str, int]:
    """Fetch everything and write one CSV per raw table; return row counts per table."""
    countries = client.countries(country_codes)
    indicators = [client.indicator(code) for code in indicator_codes]

    observations: list[Observation] = []
    for code in indicator_codes:
        fetched = client.observations(code, country_codes, start_year, end_year)
        print(f"  {code:<20} {len(fetched):>5} rows")
        observations.extend(fetched)

    return {
        COUNTRIES.name: write_records(raw_dir / COUNTRIES.file_name, COUNTRIES, countries),
        INDICATORS.name: write_records(raw_dir / INDICATORS.file_name, INDICATORS, indicators),
        OBSERVATIONS.name: write_records(
            raw_dir / OBSERVATIONS.file_name, OBSERVATIONS, observations
        ),
    }
