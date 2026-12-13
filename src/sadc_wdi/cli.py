"""Command line entry point: `uv run sadc-wdi <command>`."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import psycopg

from sadc_wdi import reference
from sadc_wdi.config import DBT_DIR, PROJECT_ROOT, RAW_DATA_DIR, load_database_settings
from sadc_wdi.download import download_all
from sadc_wdi.loader import load_all
from sadc_wdi.site.project_summary import summarise_manifest, summarise_run_results
from sadc_wdi.site.render import render_index, write_site
from sadc_wdi.site.scorecard import fetch_scorecard
from sadc_wdi.worldbank import WorldBankClient, build_http_client

DEFAULT_START_YEAR = 2000
DEFAULT_END_YEAR = 2024
DEFAULT_REPO_URL = "https://github.com/Khwezi-Hadebe/dbt-ci-data-contracts"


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


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def build_site(target_dir: Path, build_results: Path, out_dir: Path) -> int:
    """Render the landing page from dbt artifacts and the scorecard mart, then copy the docs."""
    project = summarise_manifest(_read_json(target_dir / "manifest.json"))
    build = summarise_run_results(_read_json(build_results)) if build_results.exists() else None
    scorecard = []
    if project.scorecard_relation is not None:
        schema, table = project.scorecard_relation
        scorecard = fetch_scorecard(load_database_settings().conninfo(), schema, table)

    repo = os.environ.get("GITHUB_REPOSITORY")
    repo_url = f"https://github.com/{repo}" if repo else DEFAULT_REPO_URL
    write_site(render_index(project, build, scorecard, repo_url), out_dir, target_dir)
    print(f"Wrote {out_dir / 'index.html'} with {len(scorecard)} scorecard rows")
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

    site_cmd = commands.add_parser("site", help="Build the docs landing page into site/dist")
    site_cmd.add_argument("--target-dir", type=Path, default=DBT_DIR / "target")
    site_cmd.add_argument(
        "--build-results",
        type=Path,
        default=DBT_DIR / "target" / "build_run_results.json",
        help="run_results.json saved from `dbt build` (docs generate overwrites the original)",
    )
    site_cmd.add_argument("--out", type=Path, default=PROJECT_ROOT / "site" / "dist")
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
        case "site":
            return build_site(args.target_dir, args.build_results, args.out)
    return 1


if __name__ == "__main__":
    sys.exit(main())
