-- Every staged row has a week, a geography and a virus.
select * from staging.stg_rvd_weekly
where week_end_date is null or geography is null or geography = '' or virus_code is null or virus_code = ''
