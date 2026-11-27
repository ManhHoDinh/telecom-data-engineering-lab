select
    customer_id,
    region_id,
    segment,
    coalesce(age_group, 'UNKNOWN') as age_group,
    signup_date,
    status
from {{ source('silver', 'customers') }}
