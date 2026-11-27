# Lesson 00 — Environment & Engineering Foundations

**LESSON:** Local Data Engineering Environment, Isolation, and First Relational Load
**CONCEPT:** Reproducible environments (`venv`/`uv` + Docker + `.env`) and idempotent database loading.
**WHY IT MATTERS:** Trong dự án thực tế, lỗi phổ biến nhất của người mới là "chạy trên máy em bình thường" — cài lẫn thư viện vào global Python, hardcode password trong code, hoặc chạy lại script load dữ liệu gây nhân đôi (duplicate) bản ghi.
**REAL-WORLD EXAMPLE:** Một operator viễn thông có môi trường Dev/Staging/Prod. Nếu script nạp dữ liệu cước (usage) chạy lại lần 2 khi job bị retry mà không có cơ chế idempotent (`UPSERT`), doanh thu hoặc lưu lượng data của khách hàng sẽ bị tính gấp đôi.

**ARCHITECTURE:**
- Docker chạy PostgreSQL 16.6 cô lập trên port `5432` với named volume `pg_data` (không làm rác Windows host).
- Python `uv` quản lý virtual environment `.venv` riêng cho project.
- `.env` giữ thông số kết nối (không commit lên Git), `.env.example` làm mẫu chia sẻ cho team.

**HANDS-ON:** Xem `exercises/phase_0/README.md` và `sql/exercises/01_first_exploration.sql`.
**CHALLENGE:** Chạy được pipeline nạp mẫu, kiểm tra tính idempotent (chạy lại 2 lần nhưng tổng số dòng không đổi), và tự trả lời câu hỏi về *grain* và *NULL* của từng bảng.
**HINTS:** Kiểm tra khóa chính (`PRIMARY KEY`) và câu lệnh `ON CONFLICT (...) DO UPDATE` trong `scripts/setup/load_sample_data.py`.
**COMMON MISTAKES:**
1. Quên bật Docker Desktop trước khi chạy script.
2. Commit file `.env` lên Git.
3. Nhầm lẫn giữa `docker compose down` (giữ dữ liệu) và `docker compose down -v` (xóa sạch volume dữ liệu).
**REVIEW CRITERIA:**
- Giải thích được vai trò của từng file cấu hình (`.env`, `docker-compose.yml`, `init.sql`).
- Chứng minh được `validate_env.py` và `pytest` pass.
- Tự kết nối PostgreSQL qua `docker compose exec` và viết được query trả lời bài tập đầu tiên.
**SENIOR INSIGHT:** Một Senior Data Engineer luôn đo tài nguyên máy trước khi dựng hạ tầng và luôn thiết kế thao tác nạp dữ liệu có thể chạy lại an toàn (idempotent) ngay từ ngày đầu tiên.
**NEXT LESSON:** Phase 1 — Pure Data Fundamentals (Grain, Keys, Constraints, NULL semantics, Data Quality).
