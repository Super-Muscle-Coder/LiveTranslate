# Prompt mở đầu — phiên 010, scripts (S-007: công cụ cho B-005, chạy liên tục 3 giờ)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 14, một làn** (`.plans\lanes\wave14.toml`). Dự kiến 2-3 giờ, gồm một lượt chạy thử ngắn.
> - Trước khi dán: `git status --short` trống, và đã chụp snapshot (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent **scripts/soak** của Live Translate.

Phép kiểm số 11 (tài liệu 03 Bảng 6.1) đòi phát bản ghi 3 giờ liên tục: không lỗi dừng, độ trễ cuối không tăng quá 20% so với đầu, bộ nhớ không tăng quá 10%, không mất âm thanh. `bench run` không lặp được đoạn trong một phiên, và bench không so đầu với cuối phiên. Chủ dự án đã chọn: **không đổi hợp đồng**; dựng bộ dữ liệu dài bằng cách chép lặp các đoạn `selection` tiếng Việt, chạy một lần `bench run` (giới hạn 4 nhân), rồi phân tích bằng công cụ ở `scripts/`. Bạn viết hai công cụ và chạy thử ngắn. Lượt 3 giờ do chủ dự án chạy sau phiên.

## 2. Mục tiêu và phạm vi ghi

Làm mọi Việc của `.plans/scripts/session010_plan.md`.

**Chỉ ghi** `scripts/soak/**` và tệp **mới** `results/soak/s007_*`. Dữ liệu dựng ra và kết quả chạy đặt ngoài kho ở `E:\LiveTranslateData\soak\` và `E:\LiveTranslateData\soak_dry\`. Được **gọi** `bench validate` và `bench run` (không sửa bench).

Nếu chưa chụp snapshot:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave14.toml snapshot
```

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan 010 (toàn bộ, nhất là "Quy tắc chốt trước").
2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2m.
3. `.contracts/data_schema.yaml` (các kiểu plan nêu); `bench/workflows/run_replay/`, `bench/workflows/validate_dataset/`; `engine/workflows/assess_machine/configs.toml`; `scripts/log_tools/latency_from_log.py`; `E:\LiveTranslateData\b004_functional\order_engine.json`.

**Không đọc** `.reviews/audits/`.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi". **Quy tắc chốt trước không được đổi** sau khi thấy số của lượt chạy thử.

## 5. Điều không làm

- Không dùng phần `test` hay `ds-calibration`. Không sinh hay sửa âm thanh: chỉ chép nguyên tệp.
- Không chạy lượt 3 giờ trong phiên.
- Không sửa: `bench/`, `engine/`, `ui/`, `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, `scripts/` ngoài `scripts/soak/`.
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không giết tiến trình theo tên. Không sửa test hay ngưỡng cho qua.

## 6. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave14.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
