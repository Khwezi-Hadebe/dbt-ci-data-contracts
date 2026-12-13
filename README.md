# dbt CI and data contracts: SADC development indicators

A dbt Core project on PostgreSQL that turns World Bank development indicators for the 16 SADC member states into tested tables with enforced contracts. Every pull request runs a slim CI build of only the changed models, breaking changes to contracted models fail the build, and the generated dbt docs are published to GitHub Pages.

![Docs landing page](docs/screenshots/landing-page.png)

## The problem

In South Africa, people keep comparing the country with its neighbours on unemployment, electricity access, growth and inequality. Policy briefs, investment decks and news articles all do it. The numbers usually sit in a spreadsheet that someone refreshes by hand, and nothing stops a column being renamed, a unit changing, or a join quietly dropping a country. The people reading the report find out last.

I built this project to show how I would run that kind of dataset as an analytics engineering team would:

- the tables people rely on have contracts, so their shape can't change by accident;
- every change is tested on a pull request before it merges, and CI only rebuilds what changed;
- the documentation is generated from the code and published on every merge, so it can't drift.

The data is real and the analysis is small on purpose. The engineering around it is the point.

## Architecture

```mermaid
flowchart LR
    WB[(World Bank<br>Indicators API)] -->|sadc-wdi download| CSV[data/raw/*.csv<br>git-ignored]
    CSV -->|sadc-wdi load| RAW[(Postgres<br>schema raw)]
    SEEDS[dbt seeds<br>SADC members,<br>indicator catalogue] -.->|which countries<br>and indicators| WB

    subgraph dbt [dbt Core on PostgreSQL]
        RAW --> STG[staging views<br>typed, renamed]
        SEEDS --> INT
        STG --> INT[intermediate views<br>SADC filter, ranks, medians]
        INT --> MARTS[marts with enforced contracts<br>dim_country, dim_indicator,<br>fct_indicator_annual, sa_vs_sadc_scorecard]
    end

    subgraph gha [GitHub Actions]
        PR[pull request] --> CI[lint, pytest,<br>contract check,<br>slim build state:modified+]
        MAIN[push to main / weekly] --> FULL[full build,<br>dbt docs generate,<br>landing page]
    end

    FULL --> PAGES[GitHub Pages<br>docs + manifest.json]
    PAGES -.->|production manifest| CI
```

The production manifest that slim CI compares against is the same `manifest.json` that the dbt docs need, so publishing the docs also publishes the CI baseline. There is no extra storage or third-party action.

## Tech stack

| Part | Tool |
|---|---|
| Transformations, tests, contracts, docs | dbt Core 1.12, dbt-postgres 1.11 (SQL and YAML) |
| Warehouse | PostgreSQL 17 (local install; a `postgres:17` service container in CI) |
| Loader and site builder | Python 3.12 with uv, httpx, psycopg 3, Jinja2 |
| Code quality | ruff, mypy (strict), pytest, sqlfluff |
| CI and hosting | GitHub Actions, GitHub Pages |

## Repository layout

```
dbt/
  models/staging/worldbank/   sources (with freshness) and typed staging views
  models/intermediate/        SADC filter, yearly ranks and medians, unit test
  models/marts/               contracted dims, fact and scorecard, unit test
  seeds/                      SADC members and the indicator catalogue
  tests/                      singular tests, plus generic/ for three small custom tests
src/sadc_wdi/
  worldbank.py                World Bank API client (pagination, retries)
  download.py, raw_files.py   download to CSV, one file per raw table
  loader.py                   load CSVs into the raw schema in one transaction
  site/                       landing page: artifact summary, scorecard query, template, tokens.css
scripts/ci_slim_build.sh      the pull request build, runnable locally
.github/workflows/            ci.yml (pull requests), docs.yml (main branch and weekly)
tests/                        pytest for the loader, client and site builder
```

## Run it locally

