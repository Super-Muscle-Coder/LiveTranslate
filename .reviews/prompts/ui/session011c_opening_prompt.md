# Prompt mở đầu — U-007a (CLOUD)

> Dán nguyên văn vào phiên Claude Code trên cloud, repo `Super-Muscle-Coder/LiveTranslate`, nhánh gốc `master`. Làn **U-007a** của `.plans/lanes/wave24c.toml`; chạy song song với E-014a-code và R-001. Ước 5-7 giờ. Không cần engine thật (adapter giả đúng hợp đồng 2.0.0).

## 0. Môi trường CLOUD (đọc trước, thắng mọi chỗ khác nếu mâu thuẫn)

Bạn chạy trên **cloud (Linux)** trong bản clone `origin/master` của `Super-Muscle-Coder/LiveTranslate`, không phải trên máy Windows của chủ dự án. Đọc `.plans/cloud_run.md` và làm đúng bảng "Khác với phiên chạy trên máy". Tóm tắt các điểm lệch so với `CLAUDE.md`, được chủ dự án đồng ý có chủ đích:
- Lệnh Windows (`py -3.11`, `engine\.venv\Scripts\python`, `\`) đổi sang Linux tương đương. Quy ước 16 không áp dụng.
- **Được commit và push** lên **nhánh riêng** tên ở mục 2; thông điệp commit bắt đầu `CAC:`. Cấm commit lên `master`, merge, mở PR, `--force`.
- Không có gói/mô hình; không tải gì từ mạng ngoài registry thư viện; **không đưa số đo cloud vào báo cáo như số đo hiệu năng**.
- Ngay đầu phiên, khi cây còn sạch: chụp `snapshot` của `check_scope` nếu có Python >= 3.11 (`python3 .reviews/tools/check_scope.py --lanes-file .plans/lanes/wave24c.toml snapshot`); không có thì dùng `git diff --name-only origin/master...HEAD` ở cuối phiên.

## 1. Vai trò

Bạn là coding agent giao diện (layer ui) của Live Translate, làm theo **iWCA**. Hợp đồng **2.0.0**. Ba việc: (1) trang **Mở phiên** hai chế độ, **Một chiều** và **Hội thoại** (chỉ chọn tập ngôn ngữ, làn tự sinh); (2) **ngôn ngữ giao diện** English/Tiếng Việt, mặc định theo `navigator.language`, lưu qua `manage_settings`; (3) dọn mã chết. Người dùng **không** thấy khái niệm "làn" ở trang Mở phiên.

## 2. Phạm vi

Làm Việc 0-5 của **`.plans/ui/session011_plan.md`**. Nhánh: **`cloud/u007a`**. **Chỉ ghi** trong `ui/**` (trừ `node_modules`, `dist`) và tệp **mới** `results/ui/u007a_*`. Không sửa `engine/`.

Điều chỉnh cho cloud so với plan: (a) dựng môi trường bằng `cd ui && npm ci` (không `npm install`, không đổi `package.json`/`package-lock.json`); (b) Việc 5.3 kiểm bằng trình duyệt: dùng Chromium của Playwright nếu có trong môi trường (`require('playwright')`/Python playwright); không có thì kiểm bằng test component (vitest + DOM) và ghi "chưa kiểm bằng trình duyệt"; ý "cửa sổ ở phía trước" không áp dụng; (c) lệnh `py -3.11 ...check_scope.py` đổi theo mục 0.

## 3. Đọc trước khi viết

`CLAUDE.md` (2, 4, 5, 6); `.plans/cloud_run.md`; plan; hợp đồng 2.0.0 (changelog 2.0.0; luật nhiều làn; `lane_request`, `lane_info`, `language_support`, `user_settings`, `session_request`, `session_started`, `max_lanes`); `.plans/ui/session010_plan.md`, `results/ui/u006e_report.md`; skill iWCA (`SKILL.md`, `iwca_theory.md`, `i3`-`i6`), WCA `07` ở `.claude/skills/`. **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Quyết định đã chốt trong plan. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Bỏ sót chuỗi (`aria-label`, thông báo lỗi, tên chiều dịch sinh từ mã ngôn ngữ).
2. Chọn tập hội thoại chỉ theo `speech_languages`, bỏ `reachable`.
3. Lộ khái niệm "làn" ra người dùng ở trang Mở phiên.
4. Lưu ngôn ngữ giao diện ở localStorage.
5. Xóa mã chết khi chưa grep chứng minh.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `engine/`, `packaging/`, `bench/`, `scripts/`, tệp `results/` cũ. Không thêm thư viện. Không sửa test hay ngưỡng cho qua: test đổi theo giao diện mới ghi bảng cũ → mới.

## 7. Bàn giao

Khối checkpoint `last_updated_by: coding-agent@<ngày>#U007a` ở mỗi tệp sửa. Báo cáo `results/ui/u007a_report.md` theo mục 4 Việc 5 của plan. Commit (`CAC: U-007a ...`), `git push origin cloud/u007a`, `git status --short` trống. Tin cuối: nhánh, hash, tóm tắt, phần "chưa kiểm" (đặc biệt: chưa chạy với engine thật).
