# Job market nightly pipeline: dbt in production on Databricks

Part 4 of my dbt portfolio. It covers chapter 4 (lessons 4.01–4.02) of Luke Barousse's
*dbt for Data Analytics & Engineering* course.

**[Read the 4-page project report (PDF)](docs/Presiyan_Nedev_dbt_Portfolio_Part_4.pdf)** · Part 2: [job-postings-pipeline](https://github.com/pressiann069-collab/job-postings-pipeline) · Part 3: [job-market-star-schema](https://github.com/pressiann069-collab/job-market-star-schema)

A scheduled Databricks job loads the raw files, builds and tests the star schema from Part 3 in a separate
`prod` catalog, and checks the result before the run counts as successful.

```
02:17 UTC   load_raw  ->  dbt_build  ->  check_release
            raw files     36 pass,       5 totals compared with
            + row guard   2 warn         the raw data, one log row
```

| Task | What it does | Stops the run when |
|---|---|---|
| `load_raw` | Downloads missing files to a Volume, replaces the raw tables | a new load has fewer rows than the current table |
| `dbt_build` | Runs `dbt deps`, `dbt debug`, `dbt build` against `prod` | a test fails |
| `check_release` | Compares five totals with the raw data, writes `prod.ops.release_log` | a total does not match |

Development builds go to `dev` from a laptop. The job builds `prod`.

## Set it up

You need [uv](https://docs.astral.sh/uv/) and a Databricks workspace with a SQL warehouse (Free Edition works). PowerShell, from this folder:

```powershell
$env:PYTHONUTF8 = "1"
$env:DATABRICKS_HOST = "<workspace>.cloud.databricks.com"
$env:DATABRICKS_WAREHOUSE_ID = "<warehouse id>"
uv sync
uv run python jobs/deploy.py --source workspace
```

This creates or updates the job `job-market-nightly`. It runs every night; pause it under *Jobs & Pipelines*.
Sign-in happens in the browser, and the job gets temporary credentials from Databricks. No token is stored.
With `--source git` the job reads the `main` branch of the repository named in `jobs/deploy.py`.

**History.** The first run starts the snapshot with one version per job. To rebuild the past year, run
`scripts/backfill_snapshot.sql` once, with `:through` set to a day before the last scrape.

**Independent check.** `uv run python scripts/validate.py` recalculates the totals from the original files on a laptop.
Put the files from the course's [`dataset-v1` release](https://github.com/lukebarousse/dbt_Analytics_Engineering_Course/releases/tag/dataset-v1) in `data/raw/` first.

## When a run fails

- **`load_raw`: fewer rows.** No raw table was replaced. Check the source files.
- **`dbt_build`: a test failed.** Everything built on the failing model is skipped. Fix the data or the rule and run the job again.
- **`check_release`: jobs do not match.** Usually a posting arrived late for an older day, which the incremental load does not read.
  Repair with `dbt build --full-refresh`; the posting history is kept.

## Course work and my changes

From the course: the nightly job idea, separate `dev` and `prod` catalogs, the load → deps → debug → build order, and the Part 3 models.

My changes: the job is defined in code, the row guard in `load_raw`, the `check_release` task and its log, the skill list
loaded as raw data instead of a seed, and four tests with deliberate problems.
