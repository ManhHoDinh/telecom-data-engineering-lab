with active_months as (
    select distinct
        year_month,
        min(full_date) as month_start,
        max(full_date) as month_end
    from {{ ref('dim_date') }}
    where full_date in (select distinct usage_date from {{ ref('stg_usage_records') }})
    group by year_month
),
monthly_usage as (
    select
        u.subscription_id,
        to_char(u.usage_date, 'YYYY-MM') as year_month,
        sum(u.data_mb) as total_data_mb,
        sum(u.voice_minutes) as total_voice_minutes,
        avg(u.avg_throughput_mbps) as avg_throughput_mbps
    from {{ ref('stg_usage_records') }} as u
    group by u.subscription_id, to_char(u.usage_date, 'YYYY-MM')
),
monthly_rev as (
    select
        r.subscription_id,
        to_char(r.recharge_date, 'YYYY-MM') as year_month,
        sum(r.amount_vnd) as total_revenue_vnd
    from {{ ref('stg_recharges') }} as r
    group by r.subscription_id, to_char(r.recharge_date, 'YYYY-MM')
),
monthly_cmp as (
    select
        c.subscription_id,
        to_char(c.complaint_date, 'YYYY-MM') as year_month,
        count(*) as complaint_count
    from {{ source('silver', 'complaints') }} as c
    group by c.subscription_id, to_char(c.complaint_date, 'YYYY-MM')
)
select
    md5(s.subscription_id || '|' || m.year_month) as snapshot_id,
    m.year_month,
    m.month_start,
    m.month_end,
    s.subscription_sk,
    s.subscription_id,
    s.customer_sk,
    s.customer_id,
    s.plan_sk,
    md5(cu.region_id) as region_sk,
    cu.segment,
    case
        when s.expiration_date is not null and s.expiration_date <= m.month_end then 'CHURNED'
        else 'ACTIVE'
    end as month_end_status,
    coalesce(u.total_data_mb, 0) as total_data_mb,
    coalesce(u.total_voice_minutes, 0) as total_voice_minutes,
    u.avg_throughput_mbps,
    coalesce(r.total_revenue_vnd, 0) as total_revenue_vnd,
    coalesce(cmp.complaint_count, 0) as complaint_count
from {{ ref('dim_subscription') }} as s
cross join active_months as m
inner join {{ ref('dim_customer') }} as cu
    on s.customer_id = cu.customer_id
left join monthly_usage as u
    on s.subscription_id = u.subscription_id and m.year_month = u.year_month
left join monthly_rev as r
    on s.subscription_id = r.subscription_id and m.year_month = r.year_month
left join monthly_cmp as cmp
    on s.subscription_id = cmp.subscription_id and m.year_month = cmp.year_month
where s.activation_date <= m.month_end
