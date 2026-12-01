-- Nothing is lost between staging and the fact table.
select s.week_end_date, s.geography, s.virus_code
from staging.stg_rvd_weekly s
left join marts.weekly_positivity p
       on p.week_end_date = s.week_end_date and p.geography = s.geography and p.virus_code = s.virus_code
where p.week_end_date is null
