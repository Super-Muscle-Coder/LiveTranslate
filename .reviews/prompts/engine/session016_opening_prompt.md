# Prompt mở đầu — E-010 (chế độ `desktop`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 15, làn E-010** chạy song song với P-001b: `.plans\lanes\wave15.toml`. Dự kiến 4-6 giờ. Không cần máy yên. Cần mạng cho `pip` (một lần, vào `engine\.venv`) và **WebView2 Runtime** trên máy (Windows 11 có sẵn; Windows 10 thì kiểm `msedgewebview2.exe`).
> - Trước khi dán: `git status --short` trống và đã chụp snapshot (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent của Live Translate (WCA; hợp đồng **1.2.0**, không đổi). Phiên này thêm chế độ **`desktop`** cho Main: một cửa sổ ứng dụng (pywebview/WebView2) chứa giao diện hiện có; đóng cửa sổ là engine tắt êm và thoát; không cmd. Workflow không đổi. Đây là bước chặn của bộ cài (người dùng lạ không dùng được cửa sổ cmd đen).

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-8 của `.plans/engine/session016_plan.md`. **Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e010_*`. `pip` **chỉ** vào `engine\.venv` bằng pip của Python hệ thống (quy ước 16): `py -3.11 -m pip --python engine\.venv\Scripts\python.exe install ...`.

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave15.toml snapshot
```
(chỉ chạy nếu chưa chụp cho đợt 15.)

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan (toàn bộ). 2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2n. 3. Skill WCA: `SKILL.md`, `04`, `06`, `07`. 4. Các mục ở Việc 0 của plan (hợp đồng chỉ đọc).

**Không đọc** `.reviews/audits/`, `bench/`, `scripts/`, `packaging/`, mã nguồn `ui/`.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Vòng lặp GUI ở luồng chính; uvicorn ở luồng nền, không cài trình xử lý tín hiệu ở luồng phụ.
2. `js_api` chỉ ba phương thức công khai đúng tên hợp đồng; hàm phụ gạch dưới đầu.
3. Dữ liệu WebView2 (`storage_path`) trong `<data_root>`; sau chạy thật, không có gì mới ở `%LOCALAPPDATA%` hay cạnh `.exe`.
4. `sys.stdout`/`sys.stderr` có thể là `None` khi đóng băng không cmd: không `print` trần.
5. Không giết tiến trình theo tên (có thể có engine của chủ dự án đang chạy): chỉ tiến trình do test mở.
6. Không đổi `web`; không thêm điểm giao tiếp, mã lỗi hay trường; không bịa gì ngoài hợp đồng.

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `bench/`, `scripts/`, `packaging/`, tệp `results/` cũ.
- Không `pip` ngoài `engine\.venv`. Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không sửa test hay ngưỡng cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint ở mọi tệp mã mới, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#E010`; `engine/README_dev.md` theo plan.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave15.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
