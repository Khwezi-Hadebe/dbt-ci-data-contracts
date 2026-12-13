"""The raw layer on disk: one CSV per raw table, columns named after the dataclass fields."""

from __future__ import annotations

import csv
from collections.abc import Sequence
from dataclasses import astuple, dataclass, fields
from pathlib import Path

from sadc_wdi.worldbank import Country, Indicator, Observation

RecordType = type[Observation] | type[Country] | type[Indicator]
Record = Observation | Country | Indicator


@dataclass(frozen=True)
class RawTable:
    """A raw table: its name in Postgres, its CSV file and the record type it holds."""

    name: str
    record_type: RecordType

    @property
    def file_name(self) -> str:
        return f"{self.name}.csv"

    @property
    def columns(self) -> list[str]:
        return [field.name for field in fields(self.record_type)]


OBSERVATIONS = RawTable("wdi_observations", Observation)
COUNTRIES = RawTable("wdi_countries", Country)
INDICATORS = RawTable("wdi_indicators", Indicator)
RAW_TABLES = (OBSERVATIONS, COUNTRIES, INDICATORS)


def write_records(path: Path, table: RawTable, records: Sequence[Record]) -> int:
    """Write `records` as CSV with a header row; return the number of rows written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(table.columns)
        writer.writerows(astuple(record) for record in records)
    return len(records)


def read_rows(path: Path, table: RawTable) -> list[tuple[str, ...]]:
    """Read a raw CSV back as tuples, checking that the header matches the table."""
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader, [])
        if header != table.columns:
            raise ValueError(f"{path.name}: expected columns {table.columns}, found {header}")
        return [tuple(row) for row in reader]
