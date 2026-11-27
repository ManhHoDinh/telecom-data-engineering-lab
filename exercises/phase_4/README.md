# Phase 4 Exercises — ELT Pipelines, Idempotency & Backfill

1. Kiểm tra audit table của pipeline trong PostgreSQL:
   ```sql
   SELECT run_id, run_mode, status, rows_read, rows_loaded, rows_quarantined, duplicates_removed
   FROM ops.pipeline_runs
   ORDER BY started_at DESC;
   ```
2. Kiểm tra các lý do dữ liệu bị cách ly:
   ```sql
   SELECT entity_name, reason, COUNT(*)
   FROM silver.quarantine_records
   GROUP BY entity_name, reason
   ORDER BY COUNT(*) DESC;
   ```
3. Thử nghiệm **Incremental** và **Backfill**:
   ```powershell
   uv run python scripts/utilities/run_pipeline.py --input-dir data/raw/small --mode incremental
   uv run python scripts/utilities/run_pipeline.py --input-dir data/raw/small --mode backfill --start-date 2026-10-15 --end-date 2026-10-20
   ```
   Xác minh tổng số dòng trong `silver.usage_records` không bị nhân đôi sau khi chạy lại.
