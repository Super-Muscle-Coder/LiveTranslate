# Prompt mở đầu — E-014c (CLOUD, vá sau audit 25c)

> Dán nguyên văn vào phiên Claude Code trên cloud, repo `Super-Muscle-Coder/LiveTranslate`, nhánh gốc `master` (sau khi chủ dự án push `master` có plan này). Làn **E-014c** của `.plans/lanes/wave26c.toml`. Phiên nhỏ. **Credits hết hạn 14:59 (GMT+7) 05/11/2026: commit và push ngay khi xong từng bước.**

## 0. Môi trường CLOUD (đọc trước, thắng mọi chỗ khác nếu mâu thuẫn)
Bạn chạy trên cloud (Linux) trong bản clone `origin/master`. Đọc `.plans/cloud_run.md`. Được commit và push lên **`cloud/e014c`** (thông điệp bắt đầu `CAC:`); nếu môi trường chỉ định nhánh `claude/...` thì push cả hai. Cấm commit lên `master`, merge, mở PR, `--force`. Chạy pytest ở tiền cảnh; không dùng `pkill -f`. Không đo hiệu năng.

## 1. Vai trò và phạm vi
Bạn là coding agent engine. Làm đúng **`.plans/engine/session023_plan.md`**. Chỉ ghi trong phạm vi làn ở `wave26c.toml`.

## 2. Đọc trước
`CLAUDE.md` (2, 4, 5, 6); `.plans/cloud_run.md`; plan; phần liên quan của hợp đồng 2.0.0; skill WCA `07`.

## 3. Không hỏi; điểm dễ sai
Quyết định đã chốt trong plan. Dừng và báo chỉ khi plan nói. Dễ sai: sửa/nới test cho qua; sửa hợp đồng; ghi ngoài làn.

## 4. Bàn giao
Khối checkpoint `last_updated_by: coding-agent@<ngày>#E014c` ở mỗi tệp sửa. Báo cáo theo plan. Tin cuối: nhánh, hash, kết quả trước/sau, bảng phép cắn, "chưa kiểm".
