# Telecom Business Metric & KPI Definitions

Every KPI in this lab has an explicit formula, numerator, denominator, and documented assumption.

## 1. Executive & Commercial KPIs

| KPI | Formula | Numerator | Denominator | Assumptions |
| :--- | :--- | :--- | :--- | :--- |
| **Total Subscribers** | `COUNT(DISTINCT subscription_id)` | Total subscriptions in `dim_subscription` | N/A | Includes active and churned lines |
| **Active Subscribers** | `COUNT(DISTINCT subscription_id)` where `status = 'ACTIVE'` | Active subscriptions | N/A | Snapshot at report end date |
| **Total Revenue (VND)** | `SUM(amount_vnd)` | Sum of validated `fact_recharge.amount_vnd` | N/A | Combines prepaid top-ups & postpaid billing |
| **ARPU (VND)** | `Total Revenue / Active Subscribers` | Total monthly/period revenue | Active subscribers | Simplified period ARPU across active base |
| **Churn Rate (%)** | `(Churned Customers / Total Customers) * 100` | Customers with `status = 'CHURNED'` | Total customers | Cumulative period churn over observation window |

## 2. Radio Network Performance KPIs

| KPI | Formula | Unit | Operator Definition / Assumption |
| :--- | :--- | :--- | :--- |
| **Cell Availability (%)** | `AVG(availability_pct)` | `%` | `(Scheduled Time - Unplanned Outage Time) / Scheduled Time * 100` |
| **Call/Session Accessibility (%)** | `AVG(accessibility_pct)` | `%` | Percentage of RRC/session attach attempts succeeding |
| **Session Drop Rate (%)** | `AVG(drop_rate_pct)` | `%` | Percentage of established sessions terminating abnormally |
| **Avg Downlink Throughput** | `AVG(avg_throughput_mbps)` | `Mbps` | Mean active user downlink throughput per cell-day |
| **P95 Latency** | `AVG(p95_latency_ms)` | `ms` | 95th percentile round-trip radio+backhaul latency |
| **Congestion Rate (%)** | `AVG(congestion_pct)` | `%` | PRB / backhaul utilization severity index (`0–100%`) |

## 3. Customer Experience & Diagnostic RCA

- **Poor Network Experience:** Subscriptions exposed to `avg_throughput_mbps < 20` (for 4G/5G) or `drop_rate_pct > 3%` or cell outage events.
- **Incident RCA Comparison:** Compares **Pre-Incident**, **During-Incident**, and **Post-Incident** windows in the affected region across Availability, Outage Minutes, Avg Throughput, Complaints, Revenue, and Churn events.
