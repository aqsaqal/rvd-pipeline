-- The Canada row equals the sum of the six regions, for weeks where every region reported.
with regions as (
    select week_end_date, virus_code,
           sum(tests) as tests, sum(detections) as detections,
           count(*) as regions, count(tests) as regions_reporting
    from marts.weekly_positivity
    where geography <> 'Canada' and geography = region
    group by week_end_date, virus_code
)
select c.week_end_date, c.virus_code, c.tests, r.tests as region_tests, c.detections, r.detections as region_detections
from marts.weekly_positivity c
join regions r using (week_end_date, virus_code)
where c.geography = 'Canada'
  and r.regions = 6 and r.regions_reporting = 6
  and (c.tests <> r.tests or c.detections <> r.detections)
