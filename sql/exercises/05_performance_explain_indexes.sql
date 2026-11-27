-- Phase 2 / SQL Exercise 05: PostgreSQL Performance & Query Plans
-- Mục tiêu: Đọc hiểu EXPLAIN ANALYZE, Seq Scan vs Index Scan, Hash Join vs Nested Loop.

-- Q1: Chạy EXPLAIN ANALYZE cho truy vấn lọc usage_records theo một khoảng ngày cụ thể
--     và quan sát PostgreSQL dùng Index Scan hay Seq Scan.
EXPLAIN ANALYZE
SELECT tower_id, COUNT(*), SUM(data_mb)
FROM silver.usage_records
WHERE usage_date BETWEEN DATE '2026-11-01' AND DATE '2026-11-07'
GROUP BY tower_id;

-- Q2: Tạo một composite index thử nghiệm hoặc dùng EXPLAIN ANALYZE trên bảng silver.network_sessions
--     khi lọc theo tower_id và session_timestamp. Quan sát chi phí (cost) trước và sau khi có index!
-- TODO:
