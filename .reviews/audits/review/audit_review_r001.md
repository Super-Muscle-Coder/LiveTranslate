# Audit R-001 (rà soát độc lập bản 1.0.0, cloud) — kết luận: **Đạt**

Orchestrator · 05/11/2026 · Nhánh `cloud/r001` @ `4f543dd`; chỉ một tệp `results/review/r001_report.md`, đúng `allow`; không sửa mã sản phẩm.

## 1. Kiểm

- Phạm vi ghi: sạch.
- **R1-01** (Trung, luồng thu micro chết im lặng): Orchestrator đọc `capture_audio/services.py:272-282` — ngoại lệ ngoài `_mic_loop` đi vào `except`, phát `mic_lost` mức cảnh báo rồi `_cleanup()`; không có đường mở lại và `translate_live` không coi `internal_error` là lỗi kết thúc phiên. **Xác nhận.**
- **R1-03** (`end()` nhận dạng trả về khi luồng còn sống): mã mới của E-014a giữ nguyên hành vi (xem audit E-014a, C4). **Xác nhận.**
- Định dạng phát hiện đúng yêu cầu (tệp:dòng, trích mã, kịch bản, nhãn); phần "không tìm thấy gì" nêu cách đã tìm; độ phủ ghi rõ cả phần chưa đọc (`manage_settings`, `assess_machine`, `recognize_speech/adapters`…). Không có số đo cloud.
- Chưa tái chạy phụ lục A (zip độc hại, tệp tĩnh, Host/Origin): nhận như lời khai về "không tìm thấy lỗi"; trọng số thấp hơn các phát hiện đã đối chiếu.

## 2. Đưa vào backlog

| Mã | Mức | Xử lý |
|---|---|---|
| R1-01 | Trung | E-014b: `internal_error` của luồng thu micro → thử mở lại như mất thiết bị, hoặc kết thúc phiên `ended_reason=error` (cần sửa hợp đồng nhẹ nếu thêm nhãn; ưu tiên không đổi hợp đồng: dùng đường `recognition_failed` sẵn có) |
| R1-02 | Thấp-Trung | U-007b: hạn chờ dừng phiên của giao diện ≥ hạn xả của engine (60 s) hoặc đánh dấu "đang dừng" khi hết hạn |
| R1-03 | Thấp | E-014b (cùng C4 của audit E-014a) |
| R1-04…R1-08 | Thấp | Ghi nhận; không làm ở v2 trừ khi gặp ở soak. R1-04 và R1-05 (tải gói 2,0×) là đánh đổi đã biết |
