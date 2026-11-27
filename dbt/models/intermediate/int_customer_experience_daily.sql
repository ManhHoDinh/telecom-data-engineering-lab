-- Intermediate model: daily customer usage joined with complaint counts
select
    s.customer_id,
    u.usage_date,
    count(distinct u.usage_id) as usage_record_count,
    sum(u.data_mb) as total_data_mb,
    avg(u.avg_throughput_mbps) as avg_throughput_mbps,
    count(distinct c.complaint_id) as complaints_that_day
from {{ ref('stg_usage_records') }} as u
inner join {{ ref('dim_subscription') }} as s
    on u.subscription_id = s.subscription_id
left join {{ source('silver', 'complaints') }} as c
    on s.customer_id = c.customer_id
   and u.usage_date = c.complaint_date
group by s.customer_id, u.usage_date
