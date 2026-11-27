# Phase 3 Exercises — Synthetic Telecom Data Generation

1. Sinh một tập `tiny` mới với seed khác và schema evolution `v2`:
   ```powershell
   uv run python scripts/utilities/generate_data.py --preset tiny --seed 99 --schema-version v2 --output-dir data/raw/tiny_v2
   ```
2. Kiểm tra file `data/raw/tiny_v2/network_events.jsonl` để thấy 2 trường mới của `v2` (`firmware_version`, `signal_rsrp_dbm`).
3. Thử gọi preset `large` mà KHÔNG có `--force`: quan sát cách **Hardware Guardrail** kiểm tra dung lượng đĩa trước khi cho phép sinh hàng triệu dòng.
4. Viết thêm 1 rule trong đầu hoặc thử sửa `presets.yaml` để kiểm tra xem khi tăng `outage_probability` lên `0.10`, tỷ lệ `complaints` và `churn_events` thay đổi thế nào.
