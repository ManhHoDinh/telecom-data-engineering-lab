"""Phase 7 Business Reporting & Incident Root Cause Analysis from Gold Warehouse."""

from datetime import datetime, timezone
import html
import json
from pathlib import Path
from typing import Any

from src.common.config import PROJECT_ROOT, Settings
from src.common.db import get_connection


def _query_all(settings: Settings, sql: str) -> list[dict[str, Any]]:
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
    # Convert Decimal/date objects cleanly for JSON serialization
    cleaned: list[dict[str, Any]] = []
    for r in rows:
        item = {}
        for k, v in r.items():
            if hasattr(v, "isoformat"):
                item[k] = v.isoformat()
            elif type(v).__name__ == "Decimal":
                item[k] = float(v)
            else:
                item[k] = v
        cleaned.append(item)
    return cleaned


def build_all_reports(settings: Settings) -> dict[str, Any]:
    """Execute all 5 Telecom business and diagnostic reports against `gold`."""
    exec_overview = _query_all(
        settings,
        """
        WITH sub_stats AS (
            SELECT
                COUNT(*) AS total_subscriptions,
                COUNT(*) FILTER (WHERE status = 'ACTIVE') AS active_subscriptions,
                COUNT(*) FILTER (WHERE status <> 'ACTIVE') AS churned_subscriptions
            FROM gold.dim_subscription
        ),
        rev_stats AS (
            SELECT
                COALESCE(SUM(amount_vnd), 0) AS total_revenue_vnd,
                COUNT(*) AS total_transactions
            FROM gold.fact_recharge
        ),
        monthly AS (
            SELECT
                d.year_month,
                COUNT(DISTINCT s.subscription_id) AS active_subs,
                ROUND(SUM(s.total_revenue_vnd), 2) AS revenue_vnd,
                ROUND(SUM(s.total_data_mb) / 1024.0, 2) AS total_data_gb,
                SUM(s.complaint_count) AS complaints
            FROM gold.fact_subscriber_snapshot AS s
            JOIN (SELECT DISTINCT year_month FROM gold.dim_date) AS d
                ON s.year_month = d.year_month
            GROUP BY d.year_month
            ORDER BY d.year_month
        )
        SELECT
            sub_stats.total_subscriptions,
            sub_stats.active_subscriptions,
            sub_stats.churned_subscriptions,
            ROUND(
                sub_stats.churned_subscriptions * 100.0 / NULLIF(sub_stats.total_subscriptions, 0),
                2
            ) AS churn_rate_pct,
            ROUND(rev_stats.total_revenue_vnd, 2) AS total_revenue_vnd,
            ROUND(
                rev_stats.total_revenue_vnd / NULLIF(sub_stats.active_subscriptions, 0),
                2
            ) AS arpu_vnd,
            (SELECT json_agg(monthly) FROM monthly) AS monthly_trend
        FROM sub_stats, rev_stats;
        """,
    )

    network_perf = _query_all(
        settings,
        """
        SELECT
            r.region_name,
            c.tech_code,
            COUNT(*) AS cell_days,
            ROUND(AVG(p.availability_pct), 2) AS avg_availability_pct,
            ROUND(AVG(p.accessibility_pct), 2) AS avg_accessibility_pct,
            ROUND(AVG(p.drop_rate_pct), 2) AS avg_drop_rate_pct,
            ROUND(AVG(p.avg_throughput_mbps), 2) AS avg_throughput_mbps,
            ROUND(AVG(p.p95_latency_ms), 2) AS avg_p95_latency_ms,
            ROUND(AVG(p.congestion_pct), 2) AS avg_congestion_pct,
            SUM(p.outage_minutes) AS total_outage_minutes
        FROM gold.fact_network_performance AS p
        JOIN gold.dim_cell AS c ON p.cell_sk = c.cell_sk
        JOIN gold.dim_region AS r ON p.region_sk = r.region_sk
        GROUP BY r.region_name, c.tech_code
        ORDER BY r.region_name, c.tech_code;
        """,
    )

    customer_experience = _query_all(
        settings,
        """
        WITH cust_quality AS (
            SELECT
                cu.customer_id,
                cu.status,
                r.region_name,
                ROUND(AVG(u.avg_throughput_mbps), 2) AS avg_user_tp_mbps,
                COUNT(DISTINCT cm.complaint_id) AS complaint_count
            FROM gold.dim_customer AS cu
            JOIN gold.dim_region AS r ON cu.region_id = r.region_id
            LEFT JOIN gold.fact_usage AS u ON cu.customer_sk = u.customer_sk
            LEFT JOIN gold.fact_complaints AS cm ON cu.customer_sk = cm.customer_sk
            GROUP BY cu.customer_id, cu.status, r.region_name
        )
        SELECT
            region_name,
            COUNT(*) AS customers,
            COUNT(*) FILTER (WHERE status = 'CHURNED') AS churned_customers,
            ROUND(COUNT(*) FILTER (WHERE status = 'CHURNED') * 100.0 / COUNT(*), 2) AS churn_rate_pct,
            SUM(complaint_count) AS total_complaints,
            ROUND(AVG(avg_user_tp_mbps), 2) AS avg_experienced_throughput_mbps
        FROM cust_quality
        GROUP BY region_name
        ORDER BY churn_rate_pct DESC, total_complaints DESC;
        """,
    )

    revenue_by_region_segment = _query_all(
        settings,
        """
        SELECT
            r.region_name,
            cu.segment,
            COUNT(DISTINCT cu.customer_id) AS customers,
            ROUND(COALESCE(SUM(fr.amount_vnd), 0), 2) AS total_revenue_vnd,
            ROUND(
                COALESCE(SUM(fr.amount_vnd), 0) / NULLIF(COUNT(DISTINCT cu.customer_id), 0),
                2
            ) AS arpu_vnd
        FROM gold.dim_customer AS cu
        JOIN gold.dim_region AS r ON cu.region_id = r.region_id
        LEFT JOIN gold.fact_recharge AS fr ON cu.customer_sk = fr.customer_sk
        GROUP BY r.region_name, cu.segment
        ORDER BY total_revenue_vnd DESC;
        """,
    )

    # Report 5: Incident Root Cause Analysis (identifies worst outage region & pre/during/post split)
    incident_rca = _query_all(
        settings,
        """
        WITH region_outages AS (
            SELECT
                r.region_id,
                r.region_name,
                SUM(p.outage_minutes) AS total_outage_minutes
            FROM gold.fact_network_performance AS p
            JOIN gold.dim_region AS r ON p.region_sk = r.region_sk
            GROUP BY r.region_id, r.region_name
            ORDER BY total_outage_minutes DESC
            LIMIT 1
        ),
        daily_target AS (
            SELECT
                p.metric_date,
                ro.region_name,
                ROUND(AVG(p.availability_pct), 2) AS availability_pct,
                ROUND(AVG(p.avg_throughput_mbps), 2) AS avg_throughput_mbps,
                ROUND(AVG(p.drop_rate_pct), 2) AS avg_drop_rate_pct,
                SUM(p.outage_minutes) AS outage_minutes
            FROM gold.fact_network_performance AS p
            JOIN gold.dim_region AS r ON p.region_sk = r.region_sk
            JOIN region_outages AS ro ON r.region_id = ro.region_id
            GROUP BY p.metric_date, ro.region_name
        ),
        daily_complaints AS (
            SELECT
                cm.complaint_date AS metric_date,
                COUNT(*) AS complaints
            FROM gold.fact_complaints AS cm
            JOIN gold.dim_region AS r ON cm.region_sk = r.region_sk
            JOIN region_outages AS ro ON r.region_id = ro.region_id
            GROUP BY cm.complaint_date
        ),
        daily_rev AS (
            SELECT
                fr.recharge_date AS metric_date,
                ROUND(SUM(fr.amount_vnd), 2) AS revenue_vnd
            FROM gold.fact_recharge AS fr
            JOIN gold.dim_region AS r ON fr.region_sk = r.region_sk
            JOIN region_outages AS ro ON r.region_id = ro.region_id
            GROUP BY fr.recharge_date
        )
        SELECT
            dt.metric_date,
            dt.region_name,
            dt.availability_pct,
            dt.avg_throughput_mbps,
            dt.avg_drop_rate_pct,
            dt.outage_minutes,
            COALESCE(dc.complaints, 0) AS complaints,
            COALESCE(dr.revenue_vnd, 0) AS revenue_vnd
        FROM daily_target AS dt
        LEFT JOIN daily_complaints AS dc ON dt.metric_date = dc.metric_date
        LEFT JOIN daily_rev AS dr ON dt.metric_date = dr.metric_date
        ORDER BY dt.metric_date;
        """,
    )

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "executive_overview": exec_overview[0] if exec_overview else {},
        "network_performance": network_perf,
        "customer_experience": customer_experience,
        "revenue_by_region_segment": revenue_by_region_segment,
        "incident_rca_daily": incident_rca,
    }


