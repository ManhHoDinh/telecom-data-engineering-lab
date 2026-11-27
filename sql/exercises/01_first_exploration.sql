-- Phase 0 / SQL Exercise 01: First Telecom Data Exploration
-- Hướng dẫn: Tự viết câu lệnh SQL dưới mỗi TODO và chạy bằng psql trong Docker.
-- Không viết sẵn đáp án ở đây — hãy tự thử trước!

-- =====================================================================
-- Q1. Đếm số lượng khách hàng theo từng vùng (region_id) và trạng thái (status).
-- Gợi ý: Dùng GROUP BY region_id, status và COUNT(*).
-- =====================================================================
-- TODO: Viết query của bạn ở đây:


-- =====================================================================
-- Q2. Liệt kê các trạm phát sóng (cell_towers) hiện KHÔNG ở trạng thái 'ACTIVE'.
-- Gợi ý: Dùng WHERE status <> 'ACTIVE' hoặc status != 'ACTIVE'.
-- =====================================================================
-- TODO: Viết query của bạn ở đây:


-- =====================================================================
-- Q3. Tìm các gói thuê bao (subscriptions) đang còn hiệu lực
--     (expiration_date IS NULL) và nối với mobile_plans để xem tên gói cước.
-- Gợi ý: Nhớ rằng trong SQL, kiểm tra NULL phải dùng IS NULL (không dùng = NULL).
-- =====================================================================
-- TODO: Viết query của bạn ở đây:


-- =====================================================================
-- Q4. Tính tổng dung lượng data (MB) và tốc độ trung bình (avg_throughput_mbps)
--     theo từng công nghệ mạng (technology: 3G, 4G_LTE, 5G).
-- Gợi ý: JOIN telecom.usage_records với telecom.cell_towers theo tower_id.
--        Quan sát xem hàm AVG() xử lý giá trị NULL như thế nào!
-- =====================================================================
-- TODO: Viết query của bạn ở đây:


-- =====================================================================
-- Q5 (Thử thách nhỏ). Tìm những khách hàng có tổng dung lượng data sử dụng
--     vượt quá 5,000 MB trong tập dữ liệu mẫu.
-- Gợi ý: Bạn cần đi qua chuỗi quan hệ:
--        customers -> subscriptions -> usage_records, rồi dùng HAVING.
-- =====================================================================
-- TODO: Viết query của bạn ở đây:
