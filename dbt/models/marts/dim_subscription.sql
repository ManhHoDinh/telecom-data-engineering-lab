select
    md5(s.subscription_id) as subscription_sk,
    s.subscription_id,
    md5(s.customer_id) as customer_sk,
    s.customer_id,
    md5(s.plan_id) as plan_sk,
    s.plan_id,
    s.activation_date,
    s.expiration_date,
    s.status
from {{ ref('stg_subscriptions') }} as s
