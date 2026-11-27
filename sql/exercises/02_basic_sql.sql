-- Phase 2 / SQL Exercise 02: Basic SQL on Silver Telecom Tables
-- Chạy thử bằng:
--   Get-Content sql/exercises/02_basic_sql.sql | docker compose exec -T postgres psql -U telecom_de -d telecom_lab

-- Q1: Liệt kê 10 khách hàng thuộc phân khúc 'HIGH_VALUE' ở vùng 'REG-HCM'.
-- TODO:

-- Q2: Tìm tất cả giao dịch nạp tiền (silver.recharge_transactions) có amount_vnd >= 200000
--     và được thực hiện qua kênh 'E_WALLET' hoặc 'MOBILE_APP', sắp xếp giảm dần theo ngày.
-- TODO:

-- Q3: Đếm số khách hàng có age_group IS NULL và phân loại khách hàng theo tenure_group
--     bằng CASE WHEN ('NEW' nếu signup_date >= '2026-01-01', ngược lại 'ESTABLISHED').
-- TODO:

-- Q4: Liệt kê các danh sách (DISTINCT) loại sự cố gốc (root_cause) trong silver.network_outages.
-- TODO:
