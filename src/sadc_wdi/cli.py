"""Command line entry point: `uv run sadc-wdi <command>`."""

from __future__ import annotations

import argparse
import sys

import psycopg

from sadc_wdi.config import load_database_settings


def check_database() -> int:
    """Connect to Postgres and print the server version."""
    settings = load_database_settings()
    with psycopg.connect(settings.conninfo()) as conn:
        row = conn.execute("select version()").fetchone()
    print(f"Connected to {settings.dbname}: {row[0] if row else 'unknown version'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sadc-wdi", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check-db", help="Check the Postgres connection")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check-db":
        return check_database()
    return 1


if __name__ == "__main__":
    sys.exit(main())
