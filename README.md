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
| 3 | Marts with enforced contracts, tests, unit tests | done |
| 4 | GitHub Actions slim CI, docs site on GitHub Pages | done |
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

## Models and contracts

| Layer | Models | Materialised as |
|---|---|---|
| Seeds | `sadc_member_states`, `indicator_catalogue` | tables in `<schema>_reference` |
| Staging | `stg_worldbank__observations`, `__countries`, `__indicators` | views |
| Intermediate | `int_sadc_observations`, `int_sadc_ranked_by_year` | views |
| Marts | `dim_country`, `dim_indicator`, `fct_indicator_annual`, `sa_vs_sadc_scorecard` | tables with enforced contracts |

Every mart has `contract: {enforced: true}`. That gives two layers of protection:

1. Before building, dbt compares the SQL's column names and types with the YAML. If someone renames `observed_value` or changes a type, the build stops with a clear error instead of shipping a different table.
2. dbt writes the constraints into the `create table` statement, so Postgres itself rejects bad rows: primary keys (including the composite key on the fact table), foreign keys from the fact and scorecard to the dimensions, not nulls, and check constraints such as `sa_rank between 1 and countries_reporting`.

On top of that there are 44 data tests (generics, three small custom generic tests so the project needs no packages, and two singular tests) and two dbt unit tests that check the ranking and scorecard logic on hand-written rows.

## CI and docs

- `.github/workflows/ci.yml` runs on every pull request: ruff, mypy, sqlfluff and pytest, then `scripts/ci_slim_build.sh`. The script fetches the production `manifest.json` from the published docs, fails on breaking changes to contracted models, and builds and tests only `state:modified+`.
- `.github/workflows/docs.yml` runs on every push to main and weekly: a full production build, `dbt docs generate`, and a landing page (`make site`), published to GitHub Pages.

Try the slim build locally:

```bash
make prod-state   # save today's manifest as the "production" baseline
# edit a model, for example dbt/models/intermediate/int_sadc_ranked_by_year.sql
make ci-slim      # builds and tests only that model and what depends on it
make site         # build the Pages site into site/dist and open site/dist/index.html
```

## Database

| Name | What it holds |
|---|---|
| `dbt_ci_data_contracts` (local Postgres) | All project data |
| schema `raw` | World Bank tables as downloaded, loaded by `sadc-wdi load` |
| schema `dev_reference` | dbt seeds: SADC members and the indicator catalogue |
| schema `dev_staging` | Typed staging views |
| schema `dev_intermediate` | Filtering and ranking views |
| schema `dev_marts` | Contracted dimension, fact and scorecard tables |
| schemas `ci_*` | Created by `make ci-slim` |
