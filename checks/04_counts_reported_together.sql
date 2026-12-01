-- Tests and detections are either both reported or both missing.
select * from core.fact_virus_tests
where (tests is null) <> (detections is null)
