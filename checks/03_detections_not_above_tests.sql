-- A lab cannot detect more cases than it ran tests. Counts are never negative.
select * from core.fact_virus_tests
where detections > tests or tests < 0 or detections < 0
