"""Command line entry point: `uv run sadc-wdi <command>`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import psycopg

from sadc_wdi import reference
from sadc_wdi.config import RAW_DATA_DIR, load_database_settings
from sadc_wdi.download import download_all
from sadc_wdi.loader import load_all
from sadc_wdi.worldbank import WorldBankClient, build_http_client

DEFAULT_START_YEAR = 2000
DEFAULT_END_YEAR = 2024


def check_database() -> int:
    """Connect to Postgres and print the server version."""
    settings = load_database_settings()
    with psycopg.connect(settings.conninfo()) as conn:
        row = conn.execute("select version()").fetchone()
    print(f"Connected to {settings.dbname}: {row[0] if row else 'unknown version'}")
    return 0


def download(raw_dir: Path, start_year: int, end_year: int) -> int:
    countries = reference.sadc_country_codes()
    indicators = reference.indicator_codes()
    print(
        f"Downloading {len(indicators)} indicators for {len(countries)} SADC countries, "
        f"{start_year} to {end_year}"
    )
    with build_http_client() as http:
        counts = download_all(
            WorldBankClient(http), countries, indicators, start_year, end_year, raw_dir
        )
    _print_counts("Wrote", counts)
    return 0


def load(raw_dir: Path) -> int:
    counts = load_all(load_database_settings().conninfo(), raw_dir)
    _print_counts("Loaded", counts)
    return 0


def _print_counts(verb: str, counts: dict[str, int]) -> None:
    for table, count in counts.items():
        print(f"{verb} {count:>6} rows  {table}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sadc-wdi", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check-db", help="Check the Postgres connection")

    download_cmd = commands.add_parser("download", help="Download World Bank data to CSV")
    download_cmd.add_argument("--start-year", type=int, default=DEFAULT_START_YEAR)
    download_cmd.add_argument("--end-year", type=int, default=DEFAULT_END_YEAR)
    download_cmd.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR)

    load_cmd = commands.add_parser("load", help="Load the raw CSV files into Postgres")
    load_cmd.add_argument("--raw-dir", type=Path, default=RAW_DATA_DIR)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    match args.command:
        case "check-db":
            return check_database()
        case "download":
            return download(args.raw_dir, args.start_year, args.end_year)
        case "load":
            return load(args.raw_dir)
    return 1


if __name__ == "__main__":
    sys.exit(main())
