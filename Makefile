# dbt CI and data contracts: common commands. Run `make help` for the list.

# Load .env (if present) and pass every variable on to dbt, psql and Python.
-include .env
export

DBT       := uv run dbt
DBT_FLAGS := --project-dir dbt --profiles-dir dbt
PY_SRC    := src tests

.PHONY: help setup db download load data test lint lint-sql format dbt-debug seed build \
        freshness all prod-state ci-slim docs docs-serve site clean

help:  ## Show this help
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-14s %s\n", $$1, $$2}'

setup:  ## Install Python 3.12 dependencies (dbt included) and create .env
	uv sync --python 3.12
	@test -f .env || cp .env.example .env

db:  ## Create the local Postgres database if it does not exist yet
	@psql -d postgres -tAc "select 1 from pg_database where datname = '$(PGDATABASE)'" | grep -q 1 \
		|| createdb $(PGDATABASE)
	uv run sadc-wdi check-db

download:  ## Download World Bank data for SADC countries into data/raw
	uv run sadc-wdi download

load:  ## Load data/raw into the raw schema in Postgres
	uv run sadc-wdi load

data: download load  ## Download and load in one step

test:  ## Run the Python tests
	uv run pytest

lint:  ## Lint and type-check the Python code, and lint the SQL
	uv run ruff check $(PY_SRC)
	uv run ruff format --check $(PY_SRC)
	uv run mypy
	$(MAKE) lint-sql

lint-sql:  ## Lint the dbt SQL with sqlfluff
	uv run sqlfluff lint dbt/models dbt/tests

format:  ## Auto-format the Python and SQL code
	uv run ruff check --fix $(PY_SRC)
	uv run ruff format $(PY_SRC)
	uv run sqlfluff fix dbt/models dbt/tests

dbt-debug:  ## Check that dbt can reach the database
	$(DBT) debug $(DBT_FLAGS)

seed:  ## Load the reference seeds
	$(DBT) seed $(DBT_FLAGS)

build:  ## Seed, run and test every dbt model (keeps a copy of the results for the site)
	$(DBT) build $(DBT_FLAGS)
	cp dbt/target/run_results.json dbt/target/build_run_results.json

freshness:  ## Check that the raw data was loaded recently
	$(DBT) source freshness $(DBT_FLAGS)

all: db data build  ## Everything from an empty database to tested marts

prod-state:  ## Save the current manifest as the "production" baseline for ci-slim
	DBT_TARGET=prod $(DBT) parse $(DBT_FLAGS)
	mkdir -p prod-state && cp dbt/target/manifest.json prod-state/manifest.json

ci-slim:  ## Run the pull request build locally: only models changed since prod-state
	DBT_TARGET=ci DBT_SCHEMA=ci scripts/ci_slim_build.sh prod-state

docs:  ## Generate the dbt docs (manifest and catalog)
	$(DBT) docs generate $(DBT_FLAGS)

docs-serve: docs  ## Serve the dbt docs on http://localhost:8080
	$(DBT) docs serve $(DBT_FLAGS) --port 8080

site: build docs  ## Build the GitHub Pages site into site/dist
	uv run sadc-wdi site

clean:  ## Remove dbt build output and caches
	$(DBT) clean $(DBT_FLAGS)
	rm -rf .pytest_cache .mypy_cache .ruff_cache site/dist prod-state
