-- The history. One row per week, geography and virus.
-- New weeks are inserted. A week that the source revised is updated, and
-- revised_at records when. Rows that did not change are left alone.

create table if not exists core.fact_virus_tests (
    week_end_date         date    not null references core.dim_week,
    geography_key         integer not null references core.dim_geography,
    virus_key             integer not null references core.dim_virus,
    tests                 integer,
    detections            integer,
    pct_positive_reported numeric(5,1),
    first_snapshot_date   date    not null,
    latest_snapshot_date  date    not null,
    snapshot_count        integer not null,
    inserted_at           timestamptz not null default now(),
    revised_at            timestamptz,
    primary key (week_end_date, geography_key, virus_key)
);

create index if not exists fact_virus_tests_geo_virus
    on core.fact_virus_tests (geography_key, virus_key, week_end_date);

insert into core.fact_virus_tests (
    week_end_date, geography_key, virus_key,
    tests, detections, pct_positive_reported,
    first_snapshot_date, latest_snapshot_date, snapshot_count
)
select
    s.week_end_date, g.geography_key, v.virus_key,
    s.tests, s.detections, s.pct_positive_reported,
    s.first_snapshot_date, s.latest_snapshot_date, s.snapshot_count
from staging.stg_rvd_weekly s
join core.dim_geography g using (geography)
join core.dim_virus v using (virus_code)
on conflict (week_end_date, geography_key, virus_key) do update
set tests                 = excluded.tests,
    detections            = excluded.detections,
    pct_positive_reported = excluded.pct_positive_reported,
    latest_snapshot_date  = excluded.latest_snapshot_date,
    snapshot_count        = excluded.snapshot_count,
    revised_at            = case
        when (core.fact_virus_tests.tests, core.fact_virus_tests.detections)
             is distinct from (excluded.tests, excluded.detections)
        then now()
        else core.fact_virus_tests.revised_at
    end
where (core.fact_virus_tests.tests, core.fact_virus_tests.detections,
       core.fact_virus_tests.pct_positive_reported,
       core.fact_virus_tests.latest_snapshot_date, core.fact_virus_tests.snapshot_count)
      is distinct from
      (excluded.tests, excluded.detections, excluded.pct_positive_reported,
       excluded.latest_snapshot_date, excluded.snapshot_count);
