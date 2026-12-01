-- The Influenza row is the sum of Influenza A and Influenza B.
select total.week_end_date, total.geography, total.detections, a.detections as a, b.detections as b
from marts.weekly_positivity total
join marts.weekly_positivity a
  on a.week_end_date = total.week_end_date and a.geography = total.geography and a.virus_code = 'Influenza A'
join marts.weekly_positivity b
  on b.week_end_date = total.week_end_date and b.geography = total.geography and b.virus_code = 'Influenza B'
where total.virus_code = 'Influenza'
  and total.detections <> a.detections + b.detections
