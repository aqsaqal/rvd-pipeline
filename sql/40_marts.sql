-- Views for analysts. Readable names, no keys.

create or replace view marts.weekly_positivity as
select
    w.week_end_date,
    w.season,
    w.epi_year,
    w.epi_week,
    g.geography,
    g.geography_level,
    g.region,
    v.virus_code,
    v.virus_name,
    v.is_aggregate,
    f.tests,
    f.detections,
    -- computed here so every report uses the same rounding
    round(100.0 * f.detections / nullif(f.tests, 0), 1) as pct_positive,
    f.revised_at is not null as was_revised
from core.fact_virus_tests f
join core.dim_week w using (week_end_date)
join core.dim_geography g using (geography_key)
join core.dim_virus v using (virus_key);

create or replace view marts.weekly_trend as
select
    p.*,
    p.pct_positive - lag(p.pct_positive) over series as pct_positive_change,
    round(avg(p.pct_positive) over (series rows between 3 preceding and current row), 1) as pct_positive_4wk_avg,
    p.detections - lag(p.detections) over series as detections_change
from marts.weekly_positivity p
window series as (partition by p.geography, p.virus_code order by p.week_end_date);

create or replace view marts.latest_week_by_geography as
select t.*
from marts.weekly_trend t
where t.week_end_date = (select max(week_end_date) from core.dim_week);

-- Which virus had the highest positivity each week, per geography.
create or replace view marts.leading_virus_by_week as
select week_end_date, geography, virus_code, virus_name, pct_positive
from (
    select
        p.*,
        rank() over (partition by week_end_date, geography order by pct_positive desc nulls last) as position
    from marts.weekly_positivity p
    where not is_aggregate and pct_positive is not null
) ranked
where position = 1;
