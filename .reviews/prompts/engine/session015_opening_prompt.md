# Prompt mở đầu — phiên 015, engine (E-009f: SentencePiece nạp bằng bytes)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 13, ba làn song song** (`.plans\lanes\wave13.toml`): E-009f ∥ S-005 ∥ S-006. Phiên này là làn **E-009f**. Dự kiến 2-3 giờ.
> - Trước khi dán: `git status --short` trống, và đã chụp snapshot **một lần** cho cả đợt (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent layer **engine** của Live Translate (WCA; hợp đồng **1.2.0**, không đổi).

Trên Windows, `sentencepiece 0.2.2` không mở được đường dẫn có dấu, nên khi thư mục dữ liệu nằm dưới đường dẫn có dấu (ví dụ tài khoản Windows tên có dấu) mọi phiên dịch hỏng. Phiên này cho bộ dịch nạp mô hình SentencePiece bằng bytes đọc từ Python, rồi chứng minh cả chuỗi (VAD, nhận dạng, dịch) chạy được dưới đường dẫn có dấu.

## 2. Mục tiêu và phạm vi ghi

Làm mọi Việc của `.plans/engine/session015_plan.md`.

**Chỉ ghi** trong `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và tệp **mới** `results/engine/e009f_*`.

**Phối hợp CPU:** chạy e2e mô hình thật sớm; xong thì in một dòng `E-009f: E2E XONG` để chủ dự án cho S-006 chạy bước nặng.

Snapshot chụp một lần cho cả đợt, trước khi mở phiên đầu tiên. Nếu chưa chụp (và **chưa** có phiên nào của đợt 13 đã bắt đầu ghi):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave13.toml snapshot
```

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan 015 (toàn bộ).
2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2l.
3. Skill WCA: `SKILL.md`, `04`, `06`, `07`.
4. `engine/workflows/translate_text/`, `engine/workflows/recognize_speech/adapters.py`, `results/packaging/p001a_report.md` mục "Phát hiện".

**Không đọc** `.reviews/audits/`, `ui/`, `bench/`, `scripts/`.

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
