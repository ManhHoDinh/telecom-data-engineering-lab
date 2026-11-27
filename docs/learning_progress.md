# Learning Progress Tracker

> Rule: A phase's **Learner Mastery** is marked `COMPLETED` only after you can explain the concepts and solve its exercises independently — never merely because code exists.

## Platform Status Summary

- **Infrastructure & Codebase (Phases 0–10):** Built and verified locally on Windows 11 + Docker PostgreSQL 16 + `uv` Python 3.13 + `dbt-postgres` + `duckdb` + `scikit-learn`.
- **Current Learner Checkpoint:** **Phase 0 & Phase 1** (`exercises/phase_0/README.md`, `sql/exercises/01_first_exploration.sql`).

## Phase Checklist (For You to Complete & Review with Mentor)

- [ ] **Phase 0:** Complete [exercises/phase_0/README.md](../../exercises/phase_0/README.md) & `01_first_exploration.sql`
- [ ] **Phase 1:** Complete [exercises/phase_1/README.md](../../exercises/phase_1/README.md) using `profile_data.py`
- [ ] **Phase 2:** Complete `sql/exercises/02`–`05` before checking `sql/solutions/`
- [ ] **Phase 3:** Complete [exercises/phase_3/README.md](../../exercises/phase_3/README.md) (`schema_version=v2` & guardrails)
- [ ] **Phase 4:** Complete [exercises/phase_4/README.md](../../exercises/phase_4/README.md) (incremental & backfill)
- [ ] **Phase 5–6:** Review `dbt/models/marts/` & `ADR-002`, run `dbt test`
- [ ] **Phase 7:** Analyze the simulated `REG-HCM` incident in `dashboards/telecom_executive_dashboard.html`
- [ ] **Phase 8:** Compare `run_benchmark.py` results and review `spark/jobs/aggregate_network_kpis.py`
- [ ] **Phase 9:** Review `ml/evaluation/ml_metrics_report.json` & leakage prevention in `ml/features/build_features.py`
- [ ] **Phase 10:** Walk through `docs/runbooks/incident_and_backfill_runbook.md` and answer the 100x scaling challenge
