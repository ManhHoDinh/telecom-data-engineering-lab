# Learning Progress Tracker

> Rule: A phase is marked `COMPLETED` only when the code/infrastructure works AND the learner can explain the core concepts and complete the hands-on exercises independently.

## Phase 0 — Environment & Engineering Foundations

- **Status:** `IN_PROGRESS`
- **Concepts Covered:**
  - Local hardware & OS inspection (CPU, RAM, disk, ports, services)
  - Containerized PostgreSQL vs host installation
  - Virtual environments (`uv` / `venv`) & pinned dependencies
  - Environment variables (`.env` vs `.env.example`, secret hygiene)
  - Idempotent data loading (`ON CONFLICT DO UPDATE`)
  - Automated setup validation and `pytest`
- **Hands-On Work Completed:**
  - Scaffolded `telecom-data-engineering-lab` repository
  - Configured Docker Compose for `postgres:16.6-bookworm`
  - Loaded `tiny` telecom sample dataset into `telecom` schema
- **Exercises Completed:**
  - [ ] `exercises/phase_0/README.md` (Learner tasks)
  - [ ] `sql/exercises/01_first_exploration.sql` (First SQL inspection)
- **Knowledge Gaps to Verify:**
  - Explain what port `5432` and Docker named volume `pg_data` do
  - Run `psql` inside Docker and interpret table grain for all 6 sample tables
- **Next Milestone:** Complete Phase 0 exercises and move to **Phase 1 — Pure Data Fundamentals**.

## Phase 1–10

- **Status:** `NOT_STARTED` (Unlocked progressively after Phase 0 verification)
