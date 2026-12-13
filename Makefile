# dbt CI and data contracts: common commands. Run `make help` for the list.

# Load .env (if present) and pass every variable on to dbt, psql and Python.
-include .env
export

DBT    := uv run dbt
DBT_FLAGS := --project-dir dbt --profiles-dir dbt
PY_SRC := src tests

.PHONY: help setup db test lint format dbt-debug clean

help:  ## Show this help
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-14s %s\n", $$1, $$2}'

setup:  ## Install Python 3.12 dependencies (dbt included) and create .env
	uv sync --python 3.12
	@test -f .env || cp .env.example .env

db:  ## Create the local Postgres database if it does not exist yet
	@psql -d postgres -tAc "select 1 from pg_database where datname = '$(PGDATABASE)'" | grep -q 1 \
		|| createdb $(PGDATABASE)
	uv run sadc-wdi check-db

test:  ## Run the Python tests
	uv run pytest

lint:  ## Lint and type-check the Python code
	uv run ruff check $(PY_SRC)
	uv run ruff format --check $(PY_SRC)
	uv run mypy

format:  ## Auto-format the Python code
	uv run ruff check --fix $(PY_SRC)
	uv run ruff format $(PY_SRC)

dbt-debug:  ## Check that dbt can reach the database
	$(DBT) debug $(DBT_FLAGS)

clean:  ## Remove dbt build output and caches
	$(DBT) clean $(DBT_FLAGS)
	rm -rf .pytest_cache .mypy_cache .ruff_cache
