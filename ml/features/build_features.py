"""Feature engineering directly from PostgreSQL `gold` and `silver` tables."""

import pandas as pd

from src.common.config import Settings
from src.common.db import get_connection


def build_customer_features(settings: Settings) -> pd.DataFrame:
    """Build leakage-free customer behavior & network-experience feature matrix."""
    sql = """
    WITH usage_agg AS (
        SELECT
            u.customer_id,
            COUNT(*) AS active_days,
            COALESCE(SUM(u.data_mb), 0) AS total_data_mb,
            COALESCE(AVG(u.data_mb), 0) AS avg_daily_data_mb,
            COALESCE(SUM(u.voice_minutes), 0) AS total_voice_minutes,
            COALESCE(AVG(u.avg_throughput_mbps), 0) AS avg_throughput_mbps
        FROM gold.fact_usage AS u
        GROUP BY u.customer_id
    ),
    session_agg AS (
        SELECT
            sub.customer_id,
            COUNT(*) AS total_sessions,
            SUM(CASE WHEN ns.dropped THEN 1 ELSE 0 END) AS dropped_sessions
        FROM silver.network_sessions AS ns
        JOIN gold.dim_subscription AS sub ON ns.subscription_id = sub.subscription_id
        GROUP BY sub.customer_id
    ),
    recharge_agg AS (
        SELECT
            r.customer_id,
            COUNT(*) AS recharge_count,
            COALESCE(SUM(r.amount_vnd), 0) AS total_revenue_vnd
        FROM gold.fact_recharge AS r
        GROUP BY r.customer_id
    ),
    complaint_agg AS (
        SELECT
            cm.customer_id,
            COUNT(*) AS complaint_count
        FROM gold.fact_complaints AS cm
        GROUP BY cm.customer_id
    ),
    ref_date AS (
        SELECT COALESCE(MAX(usage_date), CURRENT_DATE) AS as_of_date
        FROM gold.fact_usage
    )
    SELECT
        cu.customer_id,
        cu.region_id,
        cu.area_type,
        cu.segment,
        CASE WHEN cu.status = 'CHURNED' THEN 1 ELSE 0 END AS is_churned,
        GREATEST(1, (rd.as_of_date - cu.signup_date))::INTEGER AS tenure_days,
        COALESCE(u.active_days, 0) AS active_days,
        COALESCE(u.total_data_mb, 0)::DOUBLE PRECISION AS total_data_mb,
        COALESCE(u.avg_daily_data_mb, 0)::DOUBLE PRECISION AS avg_daily_data_mb,
        COALESCE(u.total_voice_minutes, 0) AS total_voice_minutes,
        COALESCE(u.avg_throughput_mbps, 0)::DOUBLE PRECISION AS avg_throughput_mbps,
        COALESCE(sa.total_sessions, 0) AS total_sessions,
        COALESCE(sa.dropped_sessions, 0) AS dropped_sessions,
        CASE
            WHEN COALESCE(sa.total_sessions, 0) = 0 THEN 0.0
            ELSE (sa.dropped_sessions::DOUBLE PRECISION / sa.total_sessions)
        END AS drop_session_rate,
        COALESCE(ra.recharge_count, 0) AS recharge_count,
        COALESCE(ra.total_revenue_vnd, 0)::DOUBLE PRECISION AS total_revenue_vnd,
        COALESCE(ca.complaint_count, 0) AS complaint_count
    FROM gold.dim_customer AS cu
    CROSS JOIN ref_date AS rd
    LEFT JOIN usage_agg AS u ON cu.customer_id = u.customer_id
    LEFT JOIN session_agg AS sa ON cu.customer_id = sa.customer_id
    LEFT JOIN recharge_agg AS ra ON cu.customer_id = ra.customer_id
    LEFT JOIN complaint_agg AS ca ON cu.customer_id = ca.customer_id
    ORDER BY cu.customer_id;
    """
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    return pd.DataFrame(rows)


def build_cell_congestion_features(settings: Settings) -> pd.DataFrame:
    """Build lag-based cell-day feature table to predict next-day congestion risk without leakage."""
    sql = """
    SELECT
        p.cell_id,
        p.metric_date,
        c.tech_code,
        c.area_type,
        c.capacity_mbps,
        d.is_weekend,
        p.congestion_pct::DOUBLE PRECISION AS congestion_pct,
        p.drop_rate_pct::DOUBLE PRECISION AS drop_rate_pct,
        p.avg_throughput_mbps::DOUBLE PRECISION AS avg_throughput_mbps,
        p.outage_minutes
    FROM gold.fact_network_performance AS p
    JOIN gold.dim_cell AS c ON p.cell_sk = c.cell_sk
    JOIN gold.dim_date AS d ON p.date_key = d.date_key
    ORDER BY p.cell_id, p.metric_date;
    """
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    df = pd.DataFrame(rows)
    df["metric_date"] = pd.to_datetime(df["metric_date"])
    df = df.sort_values(["cell_id", "metric_date"]).reset_index(drop=True)

    # Strict temporal lags (yesterday & rolling 3-day prior window) — zero target leakage
    grp = df.groupby("cell_id", group_keys=False)
    df["prev_congestion_pct"] = grp["congestion_pct"].shift(1)
    df["prev_drop_rate_pct"] = grp["drop_rate_pct"].shift(1)
    df["prev_throughput_mbps"] = grp["avg_throughput_mbps"].shift(1)
    df["prev_outage_minutes"] = grp["outage_minutes"].shift(1)
    df["rolling_3d_congestion"] = grp["congestion_pct"].transform(
        lambda s: s.shift(1).rolling(3, min_periods=1).mean()
    )
    # Target: elevated congestion day (>= 28% utilization index)
    df["high_congestion_target"] = (df["congestion_pct"] >= 28.0).astype(int)
    df["is_urban"] = (df["area_type"] == "Urban").astype(int)
    df["is_5g"] = (df["tech_code"] == "5G").astype(int)
    df["is_weekend_int"] = df["is_weekend"].astype(int)
    return df.dropna(subset=["prev_congestion_pct"]).reset_index(drop=True)
