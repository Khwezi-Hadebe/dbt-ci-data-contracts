"""Read the SA vs SADC scorecard mart and shape it for display."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

import psycopg
from psycopg import sql
from psycopg.rows import class_row


@dataclass(frozen=True)
class ScorecardRow:
    indicator_code: str
    short_name: str
    theme: str
    unit: str
    better_direction: str
    latest_year: int
    sa_value: Decimal
    sadc_median: Decimal
    sadc_min: Decimal
    sadc_max: Decimal
    countries_reporting: int
    sa_rank: int | None
    sa_position: str
    sa_change_over_10_years: Decimal | None


SCORECARD_COLUMNS = [
    "indicator_code",
    "short_name",
    "theme",
    "unit",
    "better_direction",
    "latest_year",
    "sa_value",
    "sadc_median",
    "sadc_min",
    "sadc_max",
    "countries_reporting",
    "sa_rank",
    "sa_position",
    "sa_change_over_10_years",
]


def fetch_scorecard(conninfo: str, schema: str, table: str) -> list[ScorecardRow]:
    query = sql.SQL("select {} from {}.{} order by theme, short_name").format(
        sql.SQL(", ").join(sql.Identifier(c) for c in SCORECARD_COLUMNS),
        sql.Identifier(schema),
        sql.Identifier(table),
    )
    with psycopg.connect(conninfo) as conn, conn.cursor(row_factory=class_row(ScorecardRow)) as cur:
        return cur.execute(query).fetchall()


def format_value(value: Decimal | None, unit: str) -> str:
    """Format a value in its unit, for example 32.3%, $5,716, 66.3 yrs or 64.0 m."""
    if value is None:
        return "n/a"
    number = float(value)
    match unit:
        case "percent_share" | "percent_change":
            return f"{number:.1f}%"
        case "usd":
            return f"${number:,.0f}"
        case "years":
            return f"{number:.1f} yrs"
        case "people":
            return f"{number / 1_000_000:.1f} m"
        case _:
            return f"{number:.1f}"


def format_change(value: Decimal | None, unit: str) -> str:
    """Format a change with an explicit sign; percentages change in percentage points."""
    if value is None:
        return "n/a"
    sign = "+" if value > 0 else "-" if value < 0 else ""
    if unit in ("percent_share", "percent_change"):
        return f"{sign}{abs(float(value)):.1f} pp"
    return sign + format_value(abs(value), unit)


def range_position(value: Decimal, low: Decimal, high: Decimal) -> float:
    """Where `value` sits between `low` and `high`, as a percentage from 0 to 100."""
    if high == low:
        return 50.0
    return round(float((value - low) / (high - low)) * 100, 1)
