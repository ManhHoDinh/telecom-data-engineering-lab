select
    r.recharge_id,
    to_char(r.recharge_date, 'YYYYMMDD')::integer as date_key,
    r.recharge_date,
    s.subscription_sk,
    r.subscription_id,
    s.customer_sk,
    r.customer_id,
    s.plan_sk,
    md5(cu.region_id) as region_sk,
    r.amount_vnd,
    r.channel
from {{ ref('stg_recharges') }} as r
inner join {{ ref('dim_subscription') }} as s
    on r.subscription_id = s.subscription_id
inner join {{ ref('dim_customer') }} as cu
    on r.customer_id = cu.customer_id
