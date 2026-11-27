select
    md5(plan_id) as plan_sk,
    plan_id,
    plan_name,
    billing_type,
    monthly_fee_vnd,
    data_allowance_gb,
    voice_minutes
from {{ source('silver', 'mobile_plans') }}
