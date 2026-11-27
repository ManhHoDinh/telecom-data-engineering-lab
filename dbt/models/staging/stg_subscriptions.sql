select
    subscription_id,
    customer_id,
    plan_id,
    activation_date,
    expiration_date,
    status
from {{ source('silver', 'subscriptions') }}
