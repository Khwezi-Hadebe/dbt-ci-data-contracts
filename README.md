# dbt CI and data contracts: SADC development indicators

A dbt Core project on PostgreSQL that turns World Bank development indicators for the 16 SADC member states into tested, contract-enforced tables. Every pull request runs a slim CI build of only the changed models, and the generated dbt docs are published to GitHub Pages.

> Work in progress. This README grows with each milestone.

## The problem

Analysts in South Africa keep comparing the country with its neighbours on unemployment, electricity access, growth and inequality. The numbers usually live in a spreadsheet that someone refreshes by hand, and nothing stops a column being renamed or a unit changing quietly. I want to show how I would run that as a small analytics engineering project: the tables people depend on have contracts, every change is tested before it merges, and the documentation is always current.

## Status

| Milestone | What it adds | State |
|---|---|---|
| 1 | Project skeleton, uv, dbt profile, Makefile | done |
| 2 | World Bank download and load, staging models | done |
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
make data       # download World Bank data to data/raw and load it into the raw schema
make build      # dbt seed, run and test
make test lint  # Python tests, ruff, mypy and sqlfluff
```

## Data

The source is the [World Bank Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392) (public, no key). `make download` fetches 12 indicators for the 16 SADC member states from 2000 to 2024 (about 4,800 rows) into `data/raw/`, which is git-ignored. The indicator list and the country list are the dbt seeds in `dbt/seeds/`, so one CSV row controls both what is downloaded and how it is documented.

The raw tables keep every value as text, the way it arrived, with a `_loaded_at` timestamp. dbt does the typing in the staging layer, and `make freshness` warns if the raw data is older than 35 days.

## Database

| Name | What it holds |
|---|---|
| `dbt_ci_data_contracts` (local Postgres) | All project data |
| schema `raw` | World Bank tables as downloaded, loaded by `sadc-wdi load` |
| schema `dev_reference` | dbt seeds: SADC members and the indicator catalogue |
| schema `dev_staging` | Typed staging views |
