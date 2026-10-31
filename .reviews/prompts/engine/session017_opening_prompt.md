# Prompt mở đầu — E-009g (vá nhỏ cầu nối + bộ nhớ giữ chỗ của engine)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 16, làn E-009g** chạy song song với U-005 (ui) và P-002 (packaging): `.plans\lanes\wave16.toml`. Dự kiến 3-5 giờ. Không cần máy yên (số đo bộ nhớ ít nhạy tải nền hơn số đo thời gian), nhưng hạn chế mở ứng dụng nặng.
> - Trước khi dán: `git status --short` trống và đã chụp snapshot (mục 2). Cần gói mô hình thật ở `data_root` mặc định (chỉ đọc).

## 1. Vai trò và bối cảnh

Bạn là coding agent của Live Translate (WCA; hợp đồng **1.2.0**, không đổi). Phiên này trước hết vá nhỏ cầu nối `native_dialogs` (Việc A: kiểm nguồn cửa sổ trước khi mở hộp thoại), sau đó **đo và giải thích** vì sao engine có private/commit ~3,5-4 GB trong khi working set đỉnh ~1,9 GB, rồi giảm nếu có cách an toàn. Kết luận "giải thích, không đổi" là kết quả hợp lệ.

## 2. Mục tiêu và phạm vi ghi

Làm **Việc A** rồi Việc 0-3 của `.plans/engine/session017_plan.md`. **Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e009g_*`.

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave16.toml snapshot
```
(chỉ chạy nếu chưa chụp cho đợt 15.)

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan (toàn bộ). 2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2o. 3. Skill WCA: `SKILL.md`, `04`, `06`, `07`. 4. Các mục ở Việc 0 của plan.

**Không đọc** `.reviews/audits/`, `bench/`, `scripts/`, `packaging/` (làn khác).

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điểm dễ sai

1. Đỉnh working set là đỉnh cả đời tiến trình; so các mốc bằng giá trị tức thời.
2. Chỉ kết thúc tiến trình do bộ đo mở; **không** giết theo tên (chủ dự án có thể có engine đang chạy).
3. Không dùng công cụ ngoài (VMMap...); tự duyệt vùng nhớ bằng `ctypes`.
4. Số đo trên máy 32 GB: ghi bộ nhớ trống lúc đo; dự đoán cho máy 8 GB ghi là dự đoán.
5. Giảm bộ nhớ không được làm xấu độ trễ chốt hay thời gian đổi chiều; nếu xấu thì dừng và báo số.
6. Không ghi âm thanh/chữ ra đĩa; dữ liệu phát lại là âm thanh thử **có sẵn**, không tạo giả.

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `bench/`, `scripts/`, `packaging/`, tệp `results/` cũ.
- Không `pip`, không thêm thư viện. Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không sửa test hay ngưỡng cho qua.

## 7. Ghi chú bàn giao

Khối checkpoint ở mọi tệp mã mới, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#E009g`; `engine/README_dev.md` thêm mục "Bộ nhớ".

## 8. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave16.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
