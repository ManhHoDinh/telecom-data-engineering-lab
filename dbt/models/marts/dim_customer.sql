with churned as (
    select
        customer_id,
        min(churn_date) as churn_date,
        max(churn_reason) as churn_reason
    from {{ source('silver', 'churn_events') }}
    group by customer_id
)
select
    md5(c.customer_id) as customer_sk,
    c.customer_id,
    c.region_id,
    r.region_name,
    r.area_type,
    c.segment,
    c.age_group,
    c.signup_date,
    c.status,
    ch.churn_date,
    ch.churn_reason,
    (coalesce(ch.churn_date, current_date) - c.signup_date) as tenure_days
from {{ ref('stg_customers') }} as c
left join {{ ref('stg_regions') }} as r
    on c.region_id = r.region_id
left join churned as ch
    on c.customer_id = ch.customer_id
