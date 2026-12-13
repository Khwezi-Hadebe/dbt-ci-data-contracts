"""Summarise dbt artifacts (manifest.json, run_results.json) for the docs landing page."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any

SCORECARD_MODEL = "sa_vs_sadc_scorecard"


@dataclass(frozen=True)
class ContractedModel:
    name: str
    description: str
    column_count: int
    constraint_counts: dict[str, int]  # constraint type -> how many, e.g. {"check": 2}


@dataclass(frozen=True)
class ProjectSummary:
    dbt_version: str
    model_count: int
    data_test_count: int
    unit_test_count: int
    contracted_models: list[ContractedModel]
    scorecard_relation: tuple[str, str] | None  # (schema, table) of the scorecard


@dataclass(frozen=True)
class BuildSummary:
    finished_at: str
    passed: int
    failed: int
    skipped: int

    @property
    def succeeded(self) -> bool:
        return self.failed == 0


def _constraint_counts(node: dict[str, Any]) -> dict[str, int]:
    counts: Counter[str] = Counter(c["type"] for c in node.get("constraints", []))
    for column in node.get("columns", {}).values():
        counts.update(c["type"] for c in column.get("constraints", []))
    return dict(sorted(counts.items()))


def summarise_manifest(manifest: dict[str, Any]) -> ProjectSummary:
    nodes = manifest["nodes"].values()
    models = [n for n in nodes if n["resource_type"] == "model"]
    contracted = [
        ContractedModel(
            name=m["name"],
            description=m.get("description", "").strip(),
            column_count=len(m.get("columns", {})),
            constraint_counts=_constraint_counts(m),
        )
        for m in sorted(models, key=lambda m: m["name"])
        if m.get("contract", {}).get("enforced")
    ]
    scorecard = next((m for m in models if m["name"] == SCORECARD_MODEL), None)
    return ProjectSummary(
        dbt_version=manifest["metadata"]["dbt_version"],
        model_count=len(models),
        data_test_count=sum(1 for n in nodes if n["resource_type"] == "test"),
        unit_test_count=len(manifest.get("unit_tests", {})),
        contracted_models=contracted,
        scorecard_relation=(scorecard["schema"], scorecard["alias"]) if scorecard else None,
    )


def summarise_run_results(run_results: dict[str, Any]) -> BuildSummary:
    statuses = Counter(result["status"] for result in run_results["results"])
    return BuildSummary(
        finished_at=run_results["metadata"]["generated_at"],
        passed=statuses["success"] + statuses["pass"],
        failed=statuses["error"] + statuses["fail"],
        skipped=statuses["skipped"],
    )
