select
    usage_id,
    subscription_id,
    tower_id,
    usage_date,
    data_mb,
    voice_minutes,
    sms_count,
    avg_throughput_mbps
from {{ source('silver', 'usage_records') }}
