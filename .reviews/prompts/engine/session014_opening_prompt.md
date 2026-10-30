# Prompt mở đầu — phiên 014, engine (E-009e: `process_qos`)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 11, một làn**: `.plans\lanes\wave11.toml`. Dự kiến 2-4 giờ. Không cần máy yên.
> - Trước khi dán: `git status --short` trống, và đã chụp snapshot (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (WCA; hợp đồng **1.2.0**, không đổi trong phiên).

Windows hạ tốc độ tiến trình engine khi cửa sổ cmd chạy nó bị cửa sổ khác che: nhận dạng tiếng Anh chậm 4-6 lần, phép đo máy ra `below_minimum` dù máy rất mạnh, và phụ đề sẽ trễ 3-4 giây lúc dùng thật. Chủ dự án đã tái hiện bằng tay và chứng minh biện pháp: tắt điều tiết thực thi của tiến trình (`ProcessPowerThrottling`, `EXECUTION_SPEED`, `StateMask = 0`) khiến cmd bị che mà vẫn đo nhanh (3/3), trong khi trước đó bị che là chậm (6/7). Công cụ thí nghiệm của agent không tái hiện được lỗi (không ai thao tác máy trong lúc đo), nên bằng chứng nằm ở nhật ký của chủ dự án; mọi điều cần đã chép vào plan.

Phiên này **biến biện pháp thành mã sản phẩm**: `process_qos`, kèm test và phép cắn. Phần xác nhận trên máy thật do chủ dự án làm sau (Việc 3 của plan).

## 2. Mục tiêu và phạm vi ghi

Làm Việc 0-2 của `.plans/engine/session014_plan.md`.

**Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e009e_*`. Không thêm thư viện.

Snapshot chụp một lần trước khi mở phiên này. Nếu chưa chụp:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave11.toml snapshot
```

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và plan 014 (toàn bộ).
2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2j.
3. Skill WCA: `SKILL.md`, `04`, `06`, `07`.
4. `engine/main.py` (checkpoint, ráp nối), `engine/configs/engine.toml`, `engine/README_dev.md` mục "Máy và hiệu chuẩn".
5. `engine/tests/assess_machine/occlusion_launcher.py`, `calibration_experiment.py` (chỉ để chép mã `ctypes` đặt `ProcessPowerThrottling`; không import `tests/` vào mã sản phẩm).

**Không đọc** `.reviews/audits/`, `ui/`, `bench/`, `scripts/`.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. **Bộ chuyển tiếp của venv:** `python.exe` trong `.venv\Scripts` là tiến trình cha chạy thông dịch viên thật làm tiến trình con. Mã engine chạy ở tiến trình **con**. `process_qos` áp lên chính tiến trình hiện tại; áp lên cha chỉ khi `apply_to_parent = true` **và** cha cùng ảnh `sys.executable`. Không bao giờ áp lên tiến trình cha khác (như `cmd.exe`, `wt.exe`).
2. **`StateMask = 0` là tắt điều tiết**, không phải bật. Phép cắn (3) khóa điều này.
3. **Gọi đúng một lần**, ở mọi chế độ, **trước** khi dựng Router. Không gọi trong workflow (Main không chứa logic nghiệp vụ, nhưng việc gọi một hạ tầng cắt ngang là việc của Main).
4. Lỗi API không được làm sập engine; chỉ một dòng stderr (tên API, mã lỗi).
5. Không đổi `calibration_passes`, ngưỡng, hợp đồng. Không sửa `ui/`.
6. Không viết test "tự khớp": mỗi test khóa một ý trong bảng của plan.

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `bench/`, `scripts/`, tệp `results/` cũ.
- Không `pip install`. Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây.
- Không giết tiến trình theo mẫu tên. Không sửa test hay ngưỡng cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint các tệp đã sửa, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#014`; README theo S5, S6.

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave11.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
