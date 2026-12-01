-- The published percentage agrees with the published counts, within rounding.
select * from core.fact_virus_tests
where tests > 0
  and pct_positive_reported is not null
  and abs(round(100.0 * detections / tests, 1) - pct_positive_reported) > 0.1
