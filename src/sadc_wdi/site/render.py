"""Render the static landing page that sits in front of the published dbt docs."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

from sadc_wdi.site.project_summary import BuildSummary, ProjectSummary
from sadc_wdi.site.scorecard import ScorecardRow, format_change, format_value, range_position

STATIC_DIR = Path(__file__).parent / "static"
DBT_DOCS_FILES = ("index.html", "manifest.json", "catalog.json")

POSITION_TONE = {
    "better than median": "good",
    "worse than median": "bad",
    "at median": "neutral",
    "not ranked": "neutral",
}


@dataclass(frozen=True)
class ScorecardCard:
    """One scorecard row, pre-formatted for the template."""

    short_name: str
    theme: str
    latest_year: int
    sa_value: str
    sadc_median: str
    sadc_min: str
    sadc_max: str
    rank_text: str
    position: str
    tone: str
    change_10y: str
    sa_marker_pct: float
    median_marker_pct: float
    direction_hint: str


def to_card(row: ScorecardRow) -> ScorecardCard:
    rank_text = (
        f"Rank {row.sa_rank} of {row.countries_reporting}"
        if row.sa_rank is not None
        else f"{row.countries_reporting} reporting"
    )
    direction_hint = {"higher": "Higher is better", "lower": "Lower is better"}.get(
        row.better_direction, "Context indicator"
    )
    return ScorecardCard(
        short_name=row.short_name,
        theme=row.theme,
        latest_year=row.latest_year,
        sa_value=format_value(row.sa_value, row.unit),
        sadc_median=format_value(row.sadc_median, row.unit),
        sadc_min=format_value(row.sadc_min, row.unit),
        sadc_max=format_value(row.sadc_max, row.unit),
        rank_text=rank_text,
        position=row.sa_position,
        tone=POSITION_TONE.get(row.sa_position, "neutral"),
        change_10y=format_change(row.sa_change_over_10_years, row.unit),
        sa_marker_pct=range_position(row.sa_value, row.sadc_min, row.sadc_max),
        median_marker_pct=range_position(row.sadc_median, row.sadc_min, row.sadc_max),
        direction_hint=direction_hint,
    )


def render_index(
    project: ProjectSummary,
    build: BuildSummary | None,
    scorecard: list[ScorecardRow],
    repo_url: str,
) -> str:
    env = Environment(
        loader=PackageLoader("sadc_wdi.site", "templates"),
        autoescape=select_autoescape(["html", "j2"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    cards = [to_card(row) for row in scorecard]
    return env.get_template("index.html.j2").render(
        project=project,
        build=build,
        cards=cards,
        better_count=sum(1 for c in cards if c.tone == "good"),
        ranked_count=sum(1 for c in cards if c.tone in ("good", "bad")),
        repo_url=repo_url,
    )


def write_site(index_html: str, out_dir: Path, dbt_target_dir: Path) -> None:
    """Write the landing page, its CSS, and a copy of the dbt docs under dbt-docs/."""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(index_html, encoding="utf-8")
    for css in STATIC_DIR.glob("*.css"):
        shutil.copy2(css, out_dir / css.name)

    docs_dir = out_dir / "dbt-docs"
    docs_dir.mkdir(exist_ok=True)
    for name in DBT_DOCS_FILES:
        source = dbt_target_dir / name
        if not source.exists():
            raise FileNotFoundError(f"{source} is missing. Run `dbt docs generate` first.")
        shutil.copy2(source, docs_dir / name)
