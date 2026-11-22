# Audit E-027 (ghép câu theo nghĩa trong recognize_speech), 22/11/2026

**Kết luận: PASS.** Còn chờ chủ dự án chạy toàn bộ bộ test engine. Hợp đồng không đổi trong phiên.

**Đã làm:**
- Hai điểm còn treo từ E-026:
  - tách `requirements-nodeps.txt`, venv sạch;
  - detail của `pack_load_failed` đúng định dạng, sửa ở cả `translate_text` và `recognize_speech`.
- Sổ từ và quy tắc ghép câu đúng như S-024b: K = 2, θ = 0,7, `Y_max` = 3000 ms, N = 60, W = 64, tất cả để trong `configs.toml`. Mỗi câu giữ một `segment_id`.

**Kiểm chứng:**
- **Cờ tắt chạy y như 4.0.x:** golden sinh từ commit trước khi sửa, 5 kịch bản; so từng khung và từng sự kiện, trùng khớp.
- **13 phép cắn** (plan yêu cầu 4), tất cả đều bị test bắt.
- **Đối chiếu với mô phỏng S-024b:** vi-dev-001 khớp 14/14 ranh giới, clip en đầu khớp 9/9, độ lệch 0. Đây là kiểm logic của quy tắc, chưa kiểm đường thời gian thật trong `_Run`.
- **`engine replay` thật** (vi→en, clip 88 s):
  - cờ tắt: 24 đoạn chốt;
  - cờ bật: 14 câu (chốt nhờ lặng 10, nhờ mô hình 4);
  - `punct_applied` p95 = 47 ms.
- Test 6 thư mục ×3: 1236 passed, 8 skipped, 0 failed.

**Ghi chú:**
1. Test e2e mới đọc một clip dev nằm ngoài kho (`E:\LiveTranslateData`). Không có clip thì test tự bỏ qua. Chấp nhận, giống các e2e khác.
2. **Chưa chứng minh:** đo cổng A2, chạy nhiều làn, và en/ru/en-l2vi trên engine thật. Mấy việc này thuộc phiên đo A2.
3. Agent không báo tiến độ mỗi 30 phút như chủ dự án dặn, vì plan ghi "không hẹn giờ". Plan và lời dặn mâu thuẫn nhau; lỗi ở phía Orchestrator.

**Hợp đồng 2.7.0** (`ui_theme`) áp vào `.contracts/` **sau** khi chủ dự án chạy xong toàn bộ test engine cho E-027 và commit, vì các test ghim phiên bản hợp đồng (engine, bench, ui) sẽ đỏ ngay khi số phiên bản đổi. Phiên E-028 cập nhật các ghim của engine.
