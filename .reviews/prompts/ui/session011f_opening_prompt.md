# Prompt mở đầu — U-007a-fix (CLOUD)

> Dán nguyên văn vào phiên Claude Code trên cloud, repo `Super-Muscle-Coder/LiveTranslate`, nhánh gốc `master`. **Điều kiện mở:** chủ dự án đã push `master` có trang Chẩn đoán trong git (`ui/src/screens/pages/diagnostics/`) và đã gộp `cloud/u007a`. Ước 1-2 giờ. Một phiên, không chạy song song.

## 0. Môi trường CLOUD (đọc trước, thắng mọi chỗ khác nếu mâu thuẫn)

Bạn chạy trên **cloud (Linux)** trong bản clone `origin/master` của `Super-Muscle-Coder/LiveTranslate`, không phải máy Windows của chủ dự án. Đọc `.plans/cloud_run.md`. Các điểm lệch so với `CLAUDE.md`, được chủ dự án đồng ý có chủ đích:
- Lệnh Windows đổi sang Linux tương đương; `cd ui && npm ci` (không `npm install`, không đổi `package*.json`).
- **Được commit và push** lên nhánh **`cloud/u007a-fix`** (thông điệp bắt đầu `CAC:`); nếu môi trường chỉ định nhánh `claude/...` thì push cả hai. Cấm commit lên `master`, merge, mở PR, `--force`. Push lỗi tạm thì thử lại.
- Không có engine, gói, mô hình; không đo hiệu năng.
- Làn **U-007a** (`ui/**`, `results/ui/u007a_*`) của `.plans/lanes/wave24c.toml`; tệp mới của phiên này đặt tên `results/ui/u007a_fix_*`.

## 1. Vai trò và phạm vi

Bạn là coding agent giao diện (iWCA) của Live Translate. Phiên **vá nhỏ**: đưa 4 test đỏ về xanh sau khi trang Chẩn đoán thật nằm trong git. Làm đúng **`.plans/ui/session011f_plan.md`**. **Chỉ ghi** trong `ui/**` và `results/ui/u007a_fix_*`.

## 2. Đọc trước

`CLAUDE.md` (2, 4, 5, 6); `.plans/cloud_run.md`; plan 011f; mục §2 và §4 của `.reviews/audits/ui/audit_ui_session011c.md` (ngoại lệ có chủ đích); `ui/src/screens/i18n.tsx`; `ui/src/tests/i18n_source_scan.test.ts`; skill iWCA (`i5`, `i6`) và WCA `07` ở `.claude/skills/`.

## 3. Không hỏi; điểm dễ sai

Quyết định đã chốt trong plan. Dừng và báo **chỉ** ở mục "Dừng và báo khi". Dễ sai: (1) nới test quét ra ngoài trang Chẩn đoán; (2) sửa mã sản phẩm của trang để test qua; (3) đổi khẳng định hành vi của test; (4) tạo cơ chế bọc i18n mới thay vì tái dùng cái có sẵn.

## 4. Điều không làm

Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/`, tệp `results/` cũ. Không thêm thư viện. Không sửa test ngoài bốn test nêu trong plan và danh sách trang ẩn.

## 5. Bàn giao

Khối checkpoint `last_updated_by: coding-agent@<ngày>#U007af` ở mỗi tệp sửa. Báo cáo `results/ui/u007a_fix_report.md` theo mục "Giao" của plan. Commit (`CAC: U-007a-fix ...`), push, `git status --short` trống. Tin cuối: nhánh, hash, mốc 4 đỏ → ×3 xanh, bảng phép cắn, "chưa kiểm".
