-- Phase 2 / SQL Exercise 04: Advanced SQL (Window Functions, Running Totals, Cohorts, Retention)

-- Q1: Xếp hạng Top 3 trạm phát sóng có tốc độ trung bình (avg_throughput_mbps) CAO NHẤT
--     trong từng vùng (region_id) vào ngày gần nhất.
-- Gợi ý: DENSE_RANK() OVER (PARTITION BY region_id ORDER BY avg_throughput_mbps DESC).
-- TODO:

-- Q2: Tính doanh thu theo ngày và doanh thu lũy kế (Running Total) + trung bình trượt 7 ngày
--     (7-day Rolling Average) cho toàn mạng.
-- Gợi ý: SUM(...) OVER (ORDER BY recharge_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW).
-- TODO:

-- Q3: Dùng LAG() so sánh tổng lưu lượng data_mb mỗi ngày với ngày hôm trước và tính % tăng trưởng (DoD %).
-- TODO:

-- Q4: Viết truy vấn Cohort Analysis: nhóm khách hàng theo tháng đăng ký (signup_month) và
--     tính tỷ lệ còn hoạt động (active rate %) theo tháng sử dụng.
-- TODO:
