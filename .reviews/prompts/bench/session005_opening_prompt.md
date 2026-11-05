# Prompt mở đầu — B-006 (CLOUD)

> Dán nguyên văn vào phiên Claude Code trên cloud, repo `Super-Muscle-Coder/LiveTranslate`, nhánh gốc `master`. Làn **B-006** của `.plans/lanes/wave25c.toml`; chạy song song với E-014b-code và U-007b. Phiên nhỏ (~1-2 giờ). **Credits hết hạn 14:59 (GMT+7) 05/11/2026: commit và push sau mỗi bước.**

## 0. Môi trường CLOUD (đọc trước, thắng mọi chỗ khác nếu mâu thuẫn)

Bạn chạy trên **cloud (Linux)** trong bản clone `origin/master`. Đọc `.plans/cloud_run.md`. Điểm lệch so với `CLAUDE.md`, được chủ dự án đồng ý có chủ đích:
- Lệnh Windows đổi sang Linux tương đương (Python 3.11, venv riêng của bench nếu cần; không PyTorch).
- **Được commit và push** lên **`cloud/b006`** (thông điệp bắt đầu `CAC:`); nếu môi trường chỉ định nhánh `claude/...` thì push cả hai. Cấm commit lên `master`, merge, mở PR, `--force`.
- Không có gói/mô hình; không đo hiệu năng.

## 1. Vai trò và phạm vi

Bạn là coding agent bench. Làm đúng **`.plans/bench/session005_plan.md`** (B-006): `decode_ms_pattern` chấp nhận `decode_ms=<x.y>;lane=<n>` (hợp đồng 2.0.0) ở `bench/workflows/score_run/configs.toml`, `scripts/log_tools/configs.toml` và `latency_from_log.py`; thêm test và phép cắn (a)-(c). **Chỉ ghi** trong `bench/**`, `scripts/log_tools/**`, `results/bench/b006_*`.

## 2. Đọc trước

`CLAUDE.md` (2, 4, 5, 6); `.plans/cloud_run.md`; plan B-006; điều `final_emitted.detail` trong hợp đồng 2.0.0; skill WCA (`04`, `06`, `07`).

## 3. Không hỏi; điểm dễ sai

Mẫu cũ (`decode_ms=<x.y>` không có `;lane=`) phải còn hợp lệ. Dễ sai: (1) nới mẫu thành khớp bừa; (2) sửa test cho qua; (3) quên bản sao ở `scripts/log_tools`.

## 4. Điều không làm

Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ ui/ packaging/`, các thư mục `scripts/` khác, tệp `results/` cũ. Không thêm thư viện.

## 5. Bàn giao

Khối checkpoint `last_updated_by: coding-agent@<ngày>#B006` ở mỗi tệp sửa. Báo cáo `results/bench/b006_report.md` theo plan. Tin cuối: nhánh, hash, số test, bảng phép cắn, "chưa kiểm".
