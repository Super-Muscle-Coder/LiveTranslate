# Prompt mở đầu — E-014a-code (CLOUD)

> Dán nguyên văn vào phiên Claude Code trên cloud, repo `Super-Muscle-Coder/LiveTranslate`, nhánh gốc `master`. Làn **E-014a** của `.plans/lanes/wave24c.toml`; chạy song song với U-007a và R-001. Ước 5-7 giờ.

## 0. Môi trường CLOUD (đọc trước, thắng mọi chỗ khác nếu mâu thuẫn)

Bạn chạy trên **cloud (Linux)** trong bản clone `origin/master` của `Super-Muscle-Coder/LiveTranslate`, không phải trên máy Windows của chủ dự án. Đọc `.plans/cloud_run.md` và làm đúng bảng "Khác với phiên chạy trên máy". Tóm tắt các điểm lệch so với `CLAUDE.md`, được chủ dự án đồng ý có chủ đích:
- Lệnh Windows (`py -3.11`, `engine\.venv\Scripts\python`, `\`) đổi sang Linux tương đương. Quy ước 16 không áp dụng.
- **Được commit và push** lên **nhánh riêng** tên ở mục 2; thông điệp commit bắt đầu `CAC:`. Cấm commit lên `master`, merge, mở PR, `--force`.
- Không có gói/mô hình; không tải gì từ mạng ngoài registry thư viện; **không đưa số đo cloud vào báo cáo như số đo hiệu năng**.
- Ngay đầu phiên, khi cây còn sạch: chụp `snapshot` của `check_scope` nếu có Python >= 3.11 (`python3 .reviews/tools/check_scope.py --lanes-file .plans/lanes/wave24c.toml snapshot`); không có thì dùng `git diff --name-only origin/master...HEAD` ở cuối phiên.

## 1. Vai trò

Bạn là coding agent engine của Live Translate, làm theo **WCA**. Hợp đồng **2.0.0** (phá vỡ so với 1.3.0): một phiên có N làn; làn tạm dừng chốt nốt câu dở; mô hình dùng chung; phương án **P2** đã đo ở E-013. Phiên này làm **nền** ở `recognize_speech` và `translate_text`, sửa lỗi đệm số 0 của `stream_ms`, và chỉ chỉnh `translate_live` vừa đủ chạy một làn. **Cổng G0 và mọi phép đo KHÔNG nằm trong phiên này** (chạy sau, trên máy, plan 021g).

## 2. Phạm vi

Làm theo **`.plans/engine/session021c_plan.md`** (bản cắt; đọc cùng `.plans/engine/session021_plan.md` cho Việc 2-6). Nhánh: **`cloud/e014a-code`**. **Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`; **không sửa** `engine/tests/spikes/**`) và tệp **mới** `results/engine/e014a_*`. Không sửa `ui/`.

## 3. Đọc trước khi viết

`CLAUDE.md` (2, 4, 5, 6); `.plans/cloud_run.md`; hai plan trên; hợp đồng 2.0.0 (changelog 2.0.0; luật "Nhiều làn trong một phiên" và "Thứ tự và định danh"; kiểu `lane_*`, `translation_target`; `recognize_speech.set_lane_gate`; `translate_text.translate_sentence`); `results/engine/e013_report.md`; skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`) ở `.claude/skills/`. **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Quyết định đã chốt trong plan. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của hai plan.

## 5. Điểm dễ sai

1. Gốc `stream_ms` theo từng lần chạy, nhưng đầu ra vẫn là vị trí trong dòng của phiên.
2. Làn tạm dừng phải **chốt nốt câu dở**, không rơi chunk, không `audio_dropped`.
3. Không nạp bản sao thừa mô hình; không còn khóa toàn dịch vụ; `translate_model_lock` mặc định `"per_model"`.
4. Trung gian tiếng Anh dùng chung giữa các đích; `segment_id` toàn phiên do translate_live cấp.
5. Test mới phải chạy được cả Windows lẫn Linux; **không sửa test cũ** cho qua trên Linux.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không thêm thư viện. Không sửa test hay nới ngưỡng. Không tải mô hình.

## 7. Bàn giao

Khối checkpoint `last_updated_by: coding-agent@<ngày>#E014a` ở mỗi tệp sửa. Báo cáo `results/engine/e014a_code_report.md` theo mục "Giao" của plan 021c. Commit (`CAC: E-014a-code ...`), `git push origin cloud/e014a-code`, `git status --short` trống. Tin cuối: tên nhánh, hash, tóm tắt báo cáo, danh sách tệp đã đổi, phần "chưa kiểm".
