-- Phase 2 / SQL Exercise 03: Intermediate SQL (Aggregations, JOINs, UNION, Subqueries, CTEs)

-- Q1: Tính tổng doanh thu (SUM(amount_vnd)) và số giao dịch theo từng vùng (region_name)
--     và hình thức thanh toán (billing_type: PREPAID/POSTPAID).
-- Gợi ý: JOIN recharge_transactions -> subscriptions -> mobile_plans và customers -> regions.
-- TODO:

-- Q2: Tìm các trạm phát sóng (cell_towers) có tổng thời lượng outage > 180 phút
--     bằng GROUP BY + HAVING.
-- TODO:

-- Q3: Dùng CTE tìm danh sách các khách hàng từng khiếu nại (complaints) NHƯNG chưa từng churn
--     (không có trong churn_events), kèm số lần khiếu nại.
-- TODO:

-- Q4: Dùng UNION ALL gộp 2 sự kiện vòng đời trạm: 'OUTAGE' (từ network_outages) và
--     'MAINTENANCE' (từ network_maintenance) theo cùng cấu trúc cột (tower_id, event_date, event_kind, duration_minutes).
-- TODO:
