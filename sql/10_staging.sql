-- Typed, cleaned rows. One row per week, geography and virus.
--
-- The source republishes the last 12 weeks every week and revises earlier
-- numbers, so the same week arrives in several snapshots. The newest
-- snapshot wins.

create or replace view staging.stg_rvd_weekly as
with typed as (
    select
        snapshot_date,
        source_file,
        trim(region)                                      as region,
        trim(province)                                    as geography,
        trim(virus)                                       as virus_code,
        date::date                                        as week_end_date,
        year::integer                                     as epi_year,
        week::integer                                     as epi_week,
        -- the source writes N/A where a jurisdiction did not report
        nullif(trim(tests), 'N/A')::integer               as tests,
        nullif(trim(detections), 'N/A')::integer          as detections,
        nullif(trim(percentpositive), 'N/A')::numeric(5,1) as pct_positive_reported
    from raw.rvd_weekly
),
ranked as (
    select
        typed.*,
        row_number() over (
            partition by geography, virus_code, week_end_date
            order by snapshot_date desc
        ) as recency,
        min(snapshot_date) over (
            partition by geography, virus_code, week_end_date
        ) as first_snapshot_date,
        count(*) over (
            partition by geography, virus_code, week_end_date
        ) as snapshot_count
    from typed
)
select
    region, geography, virus_code, week_end_date, epi_year, epi_week,
    tests, detections, pct_positive_reported,
    first_snapshot_date,
    snapshot_date as latest_snapshot_date,
    snapshot_count
from ranked
where recency = 1;
