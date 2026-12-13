"""Read the dbt seed files that define what to download.

The seeds are the single source of truth: adding a row to `indicator_catalogue.csv`
both documents the indicator in dbt and makes the loader fetch it.
"""

from __future__ import annotations

import csv
from pathlib import Path

from sadc_wdi.config import SEEDS_DIR


def _read_column(path: Path, column: str) -> list[str]:
    with path.open(newline="", encoding="utf-8") as handle:
        return [row[column] for row in csv.DictReader(handle)]


def sadc_country_codes(seeds_dir: Path = SEEDS_DIR) -> list[str]:
    """ISO3 codes of the SADC member states, in seed order."""
    return _read_column(seeds_dir / "sadc_member_states.csv", "country_iso3")


def indicator_codes(seeds_dir: Path = SEEDS_DIR) -> list[str]:
    """World Bank indicator codes listed in the indicator catalogue."""
    return _read_column(seeds_dir / "indicator_catalogue.csv", "indicator_code")
