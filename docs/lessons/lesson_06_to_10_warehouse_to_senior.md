# Lessons 06–10: Từ Data Warehouse đến Senior Data Engineering

---

## LESSON 06 — Data Warehouse & Dimensional Modeling (Kimball Star Schema & SCD Type 2)

- **CONCEPT:** Medallion Architecture (**Bronze / Silver / Gold**), **Star Schema** (Fact tables + Dimension tables), **Surrogate Keys** (`md5(...)`), **Grain** tường minh, và **Slowly Changing Dimension Type 2 (SCD Type 2)** qua `dbt snapshot`.
- **WHY IT MATTERS:** Bảng Silver phản ánh cấu trúc nguồn (chuẩn hóa), còn bảng Gold tổ chức theo góc nhìn phân tích kinh doanh giúp BI và SQL analyst truy vấn nhanh, ít join sai.
- **REAL-WORLD EXAMPLE:** `gold.fact_usage` nối với `dim_date`, `dim_customer`, `dim_subscription`, `dim_plan`, `dim_cell`, `dim_region`; còn `gold_snapshots.snap_customers` lưu lịch sử nếu khách hàng đổi vùng hoặc chuyển sang `CHURNED`.
- **ARCHITECTURE:** `dbt/models/staging/` (views) $\rightarrow$ `dbt/models/marts/` (`dim_*`, `fact_*`) + `dbt/snapshots/snap_customers.sql`.
- **HANDS-ON:** Chạy `uv run dbt run --project-dir dbt --profiles-dir dbt` và `uv run dbt test --project-dir dbt --profiles-dir dbt`.
- **CHALLENGE:** Thêm một cột KPI mới vào `fact_network_performance` và viết dbt test kiểm tra miền giá trị hợp lệ.
- **HINTS:** Xem `dbt/models/marts/schema.yml` và `dbt/tests/assert_non_negative_usage_and_revenue.sql`.
- **COMMON MISTAKES:** Gộp nhiều grain khác nhau vào chung 1 bảng Fact (ví dụ trộn dữ liệu ngày của trạm với dữ liệu tháng của thuê bao).
- **REVIEW CRITERIA:** Nêu rõ grain và khóa ngoại của 6 bảng Fact trong `gold`.
- **SENIOR INSIGHT:** Surrogate keys bảo vệ warehouse khỏi sự thay đổi khóa tự nhiên ở hệ thống nguồn và là nền tảng cho SCD Type 2.
- **NEXT LESSON:** Lesson 07 — Complex Business Reporting & Incident RCA.

---

## LESSON 07 — Complex Business Reporting & Diagnostic Analytics (RCA)

- **CONCEPT:** Chuyển từ **Descriptive Analytics** ("Doanh thu/Churn là bao nhiêu?") sang **Diagnostic Analytics** ("Tại sao doanh thu vùng HCM giảm và churn tăng vào tuần qua?"), kèm chuẩn hóa công thức KPI (`docs/business/metric_definitions.md`).
- **WHY IT MATTERS:** Lãnh đạo không cần 50 biểu đồ rời rạc — họ cần biết sự cố trạm phát sóng nào đang làm mất khách hàng và sụt giảm doanh thu.
- **REAL-WORLD EXAMPLE:** Trong `src/analytics/reports.py`, Report 5 tự động truy vết vùng có tổng `outage_minutes` cao nhất, đối chiếu theo ngày giữa **availability, throughput, drop rate, complaints, và revenue**.
- **ARCHITECTURE:** `gold.*` $\rightarrow$ `src/analytics/reports.py` $\rightarrow$ `dashboards/telecom_executive_dashboard.html` & `report_summary.json`.
- **HANDS-ON:** Chạy `uv run python scripts/utilities/generate_reports.py` và mở file `dashboards/telecom_executive_dashboard.html` bằng trình duyệt.
- **CHALLENGE:** Viết thêm một query đối chiếu **Pre-Incident vs During-Incident vs Post-Incident** cho vùng sự cố.
- **HINTS:** Xem logic CTE trong `incident_rca` ở `src/analytics/reports.py`.
- **COMMON MISTAKES:** Dùng định nghĩa ARPU hoặc Churn Rate không nhất quán giữa các báo cáo (mẫu số là Active Subscribers vs Total Customers).
- **REVIEW CRITERIA:** Trình bày được chuỗi nhân quả từ sự cố kỹ thuật (Outage/Congestion) $\rightarrow$ trải nghiệm khách hàng $\rightarrow$ tác động tài chính.
- **SENIOR INSIGHT:** Mọi KPI đều phải có tài liệu định nghĩa tử số/mẫu số rõ ràng trước khi vẽ dashboard.
- **NEXT LESSON:** Lesson 08 — Apache Spark & Big Data Reality Check.

---

## LESSON 08 — Apache Spark & Controlled Engine Benchmarks

