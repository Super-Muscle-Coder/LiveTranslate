# Prompt mở đầu — phiên 009, scripts (S-006: WER tiếng Anh trên LibriSpeech, chẩn đoán)

> Dán nguyên văn vào đầu phiên Claude Code mở trong `E:\LiveTranslate` (Windows Terminal, **máy cục bộ**).
> - **Đợt 13, ba làn song song** (`.plans\lanes\wave13.toml`): E-009f ∥ S-005 ∥ S-006. Phiên này là làn **S-006**. Dự kiến 2-4 giờ (bước nặng ~30-60 phút CPU).
> - Trước khi dán: `git status --short` trống, và đã chụp snapshot **một lần** cho cả đợt (mục 2).

## 1. Vai trò và bối cảnh

Bạn là coding agent **scripts/survey** của Live Translate.

Trên dữ liệu D-1a (một người Việt đọc tiếng Anh), Parakeet có WER 14,2%, vượt ngưỡng 12%. Chủ dự án giữ ngưỡng và cần một phép **chẩn đoán**: chạy Parakeet đúng cách của S-002 trên LibriSpeech test-clean (giọng bản ngữ) để tách lỗi do cách giải mã/chuẩn hóa với lỗi do giọng; và đo phần lỗi do dạng rút gọn trên chính D-1a. Phiên này không chọn mô hình, không đổi ngưỡng, không đổi cách chấm.

## 2. Mục tiêu và phạm vi ghi

Làm mọi Việc của `.plans/scripts/session009_plan.md`.

**Chỉ ghi** `scripts/survey/s006_*.py`, `scripts/survey/tests/test_s006_*.py`, `scripts/survey/README_s006.md` và tệp **mới** `results/survey/s006_*`. Dữ liệu tải về đặt ngoài kho tại `E:\LiveTranslateData\public\librispeech\`. Nguồn duy nhất: OpenSLR SLR12.

**Bước nặng (Việc 3):** trước khi giải mã đầy đủ, in đúng một dòng `S-006: SẴN SÀNG CHẠY NẶNG` rồi chờ chủ dự án gõ `chạy` (E-009f có thể đang chạy e2e mô hình thật cùng lúc).

Snapshot chụp một lần cho cả đợt, trước khi mở phiên đầu tiên. Nếu chưa chụp (và **chưa** có phiên nào của đợt 13 đã bắt đầu ghi):

```
py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave13.toml snapshot
```

## 3. Đọc trước khi viết

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan 009 (toàn bộ).
2. `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2l.
3. `.plans/o3/decision.md`; `results/survey/s002_report.md`; `scripts/survey/README_s002.md`.
4. `scripts/survey/s002_common.py`, `s002_asr.py`, `s002_check_norm.py`.

**Không đọc** `.reviews/audits/`, `engine/`, `ui/`, `bench/`.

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
