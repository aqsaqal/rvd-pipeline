-- Dimensions. New values are added; existing keys never change.

create table if not exists core.dim_geography (
    geography_key  integer generated always as identity primary key,
    geography      text not null unique,
    -- country, region or province. The source mixes all three in one column.
    geography_level text not null check (geography_level in ('country', 'region', 'province')),
    region         text not null
);

insert into core.dim_geography (geography, geography_level, region)
select distinct
    geography,
    case
        when geography = 'Canada' then 'country'
        -- British Columbia, Ontario and Quebec are each a region of one province
        when geography = region and geography in ('Atlantic', 'Prairies', 'Territories') then 'region'
        else 'province'
    end,
    region
from staging.stg_rvd_weekly
on conflict (geography) do nothing;

create table if not exists core.dim_virus (
    virus_key    integer generated always as identity primary key,
    virus_code   text not null unique,
    virus_name   text not null,
    -- true for a row that is the sum of other rows. Exclude it when adding viruses up.
    is_aggregate boolean not null default false
);

insert into core.dim_virus (virus_code, virus_name, is_aggregate)
select distinct
    s.virus_code,
    coalesce(n.virus_name, s.virus_code),
    s.virus_code = 'Influenza'
from staging.stg_rvd_weekly s
left join (values
    ('SARS-CoV-2',  'SARS-CoV-2 (COVID-19)'),
    ('Influenza',   'Influenza (A and B)'),
    ('Influenza A', 'Influenza A'),
    ('Influenza B', 'Influenza B'),
    ('RSV',         'Respiratory syncytial virus'),
    ('HPIV',        'Human parainfluenza virus'),
    ('ADV',         'Adenovirus'),
    ('HMPV',        'Human metapneumovirus'),
    ('EV/RV',       'Enterovirus and rhinovirus'),
    ('HCoV',        'Seasonal human coronavirus')
) as n (virus_code, virus_name) using (virus_code)
on conflict (virus_code) do nothing;

create table if not exists core.dim_week (
    week_end_date date primary key,
    epi_year      integer not null,
    epi_week      integer not null,
    -- the respiratory season runs from week 35 to week 34 of the next year
    season        text not null
);

insert into core.dim_week (week_end_date, epi_year, epi_week, season)
select distinct
    week_end_date,
    epi_year,
    epi_week,
    case
        when epi_week >= 35 then epi_year || '-' || (epi_year + 1)
        else (epi_year - 1) || '-' || epi_year
    end
from staging.stg_rvd_weekly
on conflict (week_end_date) do nothing;