- **CONCEPT:** Kiến trúc phân tán (Driver, Executors, Partitions, Shuffle, Broadcast Join, Lazy Evaluation) và **đo kiểm thực tế** (PostgreSQL vs DuckDB vs Pandas vs Spark).
- **WHY IT MATTERS:** Spark không tự động nhanh hơn! Với dữ liệu < 10–50 GB nằm gọn trên 1 máy, chi phí khởi tạo JVM, serialization và shuffle khiến Spark chậm hơn DuckDB/PostgreSQL rất nhiều.
- **REAL-WORLD EXAMPLE:** Kết quả benchmark thực tế trên máy bạn (`51,655` sessions): **DuckDB `30.56 ms`** vs **PostgreSQL `36.61 ms`** vs **Pandas `537.90 ms`**. File `spark/jobs/aggregate_network_kpis.py` dùng `F.broadcast(cells)` để tối ưu khi chạy trên cụm phân tán dữ liệu hàng trăm triệu dòng.
- **ARCHITECTURE:** `src/analytics/engine_benchmark.py` + `spark/jobs/aggregate_network_kpis.py`.
- **HANDS-ON:** Chạy `uv run python scripts/utilities/run_benchmark.py` và đọc code PySpark broadcast join.
- **CHALLENGE:** Sinh preset `medium` (`3,000` khách hàng, 60 ngày) và chạy lại benchmark để quan sát đường cong tốc độ giữa PostgreSQL, DuckDB và Pandas.
- **HINTS:** Luôn kiểm tra dung lượng đĩa trống trước khi chạy `medium`.
- **COMMON MISTAKES:** Cài Spark cho bài toán chỉ có vài chục nghìn dòng hoặc quên `broadcast()` khi join bảng Fact lớn với Dimension nhỏ.
- **REVIEW CRITERIA:** Giải thích được *Shuffle* là gì và tại sao `DuckDB` trên Parquet lại nhanh ở các truy vấn cột (columnar aggregation).
- **SENIOR INSIGHT:** Chọn công nghệ đơn giản nhất đáp ứng được SLA về thời gian và tăng trưởng 10x.
- **NEXT LESSON:** Lesson 09 — Reproducible ML & Predictive Analytics.

---

## LESSON 09 — Advanced Analytics & Reproducible ML Pipelines

- **CONCEPT:** Feature Engineering trực tiếp từ Data Warehouse, chống **Data Leakage**, Clustering (K-Means, Hierarchical, DBSCAN, PCA), Random Forest (Churn & Congestion), và Time-Series Forecasting (luôn so với Baseline!).
- **WHY IT MATTERS:** Notebook rời rạc không chạy lại được trên dữ liệu mới là vô dụng trong production. Mọi mô hình cần đọc từ Warehouse, đánh giá trên tập tách biệt (stratified/temporal split), và ghi kết quả ngược lại DB (`ml.*`).
- **REAL-WORLD EXAMPLE:** Trong `ml/forecasting/traffic_and_revenue_forecast.py`, Baseline 7-day Moving Average đạt MAE `31.50 GB` tốt hơn Random Forest (`36.52 GB`) trên chuỗi ngắn 45 ngày — minh chứng thực tế không phải lúc nào mô hình phức tạp cũng thắng baseline!
- **ARCHITECTURE:** `ml/features/` $\rightarrow$ `ml/clustering/`, `ml/classification/`, `ml/forecasting/` $\rightarrow$ PostgreSQL `ml.*` + `ml/evaluation/ml_metrics_report.json`.
- **HANDS-ON:** Chạy `uv run python scripts/utilities/run_ml_pipeline.py` và kiểm tra bảng `ml.churn_predictions` trong PostgreSQL.
- **CHALLENGE:** Kiểm tra Feature Importance của mô hình Churn RF và giải thích vì sao `active_days` hoặc `drop_session_rate` có thể gây/không gây data leakage tùy thời điểm cắt dữ liệu (cutoff date).
- **HINTS:** Xem `ml/features/build_features.py` phần `build_cell_congestion_features` dùng `.shift(1)` để chống leakage theo thời gian.
- **COMMON MISTAKES:** Dùng `train_test_split` ngẫu nhiên cho dữ liệu chuỗi thời gian (làm lộ tương lai vào tập train).
- **REVIEW CRITERIA:** Đọc hiểu Silhouette Score, Precision/Recall/F1, ROC-AUC, MAE/MAPE và thiết kế được temporal split.
- **SENIOR INSIGHT:** Baseline đơn giản là người bạn tốt nhất để phát hiện bug hoặc overfitting của mô hình ML.
- **NEXT LESSON:** Lesson 10 — Senior Data Engineering Judgment.

---

## LESSON 10 — Senior Data Engineering (Reliability, Governance, Runbooks & Trade-offs)

- **CONCEPT:** System Design, SLA/SLO, Data Contracts, Schema Evolution, Observability, Incident Runbooks, Disaster Recovery, CI/CD, và tư duy đánh đổi chi phí — độ phức tạp — khả năng mở rộng 10x.
- **WHY IT MATTERS:** Senior Engineer không được đánh giá bằng số công cụ biết bấm nút, mà bằng khả năng giữ cho dữ liệu **đúng, đúng hạn, phục hồi được khi sập, và dễ bảo trì cho cả team**.
- **REAL-WORLD EXAMPLE:** Khi phát hiện `localhost` trên Windows gây trễ 130 giây do IPv6 `::1` timeout, ta đo đạc, tìm nguyên nhân gốc rễ, sửa cấu hình về `127.0.0.1` và ghi vào tài liệu troubleshooting.
- **ARCHITECTURE:** `docs/architecture/architecture_decisions/`, `docs/runbooks/`, `.github/workflows/ci.yml`, `tests/`.
- **HANDS-ON:** Đọc các file trong `docs/runbooks/` và `docs/architecture/architecture_decisions/`.
- **CHALLENGE:** Thiết kế phương án xử lý nếu dữ liệu `network_sessions` tăng gấp **100x** (từ 50k lên 5 triệu dòng/ngày): tầng nào sẽ nghẽn trước và bạn nâng cấp theo thứ tự nào?
- **HINTS:** Xem lại chuỗi: Bronze JSONB Postgres $\rightarrow$ Partitioned Parquet + DuckDB $\rightarrow$ Spark + Object Storage (MinIO/S3).
- **COMMON MISTAKES:** "Over-engineering" từ ngày đầu hoặc bỏ qua runbook khôi phục khi backfill dữ liệu lỗi.
- **REVIEW CRITERIA:** Trả lời được 10 câu hỏi kiến trúc của Phase 10 cho toàn bộ nền tảng Telecom Lab này.
