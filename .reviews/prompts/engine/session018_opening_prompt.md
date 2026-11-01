# Prompt mở đầu — E-011 (cảnh báo "micro im lặng" tự gỡ khi tiếng trở lại)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (máy cục bộ).
> - **Đợt 17, một làn E-011**: `.plans\lanes\wave17.toml`. Dự kiến 1-2 giờ. Không cần máy yên, không cần micro.
> - Trước khi dán: `git status --short` trống và đã chụp snapshot đợt 17.

## 1. Vai trò

Bạn là coding agent engine của Live Translate (WCA; hợp đồng **1.2.0**, không đổi). Phiên vá một lỗi nhỏ đã xác minh nguyên nhân: sau khi máy ngủ rồi thức, engine phát `mic_silent` (đúng lúc đó) nhưng khi tiếng trở lại thì không báo gì, nên giao diện giữ cảnh báo quyền micro sai mãi. Sửa: phát `mic_recovered` (mã đã có) khi tiếng trở lại sau `mic_silent`.

## 2. Phạm vi

Làm Việc 0-2 của `.plans/engine/session018_plan.md` (đọc toàn bộ trước). **Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e011_*`. Thực tế chỉ cần `engine/workflows/capture_audio/services.py` và test.

## 3. Đọc trước khi viết

`CLAUDE.md` (mục 2, 4, 5, 6); plan; `.plans/lanes.md` mục 2; skill WCA `SKILL.md`, `04`, `06`, `07`; toàn bộ `engine/workflows/capture_audio/` và test của nó. **Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Dừng và báo **chỉ** ở mục "Dừng và báo khi" của plan.

## 5. Điểm dễ sai

1. `mic_recovered` phát **đúng một lần** mỗi đợt im lặng, và chỉ khi trước đó đã có `mic_silent`.
2. Mất thiết bị giữa đợt im lặng: đường mở lại đã phát `mic_recovered`; không phát lần thứ hai (đặt lại trạng thái ở `_on_device_lost`).
3. Không đổi ngưỡng 2000 ms, không thêm mã notice hay tên sự kiện nhật ký (đều là hợp đồng).
4. Không sửa ui: giao diện đã tự thay cảnh báo khi có notice mới.

## 6. Điều không làm

Không sửa `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `ui/`, `bench/`, `scripts/`, `packaging/`, tệp `results/` cũ. Không `pip`. Không `git add/commit/push/stash/checkout/reset/clean`. Không sửa test cũ hay ngưỡng cho qua.

## 7. Bàn giao

Cập nhật khối checkpoint đầu `services.py`, `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#E011`.

## 8. Báo cáo cuối phiên

Theo mục "Kiểm và báo cáo" của plan, dán kết quả thật (test ×3, bảng phép cắn) và:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave17.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
