# Audit wave 66 (E-024 ‖ S-023), 21/11/2026

## S-023: PASS
- Quét VAD ngoại tuyến 12 cấu hình trên 4 bộ dev. Sửa `max_speech` cho khớp engine (30 s).
- Kết luận dữ liệu:
  - ngưỡng VAD gần như không có tác dụng;
  - `min_silence` 800 ms giảm khoảng 60 % số chỗ cắt giữa câu, nhưng recall và F1 tiếng Việt cũng giảm;
  - không cấu hình nào làm F1 tiếng Việt tốt hơn mức hiện tại (0,245, tốt nhất 0,247).
- **Quyết định:** giữ VAD 0,50/450 cho mọi ngôn ngữ, không thêm ngưỡng riêng theo ngôn ngữ. A2 phải gánh phần sửa.
- Test 6 passed ×3, có phép cắn. Tải nền 48,7 % lúc bắt đầu: không ảnh hưởng vì phép đo ngoại tuyến không tính thời gian.

## E-024: dừng đúng luật; Orchestrator đã quyết
- 5 kiểu tải × 20 lượt, cả 5 đều 0/20, không tái hiện được.
- Từ mã thì chắc chắn: `_load_model` (`translate_text/services.py`) bọc **mọi** ngoại lệ khi nạp mô hình thành `PackInvalid`, nên trả về 422 "gói hỏng".
- **Phát hiện thêm của Orchestrator:** `routers.begin_translation` đã có nhánh `except Exception` trả 500 qua `_internal`, nhưng hợp đồng 2.4.0 không khai 500 cho điểm giao tiếp này. Mã đang có sẵn một đường trả kết quả không có trong hợp đồng.
- **Quyết định:** hợp đồng **2.5.0** thêm `500 ERR_INTERNAL` cho `begin_translation`. Đây là mở rộng: mã `ERR_INTERNAL` đã tồn tại. Hệ quả: 3 test bench ghim phiên bản → mở làn B-017 rất nhỏ để đổi ghim.
- E-024 làm tiếp với 3 việc:
  - chỉ lỗi gói thật mới thành `PackInvalid`;
  - ngoại lệ lạ thì thử lại có giới hạn rồi trả 500;
  - ghi **nguyên văn ngoại lệ** vào nhật ký, để lần sau gặp lại thì biết là lỗi gì.
