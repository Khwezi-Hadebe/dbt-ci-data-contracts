# Next steps (by hand)

Everything below needs a GitHub account or a browser, so it couldn't be done in the build session. Nothing in this project needs paid services or secrets.

## 1. Push the five commits

Push them one at a time, oldest first, so each milestone shows up as its own CI run:

```bash
git log --oneline --reverse          # the five milestone commits
git push origin <sha>:refs/heads/main   # repeat for each sha, oldest first
```

## 2. Turn on GitHub Pages

1. In the repository, open Settings, then Pages.
2. Under "Build and deployment", set Source to "GitHub Actions".
3. Open the Actions tab, choose "Build and publish docs", and click "Run workflow" (or push to main).
4. When it finishes, the site is at `https://khwezi-hadebe.github.io/dbt-ci-data-contracts/` and the dbt docs are at `/dbt-docs/`.
5. Add the Pages link to the repository's About box and to the top of the README.

If the site ends up at a different address (a custom domain, say), add a repository variable `DOCS_BASE_URL` (Settings, Secrets and variables, Actions, Variables) with that address. Slim CI reads it to find the production manifest.

## 3. Watch slim CI work on a real pull request

The first pull request after Pages is live is the proof that it works:

1. Create a branch and change one model, for example add a comment to `dbt/models/intermediate/int_sadc_ranked_by_year.sql`.
2. Open a pull request. In the "dbt slim build and tests" job, the summary should list only `int_sadc_ranked_by_year` and `sa_vs_sadc_scorecard`.
3. Optional: push a second commit that changes a contracted column type (for example `sa_gap_to_median` to `float` in both the SQL and the YAML). The job should fail with "Breaking change to contracted, unversioned model". Revert it before merging.
4. Optional: in Settings, Branches, add a rule for `main` that requires the "Lint and Python tests" and "dbt slim build and tests" checks to pass.

## 4. Screenshots to capture

`docs/screenshots/landing-page.png` is already there: a local render of the landing page with real data. Capture these once the workflows have run and save them in `docs/screenshots/`:

| File | What to capture |
|---|---|
| `ci-slim-summary.png` | The pull request job summary listing the models slim CI built |
| `ci-breaking-change.png` | The failed job log showing the breaking change error (from step 3) |
| `ci-checks-on-pr.png` | The pull request page with both checks green |
| `dbt-docs-lineage.png` | The lineage graph in the published dbt docs (click the graph icon on `sa_vs_sadc_scorecard`) |
| `pages-landing-mobile.png` | The published landing page on a phone |

## 5. What I couldn't verify locally

- The GitHub Actions workflows have never run. I checked that the YAML parses, and every command they run (`make lint`, `make test`, `sadc-wdi download/load`, `scripts/ci_slim_build.sh`, `make freshness`, `make site`) works locally against Postgres 17. Things that could differ on the runner: the action versions (`actions/checkout@v4`, `astral-sh/setup-uv@v6`, `actions/cache@v4`, `actions/configure-pages@v5`, `actions/upload-pages-artifact@v3`, `actions/deploy-pages@v4`). If GitHub flags any as deprecated, bump the major version.
- Fetching the production manifest from GitHub Pages is untested until Pages is live. Until then the CI job prints a notice and does a full build, which is the expected fallback.
- The World Bank API is sometimes slow. The client retries timeouts and 5xx errors four times with backoff. If the weekly docs run still fails on a download, re-run the job.
- The headline numbers in the README come from the data as downloaded on 13 December 2026. The World Bank revises its series, so a later run can give slightly different values.
