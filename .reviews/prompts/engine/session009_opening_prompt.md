# Prompt mở đầu — phiên 009, engine (E-008: `inspect_hardware`, `assess_machine`, `translate_live.run_calibration`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**). Chạy **song song** với U-001 (layer ui) theo `.plans\lanes\wave5.toml`, sau khi E-007b đã commit. Dự kiến 6-8 giờ. Phần đo thật cần máy yên (hiệu chuẩn theo thời gian thực): đừng chạy việc nặng khác khi đo.

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (WCA; hợp đồng 1.1.0 đã duyệt). Engine `web` đã phục vụ HTTP và WebSocket phụ đề (E-007a/b), nhưng `POST /session/start` vẫn trả `503 ERR_NOT_READY` vì chưa có hồ sơ máy. Phiên **E-008** làm hai workflow mới `inspect_hardware`, `assess_machine` và phương thức `run_calibration` của `translate_live`, để lần đầu một phiên dịch thật chạy được qua HTTP/WebSocket.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-6 của `.plans/engine/session009_plan.md`. **Chỉ ghi** trong `allow` của làn E-008 (plan, mục "Làn và phạm vi ghi"). Mọi nơi khác chỉ đọc. Trước khi bắt đầu (một lần, **chung cho cả hai làn — chỉ làm nếu người vận hành chưa chụp**):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave5.toml snapshot
```

Bạn là chủ `engine\requirements*.txt`, `engine\main.py`, `engine\configs\engine.toml`, `engine\README_dev.md`. Không dự kiến thêm thư viện.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4b, 5, 6) → plan 009 (toàn bộ) → `.plans/lanes.md` mục 2 → skill WCA (`SKILL.md`, `04`, `05`, `06`, `07`) → hợp đồng 1.1.0 (các mục Việc 0) → `translate_live/services.py` (khối checkpoint), `main.py`, `web_server/app.py`. **Không đọc** `.reviews/audits/`.

## 4. Không hỏi — mọi thứ đã chốt trong plan

Bảng quyết định H1-H3, A1-A8, C1-C3, M1-M2 là chốt. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, nhất quán hợp đồng, ghi lý do vào NOTES, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Không fabricate số đo hay âm thanh (cấm 4): thiếu `engine/calibration/cal_*.wav` thì trả `404 ERR_PACK_MISSING`, **không** tự tạo tệp.
2. `rtf_*_max` là giá trị của Orchestrator (1.0), có tên trong Configs; không đổi ngưỡng Bảng 7.2 (cấm 11).
3. `assess` lúc khởi động (fingerprint khớp) **không** hiệu chuẩn lại nhưng **vẫn** áp dụng hồ sơ.
4. Hiệu chuẩn và phiên dịch loại trừ nhau; hai `assess` đồng thời → một cái `409`.
5. Không rò dữ liệu định danh vào `hardware_report`; không ghi chữ nhận dạng/dịch ra đĩa/nhật ký.
6. Ghi hồ sơ nguyên tử; hồ sơ hỏng = chưa có.
7. Workflow gọi nhau qua Router do Main trao; không import nội bộ.
8. Hết hạn PowerShell/WMI không treo và không ném lỗi.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `bench/`, `scripts/`, `results/`, `ui/`, workflow khác ngoài `translate_live` (chỉ `run_calibration`/loại trừ). Không `pip install` ngoài `engine\.venv`. Không `git add/commit/push/stash/checkout/reset/clean`; không giết tiến trình theo mẫu tên (L10). Chỉ chạy pytest trên thư mục test của làn. Không sửa test hay ngưỡng cũ cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint theo Việc 6; `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#009`.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave5.toml check
```

Dán kết quả thật; phần chưa kiểm ghi "chưa kiểm" kèm lý do.
