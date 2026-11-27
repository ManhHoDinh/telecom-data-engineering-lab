"""Deterministic synthetic Telecom Data Intelligence generator.

Models realistic relationships across regions, radio technologies (2G/3G/4G_LTE/5G),
cell towers, mobile plans, customers, subscriptions, recharges, usage, network
sessions, network events, outages, maintenance, complaints, churn, and cell KPIs.
Also supports controlled data-quality defect injection and schema evolution.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import random
from typing import Any

from src.common.config import PROJECT_ROOT
from src.data_generator.config import GeneratorConfig, check_hardware_guardrail


REGION_CATALOG = [
    ("REG-HN", "Hanoi Metro", "Urban", 8_500_000, 1.35),
    ("REG-HCM", "Ho Chi Minh City", "Urban", 9_400_000, 1.45),
    ("REG-DN", "Da Nang", "Urban", 1_250_000, 1.15),
    ("REG-HP", "Hai Phong", "Suburban", 2_100_000, 1.00),
    ("REG-CT", "Can Tho", "Suburban", 1_280_000, 0.95),
    ("REG-BD", "Binh Duong", "Suburban", 2_600_000, 1.10),
    ("REG-QNA", "Quang Nam", "Rural", 1_520_000, 0.75),
    ("REG-LCI", "Lao Cai", "Rural", 770_000, 0.65),
    ("REG-NA", "Nghe An", "Suburban", 3_400_000, 0.85),
    ("REG-KH", "Khanh Hoa", "Suburban", 1_270_000, 0.95),
]

TECH_SPECS = [
    ("2G", "GSM 900/1800", 0.3, 180.0, 20),
    ("3G", "UMTS 2100", 21.0, 65.0, 42),
    ("4G_LTE", "LTE 1800/2600", 150.0, 28.0, 300),
    ("5G", "NR 3500", 850.0, 11.0, 1000),
]

PLAN_CATALOG = [
    ("PLN-BASIC-PRE", "Prepaid Basic 4G", "PREPAID", 70_000.0, 15.0, 100),
    ("PLN-STD-PRE", "Prepaid Stream 4G", "PREPAID", 120_000.0, 45.0, 300),
    ("PLN-DATA-PRE", "Prepaid Max 5G", "PREPAID", 199_000.0, 90.0, 500),
    ("PLN-5G-PRO", "5G Ultra Unlimited", "POSTPAID", 299_000.0, 150.0, 1000),
    ("PLN-ENT-5G", "Enterprise Priority 5G", "POSTPAID", 499_000.0, 300.0, 2500),
]

SEGMENT_WEIGHTS = [
    ("MASS", 0.42, 0.7),
    ("STANDARD", 0.35, 1.0),
    ("HIGH_VALUE", 0.17, 1.6),
    ("ENTERPRISE", 0.06, 2.3),
]

AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55+"]

# Diurnal weights (hour 0..23): low overnight, morning ramp, evening peak 19h-22h
HOURLY_TRAFFIC_WEIGHTS = [
    0.015, 0.010, 0.008, 0.007, 0.008, 0.014,
    0.028, 0.045, 0.058, 0.060, 0.056, 0.054,
    0.058, 0.052, 0.050, 0.052, 0.056, 0.064,
    0.072, 0.084, 0.088, 0.076, 0.052, 0.033,
]


@dataclass
class GenerationSummary:
    """Counts and file locations emitted by a synthetic data generation run."""

    output_dir: Path
    preset: str
    seed: int
    schema_version: str
    entity_counts: dict[str, int]


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _inject_csv_defects(
    rows: list[dict[str, Any]],
    rng: random.Random,
    config: GeneratorConfig,
    nullable_cols: list[str],
    numeric_cols: list[str],
    date_col: str | None,
    batch_end_date: date,
) -> list[dict[str, Any]]:
    """Inject realistic duplicates, nulls, format drift, late arrivals, and invalid values."""
    if not rows:
        return rows

    mutated: list[dict[str, Any]] = []
    defects = config.defects

    for idx, row in enumerate(rows):
        item = dict(row)

        # Missing / NULL injection
        for col in nullable_cols:
            if rng.random() < defects.null_rate:
                item[col] = ""

        # Inconsistent format (whitespace, casing, slash-separated date)
        if rng.random() < defects.inconsistent_format_rate:
            if "region_id" in item and item["region_id"]:
                item["region_id"] = f" {item['region_id'].lower()} "
            elif date_col and item.get(date_col):
                item[date_col] = str(item[date_col]).replace("-", "/")

        # Late-arriving data simulation (ingestion batch is newer than event date)
        if date_col and rng.random() < defects.late_arrival_rate:
            lag_days = rng.randint(2, 6)
            item["_ingested_batch_date"] = (batch_end_date + timedelta(days=lag_days)).isoformat()
        elif "_ingested_batch_date" not in item:
            item["_ingested_batch_date"] = batch_end_date.isoformat()

        # Invalid values (negative metrics or broken FK)
        if rng.random() < defects.invalid_rate:
            if numeric_cols and idx % 2 == 0:
                target_col = rng.choice(numeric_cols)
                item[target_col] = -abs(float(item[target_col] or 10.0))
            elif "tower_id" in item:
                item["tower_id"] = "TWR-UNKNOWN-999"
            elif "subscription_id" in item:
                item["subscription_id"] = "SUB-INVALID-999"

        mutated.append(item)

        # Duplicate record injection
        if rng.random() < defects.duplicate_rate:
            mutated.append(dict(item))

    return mutated


def generate_telecom_dataset(
    config: GeneratorConfig,
    output_dir: Path | None = None,
    inject_defects: bool = True,
    force: bool = False,
) -> GenerationSummary:
    """Generate all synthetic telecom entities deterministically."""
    target_dir = output_dir or (PROJECT_ROOT / "data" / "raw" / config.preset_name)
    check_hardware_guardrail(config, target_dir, force=force)
    target_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(config.seed)
    start_dt = date.fromisoformat(config.start_date)
    end_dt = start_dt + timedelta(days=config.days - 1)

    # 1. Regions & Technologies
    selected_regions = REGION_CATALOG[: config.num_regions]
    regions = [
        {
            "region_id": r_id,
            "region_name": r_name,
            "area_type": area_type,
            "population_estimate": pop,
        }
        for r_id, r_name, area_type, pop, _ in selected_regions
    ]
    region_weight_map = {r[0]: r[4] for r in selected_regions}
    region_area_map = {r[0]: r[2] for r in selected_regions}

    network_technologies = [
        {
            "tech_code": code,
            "standard_name": std_name,
            "theoretical_max_mbps": max_mbps,
            "base_latency_ms": base_lat,
            "nominal_capacity_mbps": cap,
        }
        for code, std_name, max_mbps, base_lat, cap in TECH_SPECS
    ]

    # 2. Cell Towers (Urban areas get more 5G/4G towers)
    towers: list[dict[str, Any]] = []
    towers_by_region: dict[str, list[dict[str, Any]]] = {r["region_id"]: [] for r in regions}
    for idx in range(1, config.num_towers + 1):
        reg = selected_regions[(idx - 1) % len(selected_regions)]
        r_id, _, area_type, _, _ = reg
        if area_type == "Urban":
            tech = rng.choices(["5G", "4G_LTE", "3G"], weights=[0.45, 0.48, 0.07], k=1)[0]
        elif area_type == "Suburban":
            tech = rng.choices(["5G", "4G_LTE", "3G"], weights=[0.20, 0.65, 0.15], k=1)[0]
        else:
            tech = rng.choices(["4G_LTE", "3G", "2G"], weights=[0.55, 0.30, 0.15], k=1)[0]

        cap = {"5G": 1000, "4G_LTE": 300, "3G": 42, "2G": 2}[tech]
        installed = start_dt - timedelta(days=rng.randint(120, 1800))
        tower = {
            "tower_id": f"TWR-{r_id.split('-')[1]}-{idx:03d}",
            "region_id": r_id,
            "technology": tech,
            "capacity_mbps": cap,
            "status": "ACTIVE",
            "installed_date": installed.isoformat(),
        }
        towers.append(tower)
        towers_by_region[r_id].append(tower)

    # 3. Mobile Plans
    plans = [
        {
            "plan_id": p_id,
            "plan_name": p_name,
            "billing_type": b_type,
            "monthly_fee_vnd": f"{fee:.2f}",
            "data_allowance_gb": f"{gb:.2f}",
            "voice_minutes": mins,
        }
        for p_id, p_name, b_type, fee, gb, mins in PLAN_CATALOG
    ]
    plan_map = {p[0]: p for p in PLAN_CATALOG}

    # 4. Customers & Subscriptions
    reg_ids = [r["region_id"] for r in regions]
    reg_weights = [region_weight_map[rid] for rid in reg_ids]
    seg_names = [s[0] for s in SEGMENT_WEIGHTS]
    seg_probs = [s[1] for s in SEGMENT_WEIGHTS]
    seg_mult = {s[0]: s[2] for s in SEGMENT_WEIGHTS}

    customers: list[dict[str, Any]] = []
    subscriptions: list[dict[str, Any]] = []
    sub_meta: dict[str, dict[str, Any]] = {}
    sub_counter = 1

    for c_idx in range(1, config.num_customers + 1):
        cust_id = f"CUST-{c_idx:05d}"
        r_id = rng.choices(reg_ids, weights=reg_weights, k=1)[0]
        segment = rng.choices(seg_names, weights=seg_probs, k=1)[0]
        age_group = "" if segment == "ENTERPRISE" else rng.choice(AGE_GROUPS)
        tenure_days = rng.randint(25, 1100)
        signup = start_dt - timedelta(days=tenure_days)

        customers.append(
            {
                "customer_id": cust_id,
                "region_id": r_id,
                "segment": segment,
                "age_group": age_group,
                "signup_date": signup.isoformat(),
                "status": "ACTIVE",
            }
        )

        # Pick plan aligned with segment
        if segment == "ENTERPRISE":
            plan_id = rng.choice(["PLN-ENT-5G", "PLN-5G-PRO"])
        elif segment == "HIGH_VALUE":
            plan_id = rng.choice(["PLN-5G-PRO", "PLN-DATA-PRE"])
        elif segment == "STANDARD":
            plan_id = rng.choice(["PLN-STD-PRE", "PLN-DATA-PRE", "PLN-5G-PRO"])
        else:
            plan_id = rng.choice(["PLN-BASIC-PRE", "PLN-STD-PRE"])

        sub_id = f"SUB-{sub_counter:05d}"
        sub_counter += 1
        subscriptions.append(
            {
                "subscription_id": sub_id,
                "customer_id": cust_id,
                "plan_id": plan_id,
                "activation_date": signup.isoformat(),
                "expiration_date": "",
                "status": "ACTIVE",
            }
        )
        sub_meta[sub_id] = {
            "customer_id": cust_id,
            "region_id": r_id,
            "segment": segment,
            "plan_id": plan_id,
            "billing_type": plan_map[plan_id][2],
            "monthly_fee_vnd": plan_map[plan_id][3],
            "signup_date": signup,
            "active": True,
        }

    # 5. Network Maintenance & Outages (including an incident window in incident_region!)
    maintenance_rows: list[dict[str, Any]] = []
    outage_rows: list[dict[str, Any]] = []
    outage_lookup: dict[tuple[str, date], float] = {}  # (tower_id, day) -> severity 0..1
    maint_counter = 1
    outage_counter = 1

    incident_start = end_dt - timedelta(days=min(10, max(2, config.days // 3)))
    incident_end = end_dt - timedelta(days=min(3, max(1, config.days // 10)))

    for d_offset in range(config.days):
        cur_day = start_dt + timedelta(days=d_offset)
        for tower in towers:
            t_id = tower["tower_id"]
            r_id = tower["region_id"]

            # Scheduled maintenance (mostly 01:00-04:00 AM)
            if rng.random() < 0.008:
                duration_min = rng.choice([45, 60, 90, 120])
                maintenance_rows.append(
                    {
                        "maintenance_id": f"MNT-{maint_counter:05d}",
                        "tower_id": t_id,
                        "maintenance_date": cur_day.isoformat(),
                        "start_hour": rng.randint(1, 3),
                        "duration_minutes": duration_min,
                        "reason": rng.choice(["FIRMWARE_UPGRADE", "BACKHAUL_CHECK", "ANTENNA_TILT"]),
                    }
                )
                maint_counter += 1

            # Outages: normal background + elevated incident window in incident_region
            in_incident = (
                r_id == config.incident_region and incident_start <= cur_day <= incident_end
            )
            eff_prob = config.outage_probability * (6.5 if in_incident else 1.0)
            if rng.random() < eff_prob:
                duration_min = rng.randint(90, 420) if in_incident else rng.randint(25, 180)
                severity = min(0.95, duration_min / 480.0)
                outage_lookup[(t_id, cur_day)] = severity
                outage_rows.append(
                    {
                        "outage_id": f"OUT-{outage_counter:05d}",
                        "tower_id": t_id,
                        "region_id": r_id,
                        "outage_date": cur_day.isoformat(),
                        "start_hour": rng.randint(8, 21),
                        "duration_minutes": duration_min,
                        "root_cause": rng.choice(
                            ["FIBER_CUT", "POWER_FAILURE", "RADIO_CONGESTION", "CORE_LINK_FLAP"]
                        ),
                        "severity": "CRITICAL" if duration_min >= 180 else "MAJOR",
                    }
                )
                outage_counter += 1

    # 6. Network Performance Metrics (tower x day), Sessions (JSONL), Usage, Events, Recharges, Complaints, Churn
    perf_rows: list[dict[str, Any]] = []
    session_rows: list[dict[str, Any]] = []
    event_rows: list[dict[str, Any]] = []
    usage_rows: list[dict[str, Any]] = []
    recharge_rows: list[dict[str, Any]] = []
    complaint_rows: list[dict[str, Any]] = []
    churn_rows: list[dict[str, Any]] = []

    sub_poor_experience: dict[str, int] = {sid: 0 for sid in sub_meta}
    sub_complaint_count: dict[str, int] = {sid: 0 for sid in sub_meta}

    perf_counter = 1
    sess_counter = 1
    evt_counter = 1
    usg_counter = 1
    rch_counter = 1
    cmp_counter = 1
    chr_counter = 1

    active_sub_ids = list(sub_meta.keys())

    for d_offset in range(config.days):
        cur_day = start_dt + timedelta(days=d_offset)
        is_weekend = cur_day.weekday() >= 5
        day_factor = 1.12 if is_weekend else 1.0

        # Tower-level daily KPIs
        tower_day_quality: dict[str, tuple[float, float, float]] = {}
        for tower in towers:
            t_id = tower["tower_id"]
            r_id = tower["region_id"]
            tech = tower["technology"]
            area = region_area_map[r_id]
            out_sev = outage_lookup.get((t_id, cur_day), 0.0)

            base_avail = 99.85 if tech in ("5G", "4G_LTE") else 99.4
            availability = max(45.0, base_avail - out_sev * 42.0 - rng.uniform(0, 0.4))
            congestion = min(
                95.0,
                (18.0 if area == "Urban" else 8.0)
                * day_factor
                + out_sev * 45.0
                + rng.uniform(0, 12.0),
            )
            accessibility = max(60.0, 99.5 - out_sev * 25.0 - congestion * 0.08)
            drop_rate = min(22.0, 0.4 + out_sev * 12.0 + congestion * 0.05)

            nom_tp = {"5G": 165.0, "4G_LTE": 36.0, "3G": 8.5, "2G": 0.15}[tech]
            avg_tp = max(0.05, nom_tp * (1.0 - congestion / 130.0) * (1.0 - out_sev * 0.7))
            base_lat = {"5G": 12.0, "4G_LTE": 29.0, "3G": 68.0, "2G": 190.0}[tech]
            latency = base_lat * (1.0 + congestion / 80.0 + out_sev * 1.5)

            tower_day_quality[t_id] = (avg_tp, drop_rate, congestion)
            perf_rows.append(
                {
                    "metric_id": f"KPI-{perf_counter:06d}",
                    "tower_id": t_id,
                    "region_id": r_id,
                    "metric_date": cur_day.isoformat(),
                    "technology": tech,
                    "availability_pct": round(availability, 2),
                    "accessibility_pct": round(accessibility, 2),
                    "drop_rate_pct": round(drop_rate, 2),
                    "avg_throughput_mbps": round(avg_tp, 2),
                    "p95_latency_ms": round(latency, 2),
                    "congestion_pct": round(congestion, 2),
                }
            )
            perf_counter += 1

            if out_sev > 0:
                evt_payload = {
                    "event_id": f"EVT-{evt_counter:07d}",
                    "tower_id": t_id,
                    "event_type": "OUTAGE_DETECTED",
                    "severity": "CRITICAL" if out_sev > 0.4 else "MAJOR",
                    "event_timestamp": f"{cur_day.isoformat()}T{rng.randint(8, 20):02d}:15:00Z",
                    "schema_version": config.schema_version,
                }
                if config.schema_version == "v2":
                    evt_payload["firmware_version"] = "RAN-24.11.2"
                    evt_payload["signal_rsrp_dbm"] = round(rng.uniform(-118.0, -98.0), 1)
                event_rows.append(evt_payload)
                evt_counter += 1

        # Subscription-level daily sessions, usage, recharges, complaints, churn
        for sid in list(active_sub_ids):
            meta = sub_meta[sid]
            if not meta["active"]:
                continue

            r_id = meta["region_id"]
            seg = meta["segment"]
            region_towers = towers_by_region[r_id]
            in_incident = (
                r_id == config.incident_region and incident_start <= cur_day <= incident_end
            )

            # Incident reduces active traffic slightly and triggers recharges/churn shifts
            n_sessions = rng.randint(1, max(1, int(round(config.avg_sessions_per_sub_day * 1.4))))
            if in_incident and rng.random() < 0.35:
                n_sessions = max(0, n_sessions - 1)

            daily_data_mb = 0.0
            daily_voice_min = 0
            daily_sms = 0
            daily_tp_sum = 0.0
            serving_tower = rng.choice(region_towers)

            for _ in range(n_sessions):
                tower = rng.choice(region_towers)
                serving_tower = tower
                t_id = tower["tower_id"]
                avg_tp, drop_rate, congestion = tower_day_quality[t_id]
                hour = rng.choices(range(24), weights=HOURLY_TRAFFIC_WEIGHTS, k=1)[0]
                peak_penalty = 0.72 if 19 <= hour <= 22 else 1.0
                sess_tp = max(0.05, avg_tp * peak_penalty * rng.uniform(0.75, 1.20))
                dropped = rng.random() < (drop_rate / 100.0)

                base_mb = 420.0 * seg_mult[seg] * day_factor * (0.45 if dropped else 1.0)
                sess_mb = round(max(5.0, base_mb * rng.uniform(0.4, 1.8)), 2)
                sess_voice = rng.randint(0, 15)
                sess_sms = rng.randint(0, 3)

                daily_data_mb += sess_mb
                daily_voice_min += sess_voice
                daily_sms += sess_sms
                daily_tp_sum += sess_tp

                session_rows.append(
                    {
                        "session_id": f"SES-{sess_counter:07d}",
                        "subscription_id": sid,
                        "tower_id": t_id,
                        "session_timestamp": (
                            f"{cur_day.isoformat()}T{hour:02d}:{rng.randint(0, 59):02d}:00Z"
                        ),
                        "duration_sec": rng.randint(45, 2400),
                        "data_mb": sess_mb,
                        "throughput_mbps": round(sess_tp, 2),
                        "dropped": dropped,
                        "schema_version": config.schema_version,
                    }
                )
                sess_counter += 1

                if dropped or congestion > 55.0:
                    sub_poor_experience[sid] += 1
                    evt_type = "SESSION_DROP" if dropped else "CONGESTION_ALERT"
                    evt_payload = {
                        "event_id": f"EVT-{evt_counter:07d}",
                        "tower_id": t_id,
                        "subscription_id": sid,
                        "event_type": evt_type,
                        "severity": "WARNING" if not dropped else "ERROR",
                        "event_timestamp": (
                            f"{cur_day.isoformat()}T{hour:02d}:{rng.randint(0, 59):02d}:00Z"
                        ),
                        "schema_version": config.schema_version,
                    }
                    if config.schema_version == "v2":
                        evt_payload["firmware_version"] = "RAN-24.11.2"
                        evt_payload["signal_rsrp_dbm"] = round(rng.uniform(-115.0, -82.0), 1)
                    event_rows.append(evt_payload)
                    evt_counter += 1

            if n_sessions > 0:
                usage_rows.append(
                    {
                        "usage_id": f"USG-{usg_counter:07d}",
                        "subscription_id": sid,
                        "tower_id": serving_tower["tower_id"],
                        "usage_date": cur_day.isoformat(),
                        "data_mb": round(daily_data_mb, 2),
                        "voice_minutes": daily_voice_min,
                        "sms_count": daily_sms,
                        "avg_throughput_mbps": round(daily_tp_sum / n_sessions, 2),
                    }
                )
                usg_counter += 1

            # Recharge / Billing transactions
            if meta["billing_type"] == "PREPAID":
                # Prepaid recharges every ~7-14 days; drops slightly if experiencing outages
                rch_prob = 0.09 if not in_incident else 0.05
                if rng.random() < rch_prob:
                    amt = rng.choice([50_000.0, 70_000.0, 100_000.0, 120_000.0, 200_000.0])
                    recharge_rows.append(
                        {
                            "recharge_id": f"RCH-{rch_counter:07d}",
                            "subscription_id": sid,
                            "customer_id": meta["customer_id"],
                            "recharge_date": cur_day.isoformat(),
                            "amount_vnd": f"{amt:.2f}",
                            "channel": rng.choice(["MOBILE_APP", "E_WALLET", "BANK_TRANSFER", "RETAIL"]),
                        }
                    )
                    rch_counter += 1
            elif cur_day.day == 1 or d_offset == 0 and start_dt.day != 1:
                # Postpaid monthly billing on 1st of month (or initial cycle)
                if cur_day.day == 1:
                    recharge_rows.append(
                        {
                            "recharge_id": f"RCH-{rch_counter:07d}",
                            "subscription_id": sid,
                            "customer_id": meta["customer_id"],
                            "recharge_date": cur_day.isoformat(),
                            "amount_vnd": f"{meta['monthly_fee_vnd']:.2f}",
                            "channel": "AUTO_BILLING",
                        }
                    )
                    rch_counter += 1

            # Complaints correlated with poor network experience
            poor_hits = sub_poor_experience[sid]
            cmp_prob = 0.002 + min(0.18, poor_hits * 0.022)
            if rng.random() < cmp_prob:
                sub_complaint_count[sid] += 1
                complaint_rows.append(
                    {
                        "complaint_id": f"CMP-{cmp_counter:06d}",
                        "customer_id": meta["customer_id"],
                        "subscription_id": sid,
                        "tower_id": serving_tower["tower_id"],
                        "complaint_date": cur_day.isoformat(),
                        "category": (
                            rng.choice(["SLOW_DATA", "CALL_DROP", "NO_SIGNAL"])
                            if poor_hits > 0
                            else "BILLING"
                        ),
                        "resolution_status": rng.choice(["RESOLVED", "RESOLVED", "OPEN", "ESCALATED"]),
                    }
                )
                cmp_counter += 1

            # Churn probability driven by poor network experience + complaints
            if d_offset >= 5:
                churn_prob = (
                    0.0008
                    + min(0.035, poor_hits * 0.0035)
                    + min(0.04, sub_complaint_count[sid] * 0.015)
                )
                if rng.random() < churn_prob:
                    meta["active"] = False
                    churn_reason = (
                        "NETWORK_QUALITY"
                        if poor_hits >= 2 or sub_complaint_count[sid] >= 1
                        else rng.choice(["PRICE", "COMPETITOR_OFFER", "INACTIVE"])
                    )
                    churn_rows.append(
                        {
                            "churn_id": f"CHR-{chr_counter:06d}",
                            "customer_id": meta["customer_id"],
                            "subscription_id": sid,
                            "churn_date": cur_day.isoformat(),
                            "churn_reason": churn_reason,
                        }
                    )
                    chr_counter += 1
                    # Update customer/subscription final snapshot status
                    for sub_rec in subscriptions:
                        if sub_rec["subscription_id"] == sid:
                            sub_rec["expiration_date"] = cur_day.isoformat()
                            sub_rec["status"] = "CANCELLED"
                            break
                    for cust_rec in customers:
                        if cust_rec["customer_id"] == meta["customer_id"]:
                            cust_rec["status"] = "CHURNED"
                            break

    # 7. Inject optional data-quality defects on transactional datasets
    if inject_defects:
        usage_rows = _inject_csv_defects(
            usage_rows,
            rng,
            config,
            nullable_cols=["avg_throughput_mbps"],
            numeric_cols=["data_mb", "voice_minutes"],
            date_col="usage_date",
            batch_end_date=end_dt,
        )
        recharge_rows = _inject_csv_defects(
            recharge_rows,
            rng,
            config,
            nullable_cols=[],
            numeric_cols=["amount_vnd"],
            date_col="recharge_date",
            batch_end_date=end_dt,
        )
        customers_out = _inject_csv_defects(
            customers,
            rng,
            config,
            nullable_cols=["age_group"],
            numeric_cols=[],
            date_col=None,
            batch_end_date=end_dt,
        )
    else:
        customers_out = customers

    # 8. Persist CSV and JSONL files
    _write_csv(
        target_dir / "regions.csv",
        ["region_id", "region_name", "area_type", "population_estimate"],
        regions,
    )
    _write_csv(
        target_dir / "network_technologies.csv",
        ["tech_code", "standard_name", "theoretical_max_mbps", "base_latency_ms", "nominal_capacity_mbps"],
        network_technologies,
    )
    _write_csv(
        target_dir / "cell_towers.csv",
        ["tower_id", "region_id", "technology", "capacity_mbps", "status", "installed_date"],
        towers,
    )
    _write_csv(
        target_dir / "mobile_plans.csv",
        ["plan_id", "plan_name", "billing_type", "monthly_fee_vnd", "data_allowance_gb", "voice_minutes"],
        plans,
    )
    cust_cols = ["customer_id", "region_id", "segment", "age_group", "signup_date", "status"]
    if customers_out and "_ingested_batch_date" in customers_out[0]:
        cust_cols.append("_ingested_batch_date")
    _write_csv(target_dir / "customers.csv", cust_cols, customers_out)
    _write_csv(
        target_dir / "subscriptions.csv",
        ["subscription_id", "customer_id", "plan_id", "activation_date", "expiration_date", "status"],
        subscriptions,
    )
    _write_csv(
        target_dir / "network_maintenance.csv",
        ["maintenance_id", "tower_id", "maintenance_date", "start_hour", "duration_minutes", "reason"],
        maintenance_rows,
    )
    _write_csv(
        target_dir / "network_outages.csv",
        ["outage_id", "tower_id", "region_id", "outage_date", "start_hour", "duration_minutes", "root_cause", "severity"],
        outage_rows,
    )
    _write_csv(
        target_dir / "network_performance_metrics.csv",
        [
            "metric_id", "tower_id", "region_id", "metric_date", "technology",
            "availability_pct", "accessibility_pct", "drop_rate_pct",
            "avg_throughput_mbps", "p95_latency_ms", "congestion_pct",
        ],
        perf_rows,
    )
    usg_cols = [
        "usage_id", "subscription_id", "tower_id", "usage_date",
        "data_mb", "voice_minutes", "sms_count", "avg_throughput_mbps",
    ]
    if usage_rows and "_ingested_batch_date" in usage_rows[0]:
        usg_cols.append("_ingested_batch_date")
    _write_csv(target_dir / "usage_records.csv", usg_cols, usage_rows)

    rch_cols = ["recharge_id", "subscription_id", "customer_id", "recharge_date", "amount_vnd", "channel"]
    if recharge_rows and "_ingested_batch_date" in recharge_rows[0]:
        rch_cols.append("_ingested_batch_date")
    _write_csv(target_dir / "recharge_transactions.csv", rch_cols, recharge_rows)

    _write_csv(
        target_dir / "complaints.csv",
        ["complaint_id", "customer_id", "subscription_id", "tower_id", "complaint_date", "category", "resolution_status"],
        complaint_rows,
    )
    _write_csv(
        target_dir / "churn_events.csv",
        ["churn_id", "customer_id", "subscription_id", "churn_date", "churn_reason"],
        churn_rows,
    )
    _write_jsonl(target_dir / "network_sessions.jsonl", session_rows)
    _write_jsonl(target_dir / "network_events.jsonl", event_rows)

    counts = {
        "regions": len(regions),
        "network_technologies": len(network_technologies),
        "cell_towers": len(towers),
        "mobile_plans": len(plans),
        "customers": len(customers_out),
        "subscriptions": len(subscriptions),
        "network_maintenance": len(maintenance_rows),
        "network_outages": len(outage_rows),
        "network_performance_metrics": len(perf_rows),
        "usage_records": len(usage_rows),
        "recharge_transactions": len(recharge_rows),
        "complaints": len(complaint_rows),
        "churn_events": len(churn_rows),
        "network_sessions": len(session_rows),
        "network_events": len(event_rows),
    }

    manifest = {
        "preset": config.preset_name,
        "seed": config.seed,
        "start_date": config.start_date,
        "days": config.days,
        "schema_version": config.schema_version,
        "incident_region": config.incident_region,
        "inject_defects": inject_defects,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "entity_counts": counts,
    }
    (target_dir / "_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    return GenerationSummary(
        output_dir=target_dir,
        preset=config.preset_name,
        seed=config.seed,
        schema_version=config.schema_version,
        entity_counts=counts,
    )
