# dbt CI and data contracts: SADC development indicators

A dbt Core project on PostgreSQL that turns World Bank development indicators for the 16 SADC member states into tested, contract-enforced tables. Every pull request runs a slim CI build of only the changed models, and the generated dbt docs are published to GitHub Pages.

> Work in progress. This README grows with each milestone.

## The problem

Analysts in South Africa keep comparing the country with its neighbours on unemployment, electricity access, growth and inequality. The numbers usually live in a spreadsheet that someone refreshes by hand, and nothing stops a column being renamed or a unit changing quietly. I want to show how I would run that as a small analytics engineering project: the tables people depend on have contracts, every change is tested before it merges, and the documentation is always current.

## Status

| Milestone | What it adds | State |
|---|---|---|
| 1 | Project skeleton, uv, dbt profile, Makefile | done |
| 2 | World Bank download and load, staging models | planned |
| 3 | Marts with enforced contracts, tests, unit tests | planned |
| 4 | GitHub Actions slim CI, docs site on GitHub Pages | planned |
| 5 | Results, final README, next steps | planned |

## Tech stack

- dbt Core 1.12 with the dbt-postgres adapter (SQL and YAML)
- PostgreSQL 17 locally, a Postgres 17 service container in CI
- Python 3.12 managed with uv for the loader and tooling
- GitHub Actions for CI, GitHub Pages for the docs

## Run it locally

You need PostgreSQL running locally and [uv](https://docs.astral.sh/uv/) installed.

```bash
make setup      # install dependencies, create .env from .env.example
# edit .env so PGUSER/PGPASSWORD match your local Postgres
make db         # create the dbt_ci_data_contracts database and test the connection
make dbt-debug  # check that dbt can connect
make test lint  # Python tests, ruff and mypy
```

## Database

| Name | What it holds |
|---|---|
| `dbt_ci_data_contracts` (local Postgres) | Raw World Bank data and every dbt schema |