def _render_table(rows: list[dict[str, Any]], columns: list[str]) -> str:
    if not rows:
        return "<p>No data available.</p>"
    headers = "".join(f"<th>{html.escape(c)}</th>" for c in columns)
    body_rows = []
    for r in rows:
        cells = "".join(f"<td>{html.escape(str(r.get(c, '')))}</td>" for c in columns)
        body_rows.append(f"<tr>{cells}</tr>")
    return f"<table><thead><tr>{headers}</tr></thead><tbody>{''.join(body_rows)}</tbody></table>"


def write_reports(settings: Settings, output_dir: Path | None = None) -> tuple[Path, Path]:
    """Generate JSON summary and standalone HTML BI dashboard from live Gold data."""
    target_dir = output_dir or (PROJECT_ROOT / "dashboards")
    target_dir.mkdir(parents=True, exist_ok=True)
    report = build_all_reports(settings)

    json_path = target_dir / "report_summary.json"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    ov = report["executive_overview"]
    rca_highlights = sorted(
        report["incident_rca_daily"], key=lambda x: x["outage_minutes"], reverse=True
    )[:10]

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Telecom Data Intelligence Platform — Executive & Network Dashboard</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; margin: 24px; background: #0f172a; color: #e2e8f0; }}
  h1, h2 {{ color: #38bdf8; }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 24px; }}
  .kpi-card {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 14px; }}
  .kpi-label {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; }}
  .kpi-val {{ font-size: 22px; font-weight: 700; margin-top: 6px; color: #f8fafc; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 26px; background: #1e293b; border-radius: 8px; overflow: hidden; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid #334155; text-align: left; font-size: 13px; }}
  th {{ background: #0b1220; color: #7dd3fc; }}
  .note {{ color: #94a3b8; font-size: 12px; }}
</style>
</head>
<body>
<h1>Telecom Data Intelligence Platform — Gold Warehouse Reports</h1>
<p class="note">Generated at {html.escape(report["generated_at_utc"])} from PostgreSQL <code>gold.*</code> marts.</p>

<h2>1. Executive Overview</h2>
<div class="kpi-grid">
  <div class="kpi-card"><div class="kpi-label">Total Subscriptions</div><div class="kpi-val">{ov.get("total_subscriptions", 0)}</div></div>
  <div class="kpi-card"><div class="kpi-label">Active Subscriptions</div><div class="kpi-val">{ov.get("active_subscriptions", 0)}</div></div>
  <div class="kpi-card"><div class="kpi-label">Churn Rate</div><div class="kpi-val">{ov.get("churn_rate_pct", 0)}%</div></div>
  <div class="kpi-card"><div class="kpi-label">Total Revenue (VND)</div><div class="kpi-val">{ov.get("total_revenue_vnd", 0):,.0f}</div></div>
  <div class="kpi-card"><div class="kpi-label">ARPU (VND)</div><div class="kpi-val">{ov.get("arpu_vnd", 0):,.0f}</div></div>
</div>

<h2>2. Network Performance by Region & Technology</h2>
{_render_table(report["network_performance"], ["region_name", "tech_code", "cell_days", "avg_availability_pct", "avg_drop_rate_pct", "avg_throughput_mbps", "avg_p95_latency_ms", "avg_congestion_pct", "total_outage_minutes"])}

<h2>3. Customer Experience & Churn by Region</h2>
{_render_table(report["customer_experience"], ["region_name", "customers", "churned_customers", "churn_rate_pct", "total_complaints", "avg_experienced_throughput_mbps"])}

<h2>4. Revenue by Region & Segment</h2>
{_render_table(report["revenue_by_region_segment"][:12], ["region_name", "segment", "customers", "total_revenue_vnd", "arpu_vnd"])}

<h2>5. Incident Root Cause Analysis (Top 10 Worst Outage Days in Most-Impacted Region)</h2>
{_render_table(rca_highlights, ["metric_date", "region_name", "availability_pct", "avg_throughput_mbps", "avg_drop_rate_pct", "outage_minutes", "complaints", "revenue_vnd"])}
</body>
</html>
"""
    html_path = target_dir / "telecom_executive_dashboard.html"
    html_path.write_text(html_doc, encoding="utf-8")
    return json_path, html_path
