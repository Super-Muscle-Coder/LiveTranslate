# Audit S-018 (B0 tiếng Nga)

Ngày: 17/11/2026. Người audit: Orchestrator. Làn `wave49`. Kết luận: **Pass**.

## Đã tự kiểm
- Phạm vi: `git status` chỉ có `scripts/ru_survey/`, `results/survey/s018_*`, thư mục giấy phép mới.
- **WER FLEURS tính lại** từ `s018_asr_R*.json` (chuẩn hóa độc lập của Orchestrator: NFC, chữ thường, ё→е, bỏ dấu câu): R1 7,69, R2 8,30, R3 10,00, 300 câu mỗi mô hình — trùng báo cáo.
- **Giải mã p95** tính lại từ `decode_ms_repeats` (bỏ lần đầu): R1 2822, R2 2481, R3 429 ms — trùng. Thêm: câu ≤ 9 s (84 câu): R1 1266, R2 1127, R3 176 ms.
- RAM G7: `s018_ram.json` đỉnh 2740 MB, `torch_imported` false.

## Ghi nhận
- G2 bỏ vì chứng chỉ TLS hết hạn; agent không tắt kiểm chứng chỉ (đúng quy ước 16).
- Giấy phép tc-big, opus-mt vi-ru/ru-vi ghi theo nhãn HF; cần đọc văn bản gốc khi đóng gói (B-014).
- Số dịch chrF++ và bước dấu câu: lời khai (không tính lại).
