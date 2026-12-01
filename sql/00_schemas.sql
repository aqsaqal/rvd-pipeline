-- Schemas and the raw landing table.
-- raw     : source rows exactly as published, every column as text
-- staging : typed and cleaned, one row per week, geography and virus
-- core    : dimensions and the fact table (the history)
-- marts   : views for analysts

create schema if not exists raw;
create schema if not exists staging;
create schema if not exists core;
create schema if not exists marts;

create table if not exists raw.rvd_weekly (
    source_file     text        not null,
    snapshot_date   date        not null,
    line_no         integer     not null,
    region          text,
    province        text,
    week            text,
    weekorder       text,
    year            text,
    date            text,
    virus           text,
    tests           text,
    detections      text,
    percentpositive text,
    loaded_at       timestamptz not null default now(),
    primary key (source_file, line_no)
);
