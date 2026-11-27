with bounds as (
    select
        least(
            coalesce((select min(usage_date) from {{ ref('stg_usage_records') }}), date '2026-01-01'),
            coalesce((select min(metric_date) from {{ ref('stg_network_performance') }}), date '2026-01-01')
        ) - interval '7 days' as min_d,
        greatest(
            coalesce((select max(usage_date) from {{ ref('stg_usage_records') }}), date '2026-12-31'),
            coalesce((select max(metric_date) from {{ ref('stg_network_performance') }}), date '2026-12-31')
        ) + interval '7 days' as max_d
),
dates as (
    select generate_series(min_d::date, max_d::date, interval '1 day')::date as date_day
    from bounds
)
select
    to_char(date_day, 'YYYYMMDD')::integer as date_key,
    date_day as full_date,
    extract(year from date_day)::integer as year_num,
    extract(month from date_day)::integer as month_num,
    to_char(date_day, 'YYYY-MM') as year_month,
    extract(day from date_day)::integer as day_of_month,
    extract(isodow from date_day)::integer as iso_day_of_week,
    to_char(date_day, 'Dy') as day_name_short,
    (extract(isodow from date_day) in (6, 7)) as is_weekend
from dates
