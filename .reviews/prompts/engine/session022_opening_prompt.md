# Prompt mở đầu — E-014b-code (CLOUD)

> Dán nguyên văn vào phiên Claude Code trên cloud, repo `Super-Muscle-Coder/LiveTranslate`, nhánh gốc `master`. Làn **E-014b** của `.plans/lanes/wave25c.toml`; chạy song song với U-007b và B-006. **Credits hết hạn 14:59 (GMT+7) 05/11/2026: commit và push sau MỖI Việc.**

## 0. Môi trường CLOUD (đọc trước, thắng mọi chỗ khác nếu mâu thuẫn)

Bạn chạy trên **cloud (Linux)** trong bản clone `origin/master`, không phải máy Windows của chủ dự án. Đọc `.plans/cloud_run.md`. Điểm lệch so với `CLAUDE.md`, được chủ dự án đồng ý có chủ đích:
- Lệnh Windows đổi sang Linux tương đương (Python 3.11, venv không có pywebview). Quy ước 16 không áp dụng.
- **Được commit và push** lên **`cloud/e014b-code`** (thông điệp bắt đầu `CAC:`); nếu môi trường chỉ định nhánh `claude/...` thì push cả hai. Cấm commit lên `master`, merge, mở PR, `--force`.
- Không có gói/mô hình; không đo hiệu năng; số đo cloud không vào báo cáo như số đo hiệu năng.
- Chạy pytest ở **tiền cảnh** (nền làm treo test SIGINT). Không dùng `pkill -f`.

## 1. Vai trò và phạm vi

Bạn là coding agent engine của Live Translate. Làm đúng **`.plans/engine/session022_plan.md`** (E-014b-code, hợp đồng 2.0.0): `GET /packs/languages`, N làn trong `translate_live`, `set_active_lane`, notice `lane_ready`/`lane_switched`, `lane_id` trên `display_item`, trường mới của `manage_settings`, gỡ cầu `allocate_segment_id`, R1-01/R1-03. Mục tiêu: 17 test hợp đồng đỏ chuyển xanh **bằng sửa mã, không sửa test**. **Chỉ ghi** trong `engine/**` và `results/engine/e014b_*`.

## 2. Đọc trước

`CLAUDE.md` (2, 4, 5, 6, 9); `.plans/cloud_run.md`; plan 022; hợp đồng 2.0.0 (luật "Nhiều làn", "Thứ tự và định danh", các điểm giao tiếp mới); `.reviews/audits/engine/audit_engine_session021c.md`; `results/engine/` báo cáo E-013/E-014a; skill WCA (`SKILL.md`, `04`, `06`, `07`) ở `.claude/skills/`.

## 3. Không hỏi; điểm dễ sai

Quyết định đã chốt trong plan. Dừng và báo **chỉ** ở mục "Dừng và báo" của plan. Dễ sai: (1) sửa test cho qua; (2) bịa trường/mã lỗi ngoài hợp đồng; (3) segment_id mỗi làn một bộ đếm (phải một bộ đếm chung, giữ ở `recognize_speech`); (4) `translate_model_lock` mặc định phải `per_model`; (5) làn tạm dừng phải xả nốt câu đang dở; (6) dừng phiên phải xả theo thứ tự rồi mới đóng.

## 4. Điều không làm

Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ bench/ packaging/ scripts/`, tệp `results/` cũ. Không thêm thư viện. Không `git add -A` ngoài phạm vi.

## 5. Bàn giao

Khối checkpoint `last_updated_by: coding-agent@<ngày>#E014b` ở mỗi tệp sửa. Báo cáo `results/engine/e014b_code_report.md` theo plan (tiến độ từng Việc, mốc đỏ → xanh, ×3, bảng phép cắn (a)-(k), chưa kiểm). Tin cuối: nhánh, hash, số test, việc chưa xong nếu hết giờ.
