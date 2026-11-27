# Phase 1 Exercises — Pure Data Fundamentals

1. Chạy profiler trên dữ liệu thô:
   ```powershell
   uv run python scripts/utilities/profile_data.py --input-dir data/raw/small
   ```
2. Trả lời vào ghi chú cá nhân:
   - So sánh *grain* giữa `usage_records.csv` và `network_sessions.jsonl`.
   - Trong `customers.csv`, có bao nhiêu dòng trùng lặp (`exact_dups`) và bao nhiêu % `age_group` bị `NULL`?
   - Trong `usage_records.csv`, tìm 1 giá trị bất hợp lệ bằng cách đối chiếu giữa `data/raw/small/usage_records.csv` và bảng `silver.quarantine_records` trong PostgreSQL.
3. Giải thích điều gì xảy ra nếu bạn `JOIN` trực tiếp `customers` với `usage_records` rồi tính `SUM(monthly_fee_vnd)` từ `mobile_plans` (lỗi *fan-out / double counting*).
