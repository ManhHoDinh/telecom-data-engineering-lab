# Lessons 01–05: Từ Data Fundamentals đến Local Data Infrastructure

---

## LESSON 01 — Pure Data Fundamentals (Grain, Keys, NULLs, Quality)

- **CONCEPT:** Dữ liệu có cấu trúc (Structured CSV/RDBMS) vs bán cấu trúc (Semi-structured JSONL), **Grain** (độ mịn của 1 dòng), Primary Key (PK), Foreign Key (FK), `NULL`, Duplicates, OLTP vs OLAP, và Data Lineage.
- **WHY IT MATTERS:** 80% lỗi số liệu trên báo cáo doanh thu/KPI bắt nguồn từ việc hiểu sai *grain* (ví dụ join bảng khách hàng 1-nhiều với bảng thuê bao mà quên tổng hợp trước, làm nhân đôi doanh thu).
- **REAL-WORLD EXAMPLE:** Trong tập dữ liệu Telecom, 1 khách hàng (`customers`) có thể có nhiều thuê bao (`subscriptions`), và mỗi thuê bao phát sinh hàng chục phiên mạng mỗi ngày (`network_sessions.jsonl`).
- **ARCHITECTURE:** `data/raw/*` (CSV + JSONL) $\rightarrow$ Profiler (`src/quality/profiler.py`) $\rightarrow$ Data Dictionary (`docs/data_dictionary/`).
- **HANDS-ON:** Chạy `uv run python scripts/utilities/profile_data.py --input-dir data/raw/small` để soi tỷ lệ `NULL` và số dòng trùng lặp (`exact_dups`).
- **CHALLENGE:** Hoàn thành [exercises/phase_1/README.md](../../exercises/phase_1/README.md).
- **HINTS:** Luôn hỏi 3 câu trước khi query: *"1 dòng là gì? PK là gì? Cột nào được phép NULL?"*
- **COMMON MISTAKES:** So sánh `= NULL` thay vì `IS NULL`; đếm `COUNT(column)` thay vì `COUNT(*)` khi cột có chứa `NULL`.
- **REVIEW CRITERIA:** Giải thích chính xác grain của `usage_records` vs `network_sessions` và lý do `age_group` có thể `NULL`.
- **SENIOR INSIGHT:** Trước khi chạm vào bất kỳ framework nào, hãy đọc dữ liệu thô và viết Data Dictionary.
- **NEXT LESSON:** Lesson 02 — SQL Mastery.

---

## LESSON 02 — SQL Mastery (Basic $\rightarrow$ Window Functions $\rightarrow$ EXPLAIN ANALYZE)

- **CONCEPT:** Lọc & tổng hợp (`GROUP BY`, `HAVING`), `JOIN` & `CTE`, **Window Functions** (`ROW_NUMBER`, `RANK`, `LAG`, `LEAD`, rolling average, cohort retention), và tối ưu truy vấn (`INDEX`, `EXPLAIN ANALYZE`, Seq Scan vs Index Scan).
- **WHY IT MATTERS:** SQL là ngôn ngữ chung của mọi Data Engineer — từ PostgreSQL, DuckDB, dbt cho tới Spark SQL.
- **REAL-WORLD EXAMPLE:** Tính tốc độ tăng trưởng lưu lượng theo ngày (`LAG`), xếp hạng trạm phát sóng nghẽn nhất theo từng vùng (`DENSE_RANK() OVER (PARTITION BY region_id ...)`), hoặc tìm nguyên nhân truy vấn chậm bằng `EXPLAIN ANALYZE`.
- **ARCHITECTURE:** PostgreSQL 16 (`silver.*` & `gold.*`) + `sql/exercises/02..05*.sql`.
- **HANDS-ON:** Tự viết SQL trong các file `02_basic_sql.sql` đến `05_performance_explain_indexes.sql`.
- **CHALLENGE:** Viết Cohort Retention theo tháng đăng ký của thuê bao mà không dùng code Python.
- **HINTS:** Dùng `DATE_TRUNC('month', ...)` kết hợp `CTE` và `COUNT(DISTINCT customer_id)`.
- **COMMON MISTAKES:** Quên `PARTITION BY` trong Window Function dẫn đến tính tổng trên toàn bảng thay vì từng nhóm.
- **REVIEW CRITERIA:** Đọc hiểu được `Execution Time`, `Seq Scan` vs `Index Scan` trong `EXPLAIN ANALYZE`.
- **SENIOR INSIGHT:** Một câu SQL viết đúng với index phù hợp trên PostgreSQL thường nhanh hơn việc kéo dữ liệu ra Pandas hay khởi động Spark.
- **NEXT LESSON:** Lesson 03 — Realistic Synthetic Data Generation.

