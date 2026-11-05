# Prompt mở đầu — U-007b (CLOUD)

> Dán nguyên văn vào phiên Claude Code trên cloud, repo `Super-Muscle-Coder/LiveTranslate`, nhánh gốc `master`. Làn **U-007b** của `.plans/lanes/wave25c.toml`; chạy song song với E-014b-code và B-006. **Credits hết hạn 14:59 (GMT+7) 05/11/2026: commit và push sau MỖI Việc.**

## 0. Môi trường CLOUD (đọc trước, thắng mọi chỗ khác nếu mâu thuẫn)

Bạn chạy trên **cloud (Linux)** trong bản clone `origin/master`. Đọc `.plans/cloud_run.md`. Điểm lệch so với `CLAUDE.md`, được chủ dự án đồng ý có chủ đích:
- Lệnh Windows đổi sang Linux tương đương; `cd ui && npm ci` (không `npm install`, không đổi `package*.json`).
- **Được commit và push** lên **`cloud/u007b`** (thông điệp bắt đầu `CAC:`); nếu môi trường chỉ định nhánh `claude/...` thì push cả hai. Cấm commit lên `master`, merge, mở PR, `--force`.
- Không có engine thật, gói, mô hình; kiểm bằng engine giả `results/ui/u007b_fake_engine.mjs` (mở rộng từ `u007a_fake_engine.mjs`); không đo hiệu năng.
- Lưu ý khác biệt nền: test quét i18n phải chịu cả CRLF (`/\r?\n/`); tệp mới dùng LF.

## 1. Vai trò và phạm vi

Bạn là coding agent giao diện (iWCA) của Live Translate. Làm đúng **`.plans/ui/session012_plan.md`** (U-007b, hợp đồng 2.0.0): nút làn theo tên ngôn ngữ, Space/phím số, dòng thời gian chung theo thời điểm câu bắt đầu, `read_language`, sao chép toàn bộ, hạn dừng phiên (R1-02), nhập gói trong Cài đặt → Nâng cao, dịch en/vi các trang ẩn và thu nhỏ `HIDDEN_PAGE_FILES`. **Chỉ ghi** trong `ui/**` và `results/ui/u007b_*`.

## 2. Đọc trước

`CLAUDE.md` (2, 4, 5, 6, 9); `.plans/cloud_run.md`; plan 012; hợp đồng 2.0.0 (luật "Nhiều làn trong một phiên", `lane_*`, `display_item`, `session_notice`, `user_settings`, `POST /session/lane`); `results/ui/u007a_report.md`; `.reviews/audits/ui/audit_ui_session011c.md` và `audit_ui_session011f.md`; skill iWCA (`SKILL.md`, `i3`-`i6`) và WCA `07`.

## 3. Không hỏi; điểm dễ sai

Quyết định D1-D8 đã chốt. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan. Dễ sai: (1) sắp dòng thời gian theo thứ tự đến thay vì thời điểm bắt đầu; (2) cho chọn làn chưa ready; (3) chữ Việt/Anh nằm ngoài từ điển; (4) `localStorage`; (5) hiện chữ "làn" cho người dùng; (6) phím tắt chạy khi đang gõ vào ô nhập; (7) nới/xóa test cho qua.

## 4. Điều không làm

Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/`, tệp `results/` cũ. Không thêm thư viện.

## 5. Bàn giao

Khối checkpoint `last_updated_by: coding-agent@<ngày>#U007b` ở mỗi tệp sửa. Báo cáo `results/ui/u007b_report.md` theo plan (tiến độ từng Việc, mốc và ×3, phép cắn (a)-(k), bảng chuỗi vi/en, chưa kiểm). Tin cuối: nhánh, hash, số test, việc chưa xong nếu hết giờ.
