# Prompt mở đầu — P-001a (đóng gói bản chạy thử `.exe`, chế độ web)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 12, một làn**: `.plans\lanes\wave12.toml`. Dự kiến 3-5 giờ. Không cần máy yên.
> - Trước khi dán: `git status --short` trống, và đã chụp snapshot (mục 2). Máy cần có `py -3.11`, `git`, `node`/`npm` (đã dùng cho `ui/`) và mạng cho `pip` (một lần, vào venv dựng).

## 1. Vai trò và bối cảnh

Bạn là coding agent của Live Translate (WCA; hợp đồng **1.2.0**, không đổi trong phiên), phiên này làm **đóng gói**: biến spike P-000 thành script dựng lặp lại được và một **bản chạy di động** (giải nén là chạy, xóa thư mục là sạch máy, không cài đặt) để chủ dự án mang sang máy công ty đo mức máy tối thiểu thật.

Đây là **bản chạy thử**, chưa phải bản phát hành: không bộ cài, không chế độ `desktop`, không ký số.

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-6 của `.plans/packaging/p001a_plan.md`.

**Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`), `packaging/**` (thư mục mới) và tệp **mới** `results/packaging/p001a_*`. Mọi đầu ra dựng nằm ngoài kho tại `E:\LiveTranslate_build\p001a\`. **Không sửa mã nguồn `ui/`**; chỉ chạy `npm run build`.

Snapshot chụp một lần trước khi mở phiên này. Nếu chưa chụp:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave12.toml snapshot
```

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan P-001a (toàn bộ).
2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2k.
3. `results/packaging/p000_report.md` và `p000_facts.json`.
4. Skill WCA: `SKILL.md`, `04`, `06`, `07`.
5. `engine/main.py`, `engine/configs/engine.toml`, `engine/README_dev.md` mục "Cho P-001 / E-010".

**Không đọc** `.reviews/audits/`, `bench/`, `scripts/`.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Nhánh frozen của Main dùng `sys._MEIPASS` và `sys.executable`, **không** dùng `__file__`.
2. `ui/dist` cạnh `engine.exe` (không trong `_internal`); kiểm `GET /` **không** token → `index.html` giao diện.
3. Cấm `--onefile`, UPX; bản dựng không chứa PyTorch, gói mô hình, dữ liệu thử, nhật ký.
4. Dựng từ `git ls-files`: cảnh báo khi có tệp chưa theo dõi trong `engine/`; không tự `git add`.
5. Không chạy `POST /machine/assess` (nặng; chủ dự án đo trên máy thử). Không giết tiến trình theo tên (có thể có engine của chủ dự án đang chạy): chỉ kết thúc tiến trình do chính script mở.
6. stderr của engine từ `.exe` không được có dòng `process_qos:`; nếu có, chép nguyên vào báo cáo.

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `bench/`, `scripts/`, tệp `results/` cũ.
- `pip install` **chỉ** vào venv dựng `E:\LiveTranslate_build\p001a\venv` bằng pip của Python hệ thống (quy ước 16). Không vào `engine\.venv`, không vào Python toàn cục.
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không sửa test hay ngưỡng cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint ở mọi tệp mã (kể cả tệp mới), `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#P001a`; `engine/README_dev.md` theo plan.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave12.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