You need PostgreSQL running locally and [uv](https://docs.astral.sh/uv/). Everything else installs into the project's `.venv`.

```bash
make setup      # install dependencies (dbt included) and create .env from .env.example
# edit .env so PGUSER and PGPASSWORD match your local Postgres
make db         # create the dbt_ci_data_contracts database and test the connection
make data       # download World Bank data to data/raw (about a minute) and load it into raw
make build      # dbt seed, run and test: 57 nodes, about 5 seconds
make test lint  # pytest, ruff, mypy and sqlfluff
make site       # build the GitHub Pages site into site/dist, then open site/dist/index.html
make docs-serve # or browse the dbt docs on http://localhost:8080
```

To see slim CI and the contract check on your own machine:

```bash
make prod-state   # save today's manifest as the "production" baseline
# change a model, for example add a column to dbt/models/marts/dim_country.sql
make ci-slim      # checks contracts, then builds and tests only what changed and its children
```

`make help` lists every command.

## Data

The source is the [World Bank Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392). It is public, needs no key, and the data is licensed CC BY 4.0. `make download` fetches 12 indicators for the 16 SADC member states from 2000 to 2024 (4,800 rows) into `data/raw/`, which is git-ignored.

The two seeds in `dbt/seeds/` are the single source of truth for scope. A row in `indicator_catalogue.csv` adds an indicator to the download, documents it in dbt (theme, unit, which direction counts as better) and adds it to the scorecard.

The raw tables keep every value as text, exactly as it arrived, plus a `_loaded_at` timestamp. dbt does all the typing in staging, and `make freshness` warns when the raw data is more than 35 days old (errors after 95).

## Models, tests and contracts

| Layer | Models | Materialised as |
|---|---|---|
| Seeds | `sadc_member_states`, `indicator_catalogue` | tables in `<schema>_reference` |
| Staging | `stg_worldbank__observations`, `__countries`, `__indicators` | views |
| Intermediate | `int_sadc_observations`, `int_sadc_ranked_by_year` | views |
| Marts | `dim_country`, `dim_indicator`, `fct_indicator_annual`, `sa_vs_sadc_scorecard` | tables with enforced contracts |

Every mart has `contract: {enforced: true}`, which protects it in two ways:

1. Shape. Before building, dbt compares the SQL's column names and types with the YAML. If someone drops `change_from_previous` from the SQL, the build stops with a table that shows the mismatch.
2. Rows. dbt writes the constraints into the `create table` statement, so Postgres rejects bad rows itself. There are 15 constraints: primary keys (including the composite key on the fact table), foreign keys from the fact and scorecard to the dimensions, not nulls, and checks such as `country_iso3 ~ '^[A-Z]{3}$'` and `sa_rank between 1 and countries_reporting`.

Testing is layered:

| Kind | Count | Examples |
|---|---|---|
| Generic data tests | 42 | unique, not_null, relationships, accepted_values, plus custom `unique_combination_of_columns`, `value_between` and `row_count_equals` (so the project needs no packages) |
| Singular data tests | 2 | percentage shares stay between 0 and 100; every indicator has South African data |
| dbt unit tests | 2 | ranking respects "lower is better", ties share a rank, and medians are right; the scorecard picks South Africa's own latest year and the right 10 year comparison |
| Source freshness | 3 | raw tables loaded within 35 days |
| pytest | 28 | API pagination, retries and errors, CSV round trip, loader replaces rows (against a throwaway schema), site summary, formatting and rendering |

## How the pull request build works

`scripts/ci_slim_build.sh` is the whole pull request build, and it runs the same way on a laptop:

1. Contract check. `dbt ls --select state:modified --state prod-state` against the production manifest. If a contracted model lost a column, changed a type or lost a constraint, dbt reports a breaking change. dbt only warns about this for unversioned models, so CI promotes that one warning to an error with `--warn-error-options '{"error": ["UnversionedBreakingChange"]}'`.
2. Unchanged parents, no tests. CI uses a fresh Postgres container, so the production tables aren't there to `--defer` to. The script builds the unchanged parents of everything it is about to test (`@state:modified` minus `state:modified+`) without running their tests.
3. Changed models and children, with tests. `dbt build --select state:modified+`.

If no production manifest is published yet (the very first pull request), the script falls back to a full build.

## Results

CI. Changing one intermediate model makes slim CI build and test 12 nodes instead of the full 57. The run only covers that model, the scorecard downstream of it, their tests and the unit tests on both. On a project this size it saves seconds. On a real warehouse with hundreds of models it saves real time and money, and the logic is the same. I checked the three outcomes locally:

| Change in the pull request | Result |
|---|---|
| None | "No models or seeds changed: nothing to build." Exit 0 |
| Edit to `int_sadc_ranked_by_year` | 12 nodes built and tested. Exit 0 |
| `sa_gap_to_median` changed from `numeric(18, 4)` to `float` in a contracted mart | `Breaking change to contracted, unversioned model sa_vs_sadc_scorecard ... sa_gap_to_median (numeric(18, 4) -> float)`. Exit 2 |

Data. This is South Africa against the other SADC member states, using South Africa's latest year for each indicator (World Bank data as downloaded in December 2026):

| Indicator | Year | South Africa | SADC median | SA rank | 10 year change for SA |
|---|---|---|---|---|---|
| Unemployment rate | 2024 | 32.3% | 6.7% | 14 of 15 | +7.4 pp |
| Youth unemployment (15 to 24) | 2024 | 60.2% | 15.4% | 15 of 15 | +9.1 pp |
| Real GDP growth | 2024 | 0.5% | 3.6% | 15 of 16 | -0.9 pp |
| GDP per capita (constant 2015 USD) | 2024 | $5,715 | $1,410 | 4 of 16 | -$440 |
| Access to electricity | 2024 | 90.2% | 60.0% | 4 of 16 | +4.3 pp |
| Internet users | 2024 | 78.4% | 41.2% | 2 of 16 | +29.4 pp |
| Life expectancy at birth | 2024 | 66.3 yrs | 66.4 yrs | 9 of 16 | +3.1 yrs |
| Gini index | 2022 | 54.1 | 51.5 | 3 of 3 | n/a |

What stands out to me:

- South Africa is richer per person and better connected than most of SADC, but it has the worst youth unemployment in the region and almost the slowest growth. GDP per capita in constant dollars is lower than it was ten years ago.
- Unemployment has gone up 7.4 points in ten years while electricity access and internet use kept improving. Better infrastructure has not turned into jobs.
- The Gini and poverty rows are weak comparisons. They come from household surveys that each country runs in different years, so only three countries have a 2022 value. The scorecard shows `countries_reporting` next to every rank so nobody over-reads a "rank 3 of 3". A fairer method is listed under next steps.

The unemployment figures are the ILO modelled estimates the World Bank publishes. They differ slightly from Stats SA's Quarterly Labour Force Survey.

## Design choices

- Contracts only on marts. Staging and intermediate models are internal and change often. Contracts belong where other people depend on the shape.
- No dbt packages. The three generic tests I needed are a few lines each, so CI doesn't depend on the package hub and every test can be read in the repo.
- No `--defer` in CI. Deferring needs a shared warehouse where production tables already exist. With a throwaway container, building the unchanged parents untested is simpler and more honest. With a persistent warehouse I would swap step 2 for `--defer --state prod-state`.
- Manifest on GitHub Pages. Fine for a public portfolio repo. In a company I would keep it in private storage (an S3 bucket or a workflow artifact), because it describes the whole warehouse.

## Database and services

| Name | What it holds |
|---|---|
| `dbt_ci_data_contracts` (local Postgres) | All project data. Created by `make db` |
| schema `raw` | World Bank tables as downloaded, loaded by `sadc-wdi load` |
| schemas `dev_reference`, `dev_staging`, `dev_intermediate`, `dev_marts` | Your dev build (`DBT_TARGET=dev`, `DBT_SCHEMA=dev`) |
| schemas `ci_*` | Created by `make ci-slim` |
| schemas `analytics_*` | The `prod` target, used by the docs workflow |
| `postgres:17` service container | Throwaway database in both GitHub Actions workflows |

No cloud resources or credentials are needed. Connection settings come from `.env` (see `.env.example`), using the standard `PG*` variables that psql, psycopg and the dbt profile all read.

## Next steps

- Compare survey-based indicators (Gini, poverty) using each country's latest value within a window of years, rather than requiring the same year.
- Version a contracted model (`versions:` with a `deprecation_date`) to show the non-breaking way to change a public table.
- Post the list of models a pull request touched as a PR comment, not only in the job summary.
- Add Stats SA's QLFS unemployment series as a second source next to the ILO estimates.
