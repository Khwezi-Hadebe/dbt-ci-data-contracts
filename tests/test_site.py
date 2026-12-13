from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from sadc_wdi.site.project_summary import summarise_manifest, summarise_run_results
from sadc_wdi.site.render import render_index, to_card, write_site
from sadc_wdi.site.scorecard import ScorecardRow, format_change, format_value, range_position


def model_node(name: str, enforced: bool, **extra: Any) -> dict[str, Any]:
    return {
        "resource_type": "model",
        "name": name,
        "alias": name,
        "schema": "analytics_marts",
        "description": f"{name} description",
        "contract": {"enforced": enforced},
        "constraints": extra.get("constraints", []),
        "columns": extra.get("columns", {}),
    }


MANIFEST: dict[str, Any] = {
    "metadata": {"dbt_version": "1.12.8"},
    "nodes": {
        "model.p.stg_a": model_node("stg_a", enforced=False),
        "model.p.sa_vs_sadc_scorecard": model_node(
            "sa_vs_sadc_scorecard",
            enforced=True,
            constraints=[{"type": "check"}],
            columns={
                "indicator_code": {"constraints": [{"type": "primary_key"}]},
                "sa_rank": {"constraints": []},
                "sa_position": {"constraints": [{"type": "not_null"}, {"type": "check"}]},
            },
        ),
        "test.p.not_null_x": {"resource_type": "test"},
        "test.p.unique_x": {"resource_type": "test"},
    },
    "unit_tests": {"unit_test.p.one": {}},
}


def scorecard_row(**overrides: Any) -> ScorecardRow:
    values: dict[str, Any] = {
        "indicator_code": "SL.UEM.TOTL.ZS",
        "short_name": "Unemployment rate",
        "theme": "Labour",
        "unit": "percent_share",
        "better_direction": "lower",
        "latest_year": 2024,
        "sa_value": Decimal("32.3"),
        "sadc_median": Decimal("6.7"),
        "sadc_min": Decimal("1.6"),
        "sadc_max": Decimal("34.6"),
        "countries_reporting": 15,
        "sa_rank": 14,
        "sa_position": "worse than median",
        "sa_change_over_10_years": Decimal("7.4"),
    }
    return ScorecardRow(**{**values, **overrides})


def test_manifest_summary_counts_models_tests_and_constraints() -> None:
    summary = summarise_manifest(MANIFEST)

    assert summary.model_count == 2
    assert summary.data_test_count == 2
    assert summary.unit_test_count == 1
    assert [m.name for m in summary.contracted_models] == ["sa_vs_sadc_scorecard"]
    assert summary.contracted_models[0].constraint_counts == {
        "check": 2,
        "not_null": 1,
        "primary_key": 1,
    }
    assert summary.scorecard_relation == ("analytics_marts", "sa_vs_sadc_scorecard")


def test_run_results_summary_counts_passes_and_failures() -> None:
    run_results = {
        "metadata": {"generated_at": "2026-12-13T08:00:00Z"},
        "results": [{"status": s} for s in ("success", "pass", "pass", "fail", "skipped")],
    }

    build = summarise_run_results(run_results)

    assert (build.passed, build.failed, build.skipped) == (3, 1, 1)
    assert not build.succeeded


@pytest.mark.parametrize(
    ("value", "unit", "expected"),
    [
        (Decimal("32.345"), "percent_share", "32.3%"),
        (Decimal("5715.49"), "usd", "$5,715"),
        (Decimal("66.31"), "years", "66.3 yrs"),
        (Decimal("64007187"), "people", "64.0 m"),
        (Decimal("54.1"), "index", "54.1"),
        (None, "usd", "n/a"),
    ],
)
def test_format_value(value: Decimal | None, unit: str, expected: str) -> None:
    assert format_value(value, unit) == expected


def test_format_change_puts_the_sign_first() -> None:
    assert format_change(Decimal("7.4"), "percent_share") == "+7.4 pp"
    assert format_change(Decimal("-439.5"), "usd") == "-$440"


def test_range_position_handles_a_zero_width_range() -> None:
    assert range_position(Decimal(5), Decimal(0), Decimal(10)) == 50.0
    assert range_position(Decimal(3), Decimal(3), Decimal(3)) == 50.0


def test_unranked_indicators_say_how_many_countries_reported() -> None:
    card = to_card(scorecard_row(sa_rank=None, better_direction="none", sa_position="not ranked"))

    assert card.rank_text == "15 reporting"
    assert card.tone == "neutral"


def test_rendered_page_shows_scorecard_and_contracts() -> None:
    html = render_index(summarise_manifest(MANIFEST), None, [scorecard_row()], "https://x.test")

    assert "Unemployment rate" in html
    assert "Rank 14 of 15" in html
    assert "sa_vs_sadc_scorecard" in html
    assert "—" not in html  # no em dashes in UI text


def test_rendered_page_has_an_empty_state_without_scorecard_rows() -> None:
    html = render_index(summarise_manifest(MANIFEST), None, [], "https://x.test")

    assert "No scorecard rows yet" in html


def test_write_site_copies_css_and_dbt_docs(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    for name in ("index.html", "manifest.json", "catalog.json"):
        (target / name).write_text("{}")

    write_site("<html></html>", tmp_path / "dist", target)

    assert (tmp_path / "dist" / "tokens.css").exists()
    assert (tmp_path / "dist" / "dbt-docs" / "manifest.json").exists()
