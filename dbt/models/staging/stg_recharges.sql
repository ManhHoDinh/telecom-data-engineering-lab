select
    recharge_id,
    subscription_id,
    customer_id,
    recharge_date,
    amount_vnd,
    channel
from {{ source('silver', 'recharge_transactions') }}
