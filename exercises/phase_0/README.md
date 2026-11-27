# Phase 0 Hands-On Exercises — Environment & First Telecom Inspection

Mục tiêu của bài thực hành này là giúp bạn **tự tay vận hành**, **quan sát**, và **hiểu bản chất** hạ tầng cục bộ trước khi sang Phase 1 (Pure Data Fundamentals).

## Task 1 — Kiểm tra tiến trình, cổng mạng và Docker

1. Mở terminal tại `D:\Data\telecom-data-engineering-lab`.
2. Kiểm tra container PostgreSQL đang chạy bằng `docker compose ps`.
3. Kiểm tra cổng `5432` trên Windows đang được process nào lắng nghe:
   ```powershell
   Get-NetTCPConnection -LocalPort 5432 -State Listen
   ```
4. **Câu hỏi tự trả lời:**
   - Tại sao trong `docker-compose.yml` ta map `"127.0.0.1:5432:5432"` thay vì `"5432:5432"`?
   - Nếu xóa container bằng `docker compose down` rồi bật lại `docker compose up -d`, dữ liệu trong bảng có mất không? Tại sao?

## Task 2 — Kiểm tra tính Idempotent của Loader

1. Chạy script nạp dữ liệu lần 1:
   ```powershell
   uv run python scripts/setup/load_sample_data.py
   ```
2. Chạy lại script đó thêm 1 lần nữa.
3. Mở `scripts/setup/load_sample_data.py` và giải thích vì sao số dòng trong PostgreSQL không bị nhân đôi.

## Task 3 — Kết nối PostgreSQL và thực hành SQL đầu tiên

1. Mở `psql` bên trong container:
   ```powershell
   docker compose exec postgres psql -U telecom_de -d telecom_lab
   ```
2. Gõ `\dt telecom.*` để liệt kê các bảng.
3. Mở file `sql/exercises/01_first_exploration.sql` và tự viết query cho từng câu hỏi trong file đó (chưa xem gợi ý nếu chưa thử!).

## Task 4 — Data Detective (Chuẩn bị cho Phase 1)

Quan sát dữ liệu trong `data/sample/customers.csv`, `data/sample/subscriptions.csv`, và `data/sample/usage_records.csv`, rồi trả lời:
1. Một dòng (grain) trong `subscriptions` đại diện cho cái gì? Tại sao `CUST-0003` có tới 2 dòng trong `subscriptions`?
2. Tại sao một số dòng trong `subscriptions` có `expiration_date` bị trống (`NULL`)? Điều đó có hợp lệ không?
3. Có bản ghi `usage_records` nào bị thiếu (`NULL`) cột `avg_throughput_mbps` không? Nhìn vào `cell_towers.csv`, bạn đoán chuyện gì đã xảy ra với trạm phát sóng đó?
