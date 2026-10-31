# Prompt mở đầu — phiên 008, scripts (S-005: độ trễ từ nhật ký engine)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 13, ba làn song song** (`.plans\lanes\wave13.toml`): E-009f ∥ S-005 ∥ S-006. Phiên này là làn **S-005**. Dự kiến 3-4 giờ.
> - Trước khi dán: `git status --short` trống, và đã chụp snapshot **một lần** cho cả đợt (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent **scripts** của Live Translate (hợp đồng **1.2.0**, chỉ đọc).

Máy thử là máy công ty, không cài được Python, nên `bench run-ui` không chạy ở đó. Phiên này viết một công cụ dòng lệnh **chỉ thư viện chuẩn** đọc nhật ký engine mang về và in ba đại lượng độ trễ tới lúc giao diện vẽ theo **đúng định nghĩa của bench**, rồi chứng minh số khớp bench trên dữ liệu B-004 có sẵn.

## 2. Mục tiêu và phạm vi ghi

Làm mọi Việc của `.plans/scripts/session008_plan.md`.

**Chỉ ghi** trong `scripts/log_tools/**` (thư mục mới) và tệp **mới** `results/log_tools/s005_*`. `bench/` và `E:\LiveTranslateData\b004_functional\` **chỉ đọc**.

Không `pip`, không venv: chạy và test bằng `py -3.11`.

Snapshot chụp một lần cho cả đợt, trước khi mở phiên đầu tiên. Nếu chưa chụp (và **chưa** có phiên nào của đợt 13 đã bắt đầu ghi):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave13.toml snapshot
```

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan 008 (toàn bộ).
2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2l.
3. `.contracts/data_schema.yaml`: `log_event_names` và chú thích ngay trên nó.
4. `bench/workflows/score_run/` (`services.py`, `entities.py`, `configs.toml`): thuật toán tham chiếu.
5. `.plans/owner/gate2_checklist.md`.

**Không đọc** `.reviews/audits/`, `engine/` (ngoài nhật ký), `ui/`.

## 4. Không hỏi

Mọi thứ đã chốt trong plan. Gặp chuyện plan chưa nêu: chọn phương án an toàn nhất, ghi lý do, làm tiếp. Dừng và báo **chỉ** ở mục "Dừng và báo khi".

## 5. Điều kiện chặn (chủ dự án yêu cầu 31/10)

**Không** sửa, tối ưu hay kết luận về bộ nhớ của engine. Chủ dự án sẽ đo bộ nhớ thật chiều 31/10; số đo đó mở một phiên riêng (E-009g). Thấy gì về bộ nhớ thì chỉ ghi vào báo cáo. Không làm việc ngoài plan, kể cả việc "tiện tay".

## 6. Điều không làm

- Không sửa: `.contracts/`, `.docs/`, `.plans/`, `.reviews/`, `.claude/`, `CLAUDE.md`, và mọi đường dẫn ngoài vùng được ghi của làn mình (kể cả vùng của hai làn song song).
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây. Không giết tiến trình theo tên. Không sửa test hay ngưỡng cho qua.

## 7. Báo cáo cuối phiên

Theo mục "Báo cáo" của plan. Trước khi báo cáo, chạy và dán kết quả thật:

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave13.toml check
```

Phần chưa kiểm ghi "chưa kiểm" kèm lý do.