---

## LESSON 03 — Realistic Synthetic Telecom Data Generation

- **CONCEPT:** Sinh dữ liệu tổng hợp có tính quyết định (**deterministic seed**), phản ánh quan hệ nhân-quả thực tế (outage $\rightarrow$ giảm throughput $\rightarrow$ tăng khiếu nại $\rightarrow$ tăng churn) và chủ động tiêm lỗi (**defect injection**: duplicates, nulls, format drift, late-arriving data, schema evolution `v1` $\rightarrow$ `v2`).
- **WHY IT MATTERS:** Không bao giờ dùng dữ liệu khách hàng thật (PII) để học/test; nhưng dữ liệu giả ngẫu nhiên vô nghĩa sẽ không dạy bạn kỹ năng phân tích nguyên nhân gốc rễ (RCA).
- **REAL-WORLD EXAMPLE:** `src/data_generator/generator.py` mô phỏng sự cố mạng tại `REG-HCM` và lưu lượng đỉnh vào khung giờ 19h–22h.
- **ARCHITECTURE:** `config/datasets/presets.yaml` (`tiny`/`small`/`medium`/`large`) + Hardware Guardrail + `scripts/utilities/generate_data.py`.
- **HANDS-ON:** Thử chạy preset `tiny` với `--schema-version v2` và so sánh với `v1` bằng `profile_data.py`.
- **CHALLENGE:** Xem [exercises/phase_3/README.md](../../exercises/phase_3/README.md).
- **HINTS:** Kiểm tra `_manifest.json` sau khi sinh dữ liệu để đối chiếu số lượng bản ghi kỳ vọng.
- **COMMON MISTAKES:** Quên kiểm tra RAM/ổ đĩa trước khi sinh dataset `large`.
- **REVIEW CRITERIA:** Giải thích cách generator mô phỏng dữ liệu đến trễ (late-arriving data) và schema evolution `v2`.
- **SENIOR INSIGHT:** Bộ sinh dữ liệu tốt chính là "phòng thí nghiệm vật lý" để kiểm thử pipeline trước khi đưa lên production.
- **NEXT LESSON:** Lesson 04 — Production-style ELT Pipelines.

---

## LESSON 04 — Data Pipelines (Bronze $\rightarrow$ Quality Gate $\rightarrow$ Silver & Quarantine)

