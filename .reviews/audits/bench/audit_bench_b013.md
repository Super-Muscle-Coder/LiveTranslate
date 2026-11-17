# Audit B-013 — đo cuối S5-A trên t7

Ngày: 17/11/2026. Người audit: Orchestrator. Làn `wave48`. Kết luận: **Pass** (số đo đúng; kết luận A ở `.plans/v4/s5a_results.md`).

## Đã tự kiểm
- Phạm vi: `git status` chỉ có `results/bench/b013_*`.
- 16 thư mục lần chạy trong `out_b013` đủ theo plan (T-read 2+2, T-suit 2+2, D-vi 4+4).
- **Tính lại từ `log_events.jsonl`** (gán câu chốt vào đoạn theo `clip_offsets` + 1000 ms như `score_run`; chuẩn hóa và đếm lỗi của S-002, đã chứng minh trùng bench): WER T-read v3 22,53 / v4 23,38; T-suit 17,91 / 19,56; WER theo người nói trùng báo cáo; r0 và r1 cho cùng lỗi từng đoạn ở cả 4 cấu hình T. Chốt câu gộp mẫu T-read p95 1453 ms ở cả hai cấu hình.
- A1 bootstrap theo câu, 2000 vòng, hạt `20261116` (hạt khóa): Δ = +0,86 điểm, KTC [−0,16; +1,88].
- Không lộ chữ: báo cáo và progress log không có chữ tham chiếu hay chữ nhận dạng (kiểm bằng mắt phần báo cáo; Orchestrator tính toán không in chữ).

## Ghi nhận
- CPU nền trước T-read v3 ≈ 23 % (`noisy_baseline`); AVG vẫn chạy nền dù chủ dự án đã tắt. Chỉ ảnh hưởng độ trễ; WER xác định.
- Lần khởi chạy đầu lỗi nhãn chữ hoa (lỗi đơn của agent, không ghi dữ liệu); đã ghi rõ.
- Chưa tự kiểm `check_scope ... check` (chủ dự án chạy trên Windows); D-vi 126/126 là lời khai (khớp CER/WER bằng nhau ở hai cấu hình).
