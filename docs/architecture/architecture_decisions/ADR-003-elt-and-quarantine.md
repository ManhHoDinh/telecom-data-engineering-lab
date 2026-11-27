# ADR-003: Bronze JSONB Landing, Quarantine Routing, and Watermark Lookback

- **Status:** Accepted
- **Date:** 2026-11-27
- **Phase:** Phase 4

## Context

Telecom telemetry arrives with duplicates, missing values, format drift (`YYYY/MM/DD`, lowercase IDs), negative metrics, broken foreign keys, late-arriving records (2–6 days behind), and schema evolution (`v1` -> `v2` adding `firmware_version` and `signal_rsrp_dbm`).

## Decision

1. Persist every scoped source row unchanged into `bronze.raw_records` (`JSONB` + `schema_version` + `run_id`) before transformation.
2. Enforce strict validation and normalization in `src/quality/validator.py`, routing invalid records to `silver.quarantine_records` and `data/quarantine/*.jsonl` instead of silently dropping or crashing the entire batch.
3. Apply a 7-day watermark lookback window (`last_watermark_date - 7 days`) in `incremental` mode combined with idempotent `ON CONFLICT DO UPDATE` upserts so late-arriving records are captured without creating duplicates.
4. Assert per-entity reconciliation (`read == loaded + quarantined + duplicates_removed`) inside the transaction.
