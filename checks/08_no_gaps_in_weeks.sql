-- Weeks are consecutive: no week is missing from the history.
select week_end_date, previous_week
from (
    select week_end_date, lag(week_end_date) over (order by week_end_date) as previous_week
    from core.dim_week
) weeks
where previous_week is not null and week_end_date - previous_week <> 7