- **CONCEPT:** ETL vs ELT, **Idempotency** (`UPSERT`), **Watermark** (đọc tăng trưởng + lookback window cho dữ liệu đến trễ), **Quarantine** (cách ly dữ liệu lỗi thay vì nuốt lỗi hay crash toàn bộ job), **Reconciliation** (`read == loaded + quarantined + duplicates`), và Retry with Exponential Backoff.
- **WHY IT MATTERS:** Trong production, dữ liệu bẩn và job chạy lại là chuyện hằng ngày. Pipeline giỏi không che giấu lỗi — nó cô lập lỗi để xử lý và đảm bảo không bao giờ làm sai lệch tổng số liệu.
- **REAL-WORLD EXAMPLE:** Trong lần chạy mẫu `small`, `usage_records` đọc `21,052` dòng $\rightarrow$ nạp `20,372` dòng sạch vào `silver`, cách ly `283` dòng lỗi vào `silver.quarantine_records`, và loại `397` dòng trùng lặp.
- **ARCHITECTURE:** `src/ingestion/bronze_loader.py` $\rightarrow$ `src/quality/validator.py` $\rightarrow$ `src/transformations/silver_loader.py` $\rightarrow$ `src/pipelines/telecom_elt.py`.
- **HANDS-ON:** Kiểm tra bảng `ops.pipeline_runs`, `ops.pipeline_watermarks` và `silver.quarantine_records` trong PostgreSQL.
- **CHALLENGE:** Xem [exercises/phase_4/README.md](../../exercises/phase_4/README.md).
- **HINTS:** So sánh `run_mode = 'full'`, `'incremental'`, và `'backfill'`.
- **COMMON MISTAKES:** Cập nhật watermark theo `NOW()` thay vì `MAX(event_date)` của dữ liệu hợp lệ, khiến bỏ sót dữ liệu đến trễ.
- **REVIEW CRITERIA:** Chứng minh chạy lại pipeline `incremental` không tạo thêm bản ghi trùng trong `silver.*`.
- **SENIOR INSIGHT:** Không bao giờ tin một pipeline không có bảng audit (`ops.pipeline_runs`) và đối soát số lượng (reconciliation).
- **NEXT LESSON:** Lesson 05 — Local Data Infrastructure Progression.

---

## LESSON 05 — Local Data Infrastructure (V1 $\rightarrow$ V6 Trade-offs)

- **CONCEPT:** Tiến hóa hạ tầng từng bước có lý do kỹ thuật: V1 (Docker Postgres + Python) $\rightarrow$ V2 (`dbt-postgres`) $\rightarrow$ V3 (Airflow DAG) $\rightarrow$ V4 (Parquet + DuckDB / MinIO) $\rightarrow$ V5 (Spark) $\rightarrow$ V6 (Kafka).
- **WHY IT MATTERS:** Kỹ sư giỏi chọn công cụ theo **bài toán và tài nguyên thực tế** (RAM còn ~8 GB, chưa có JDK trên host), không dựng 6 container nặng cùng lúc cho tập dữ liệu vài chục MB.
- **REAL-WORLD EXAMPLE:** `dbt-postgres` và `duckdb` chạy trực tiếp trong `.venv` cực nhẹ (~mili-giây), còn MinIO/Metabase/Spark/Kafka được tách thành optional profiles trong `infra/optional-stack.compose.yml`.
- **ARCHITECTURE:** `docker-compose.yml` (core) + `infra/optional-stack.compose.yml` (optional profiles) + `dags/telecom_daily_elt_dag.py`.
- **HANDS-ON:** Đọc [ADR-002](../../docs/architecture/architecture_decisions/ADR-002-local-infra-tradeoffs.md) và thử export Parquet bằng `scripts/utilities/export_lakehouse.py`.
- **CHALLENGE:** Tính toán lượng RAM cần thiết nếu bật đồng thời Postgres + Metabase + Kafka + Spark trên máy hiện tại.
- **HINTS:** Kiểm tra `mem_limit` trong `docker-compose.yml` và `optional-stack.compose.yml`.
- **COMMON MISTAKES:** Bật tất cả container cùng lúc làm tràn RAM/ổ `C:\` của WSL2.
- **REVIEW CRITERIA:** Giải thích được khi nào dùng DuckDB + Parquet và khi nào mới cần đến MinIO/Spark/Kafka.
- **SENIOR INSIGHT:** Complexity is a liability — mỗi thành phần hạ tầng mới đều tăng chi phí vận hành và điểm lỗi tiềm ẩn.
- **NEXT LESSON:** Lesson 06 — Data Warehouse & Dimensional Modeling.
