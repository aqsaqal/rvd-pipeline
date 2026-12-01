# Respiratory virus pipeline

A weekly data pipeline that builds a PostgreSQL history of respiratory virus
test results in Canada (COVID-19, influenza, RSV and others), by province and
region.

The Public Health Agency of Canada publishes these numbers as a CSV file that
holds only the last 12 weeks and is rewritten every week, with earlier weeks
revised. This pipeline keeps every weekly snapshot and builds a history from
them that the source itself does not offer.

Latest result: [British Columbia, latest week](reports/bc_latest.md).

## How it works

```
PHAC CSV ──extract──> data/raw/2026-12-01.csv   one file per week, kept in git
                          │ load (COPY)
                          ▼
                  raw.rvd_weekly                 text columns, exactly as published
                          │ sql/10_staging.sql
                          ▼
                  staging.stg_rvd_weekly         typed, N/A to NULL, newest snapshot wins
                          │ sql/20_dimensions.sql, sql/30_fact.sql
                          ▼
                  core.dim_week, dim_geography, dim_virus
                  core.fact_virus_tests          upsert, revisions recorded
                          │ sql/40_marts.sql
                          ▼
                  marts.weekly_positivity, weekly_trend,
                  latest_week_by_geography, leading_virus_by_week
                          │ checks/*.sql
                          ▼
                  reports/bc_latest.md
```

- **Extract** (`pipeline/extract.py`) downloads the file, rejects it if the
  header changed, and saves it under the download date. An unchanged file is
  not saved twice.
- **Load** (`pipeline/load.py`) copies each snapshot into `raw.rvd_weekly`.
  Loading a file again replaces its rows.
- **Transform** (`sql/`) is plain SQL, run in file-name order. Every file can
  be run again without changing the result.
- **Checks** (`checks/`) are queries that return the rows breaking a rule. If
  any check returns rows, the whole run is rolled back and the job fails.
- **Schedule** (`.github/workflows/weekly.yml`) runs every Monday on GitHub
  Actions and commits the new snapshot and the report.

## Modelling decisions

- **Newest snapshot wins.** The same week arrives in up to 12 snapshots. The
  staging view keeps the most recent one, and the fact table records when a
  week's counts were revised (`revised_at`).
- **Mixed geography levels.** The source puts Canada, regions and provinces in
  one column. `dim_geography.geography_level` separates them so that totals
  are not counted twice.
- **Influenza is A plus B.** The `Influenza` row is a total. `dim_virus.is_aggregate`
  marks it, and views that rank or add up viruses exclude it.
- **Not reported is NULL.** The source writes `N/A` where a jurisdiction did
  not report. It becomes NULL, not zero.
- **Percentages are recomputed.** `pct_positive` is calculated from the counts
  in one place. The published percentage is kept and checked against it.

## Data quality checks

| Check | Rule |
|---|---|
| `01_no_missing_keys` | Every row has a week, a geography and a virus |
| `02_fact_matches_staging` | No row is lost between staging and the fact table |
| `03_detections_not_above_tests` | Detections never exceed tests; no negative counts |
| `04_counts_reported_together` | Tests and detections are both present or both missing |
| `05_reported_percent_matches_counts` | Published percentage agrees with the counts, within rounding |
| `06_influenza_is_a_plus_b` | Influenza equals Influenza A plus Influenza B |
| `07_canada_is_sum_of_regions` | Canada equals the sum of the six regions, when all reported |
| `08_no_gaps_in_weeks` | No week is missing from the history |

## Run it

Needs Docker and [uv](https://docs.astral.sh/uv/).

```
make up        # start PostgreSQL 16 on port 5433
make extract   # download the current snapshot
make run       # load, transform, check, write the report
make test      # run the tests against a separate test database
make psql      # open a SQL shell
```

Example query:

```sql
select week_end_date, virus_name, pct_positive, pct_positive_change, pct_positive_4wk_avg
from marts.weekly_trend
where geography = 'British Columbia' and virus_code = 'RSV'
order by week_end_date;
```

## Tests

`tests/test_pipeline.py` runs the whole pipeline against a real PostgreSQL
database with small hand-written snapshots. It covers history that outlives
the 12-week source window, revisions, reruns, missing values, the trend
calculation, and rollback when a check fails.

## Data source

[Respiratory Virus Detection Surveillance](https://health-infobase.canada.ca/respiratory-virus-detections/),
Public Health Agency of Canada. Contains information licensed under the
[Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).
This project is not affiliated with or endorsed by the Government of Canada.
