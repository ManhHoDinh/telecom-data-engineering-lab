# Data Dictionary — Phase 0 Sample Tables (`telecom` schema)

All Phase 0 tables live in PostgreSQL schema `telecom` and are loaded from `data/sample/*.csv`.

---

## 1. `telecom.regions`

- **Description:** Geographic operating regions of the telecom operator.
- **Grain:** 1 row = 1 telecom region.
- **Primary Key:** `region_id`
- **Foreign Keys:** None

| Column | Data Type | Nullable | Business Definition | Example | Quality Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `region_id` | `VARCHAR(16)` | NO | Unique region identifier | `REG-HN` | Unique, non-empty |
| `region_name` | `VARCHAR(100)` | NO | Human-readable region name | `Hanoi Metro` | Non-empty |
| `area_type` | `VARCHAR(20)` | NO | Urbanization tier | `Urban` | In `('Urban', 'Suburban', 'Rural')` |
| `population_estimate` | `INTEGER` | NO | Estimated regional population | `8500000` | `> 0` |

---

## 2. `telecom.cell_towers`

- **Description:** Radio cell tower sites providing mobile coverage.
- **Grain:** 1 row = 1 physical cell tower site.
- **Primary Key:** `tower_id`
- **Foreign Keys:** `region_id` -> `telecom.regions(region_id)`

| Column | Data Type | Nullable | Business Definition | Example | Quality Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `tower_id` | `VARCHAR(16)` | NO | Unique cell tower code | `TWR-HN-001` | Unique, non-empty |
| `region_id` | `VARCHAR(16)` | NO | Region where the tower operates | `REG-HN` | Valid FK to `regions` |
| `technology` | `VARCHAR(10)` | NO | Primary radio access technology | `5G` | In `('2G', '3G', '4G_LTE', '5G')` |
| `capacity_mbps` | `INTEGER` | NO | Nominal backhaul/sector capacity in Mbps | `1000` | `> 0` |
| `status` | `VARCHAR(20)` | NO | Current operational state | `ACTIVE` | In `('ACTIVE', 'MAINTENANCE', 'OUTAGE')` |
| `installed_date` | `DATE` | NO | Date tower entered service | `2023-05-10` | Valid date |

---

## 3. `telecom.mobile_plans`

- **Description:** Commercial mobile tariff plans offered to subscribers.
- **Grain:** 1 row = 1 mobile plan catalog entry.
- **Primary Key:** `plan_id`
- **Foreign Keys:** None

| Column | Data Type | Nullable | Business Definition | Example | Quality Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `plan_id` | `VARCHAR(16)` | NO | Unique plan code | `PLN-5G-PRO` | Unique |
| `plan_name` | `VARCHAR(100)` | NO | Commercial plan name | `5G Ultra Unlimited` | Non-empty |
| `billing_type` | `VARCHAR(20)` | NO | Payment model | `POSTPAID` | In `('PREPAID', 'POSTPAID')` |
| `monthly_fee_vnd` | `NUMERIC(12,2)` | NO | Base monthly subscription price (VND) | `299000.00` | `>= 0` |
| `data_allowance_gb` | `NUMERIC(8,2)` | NO | Monthly high-speed data quota in GB | `150.00` | `>= 0` |
| `voice_minutes` | `INTEGER` | NO | Included voice minutes per cycle | `1000` | `>= 0` |

---

## 4. `telecom.customers`

- **Description:** Synthetic individual or business telecom customers (no real PII).
- **Grain:** 1 row = 1 customer account.
- **Primary Key:** `customer_id`
- **Foreign Keys:** `region_id` -> `telecom.regions(region_id)`

| Column | Data Type | Nullable | Business Definition | Example | Quality Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `customer_id` | `VARCHAR(16)` | NO | Synthetic customer ID | `CUST-0001` | Unique |
| `region_id` | `VARCHAR(16)` | NO | Primary home region of customer | `REG-HN` | Valid FK to `regions` |
| `segment` | `VARCHAR(20)` | NO | Customer tier | `HIGH_VALUE` | In `('MASS', 'STANDARD', 'HIGH_VALUE', 'ENTERPRISE')` |
| `age_group` | `VARCHAR(16)` | YES | Coarse age bracket (nullable if unknown) | `25-34` | Nullable |
| `signup_date` | `DATE` | NO | Customer onboarding date | `2024-01-15` | Valid date |
| `status` | `VARCHAR(20)` | NO | Account status | `ACTIVE` | In `('ACTIVE', 'SUSPENDED', 'CHURNED')` |

---

## 5. `telecom.subscriptions`

- **Description:** Mobile service subscriptions linking a customer to a mobile plan.
- **Grain:** 1 row = 1 subscription contract / SIM line.
- **Primary Key:** `subscription_id`
- **Foreign Keys:**
  - `customer_id` -> `telecom.customers(customer_id)`
  - `plan_id` -> `telecom.mobile_plans(plan_id)`

| Column | Data Type | Nullable | Business Definition | Example | Quality Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `subscription_id` | `VARCHAR(16)` | NO | Unique subscription ID | `SUB-0001` | Unique |
| `customer_id` | `VARCHAR(16)` | NO | Owning customer | `CUST-0001` | Valid FK to `customers` |
| `plan_id` | `VARCHAR(16)` | NO | Subscribed tariff plan | `PLN-5G-PRO` | Valid FK to `mobile_plans` |
| `activation_date` | `DATE` | NO | Date SIM/subscription became active | `2024-01-15` | `<= expiration_date` when not null |
| `expiration_date` | `DATE` | YES | End date if cancelled/expired (`NULL` = ongoing) | `NULL` | `>= activation_date` when present |
| `status` | `VARCHAR(20)` | NO | Subscription lifecycle status | `ACTIVE` | In `('ACTIVE', 'EXPIRED', 'CANCELLED')` |

---

## 6. `telecom.usage_records`

- **Description:** Daily aggregated session usage per subscription and serving cell tower.
- **Grain:** 1 row = 1 usage event record (`usage_id`), representing usage of 1 subscription on 1 tower on 1 date.
- **Primary Key:** `usage_id`
- **Foreign Keys:**
  - `subscription_id` -> `telecom.subscriptions(subscription_id)`
  - `tower_id` -> `telecom.cell_towers(tower_id)`

| Column | Data Type | Nullable | Business Definition | Example | Quality Rules |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `usage_id` | `VARCHAR(24)` | NO | Unique usage record ID | `USG-00001` | Unique |
| `subscription_id` | `VARCHAR(16)` | NO | Generating subscription | `SUB-0001` | Valid FK to `subscriptions` |
| `tower_id` | `VARCHAR(16)` | NO | Serving cell tower | `TWR-HN-001` | Valid FK to `cell_towers` |
| `usage_date` | `DATE` | NO | Date of usage | `2026-11-01` | Valid date |
| `data_mb` | `NUMERIC(10,2)` | NO | Mobile data consumed (MB) | `1450.50` | `>= 0` |
| `voice_minutes` | `INTEGER` | NO | Call duration (minutes) | `18` | `>= 0` |
| `sms_count` | `INTEGER` | NO | Number of SMS sent | `3` | `>= 0` |
| `avg_throughput_mbps` | `NUMERIC(8,2)` | YES | Measured average throughput (`NULL` if tower outage/unmeasured) | `84.20` | `>= 0` when not null |
