#!/usr/bin/env bash
# Slim CI: build and test only the models a pull request changed, plus everything downstream.
#
# Usage: scripts/ci_slim_build.sh [STATE_DIR]
#   STATE_DIR holds the production manifest.json (default: prod-state). Without it the
#   script falls back to a full `dbt build`, which is what happens on the very first PR.
#
# Steps when a production manifest exists:
#   1. Fail if a contracted model has a breaking change (removed column, changed type,
#      removed constraint). dbt only warns for unversioned models, so CI promotes it.
#   2. Build, without tests, the unchanged parents of anything step 3 builds (the `@`
#      selector: changed models, their children, and all of their parents). CI runs
#      against a throwaway Postgres, so production tables are not there to defer to.
#   3. Build and test the changed models and everything downstream of them.
set -euo pipefail

STATE_DIR="$(cd "${1:-prod-state}" 2>/dev/null && pwd || true)"
DBT=(uv run dbt --warn-error-options '{"error": ["UnversionedBreakingChange"]}')
FLAGS=(--project-dir dbt --profiles-dir dbt)

if [[ -z "${STATE_DIR}" || ! -f "${STATE_DIR}/manifest.json" ]]; then
    echo "No production manifest found: running a full build."
    "${DBT[@]}" build "${FLAGS[@]}"
    exit 0
fi

STATE=(--state "${STATE_DIR}")

echo "== Checking contracted models for breaking changes"
"${DBT[@]}" ls "${FLAGS[@]}" "${STATE[@]}" --select state:modified --resource-type model

echo "== Changed nodes and their children"
CHANGED="$("${DBT[@]}" ls "${FLAGS[@]}" "${STATE[@]}" --select state:modified+ \
    --resource-type model --resource-type seed --output name --quiet)"
if [[ -z "${CHANGED}" ]]; then
    echo "No models or seeds changed: nothing to build."
    exit 0
fi
echo "${CHANGED}"
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    {
        echo "### Slim CI: models built and tested"
        echo '```'
        echo "${CHANGED}"
        echo '```'
    } >>"${GITHUB_STEP_SUMMARY}"
fi

echo "== Building unchanged parents (no tests)"
"${DBT[@]}" build "${FLAGS[@]}" "${STATE[@]}" \
    --select @state:modified --exclude state:modified+ \
    --resource-type seed --resource-type model

echo "== Building and testing changed models and their children"
"${DBT[@]}" build "${FLAGS[@]}" "${STATE[@]}" --select state:modified+
