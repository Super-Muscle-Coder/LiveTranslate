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

## B-017: PASS (21/11)
- Đổi đúng 3 chỗ ghim phiên bản hợp đồng, 2.4.0 → 2.5.0.
- Trước khi đổi, test contract có 3 test hỏng, đúng 3 test ghim phiên bản.
- Sau khi đổi: contract + build_pack 235 ×3; toàn bộ bench 894 + 11 skipped ×3.
- Docstring và tên hàm test vẫn ghi 2.4.0, vì plan chỉ giao đổi phần ghim. Để nguyên, không ảnh hưởng.
- Agent thấy `.plans` và prompt bị xóa trong `git diff`: đó là việc Orchestrator đổi tên prompt B-017 thành `session018_opening_prompt.md`, không phải việc của agent.

## E-024: PASS (chờ chủ dự án chạy toàn bộ test engine)

**Sửa gì:** `_load_model` giờ chỉ biến `PackInvalid` thành 422. Mọi lỗi khác được thử lại tối đa `model_load_retries` (mặc định 1, đặt trong `configs.toml`), hết lượt vẫn lỗi thì trả 500 `ERR_INTERNAL`. Mỗi lần lỗi, nhật ký ghi sự kiện `pack_rejected` với detail `load_failed;attempt=N/M;<loại>: <thông điệp>`, cắt ở 200 ký tự. Lần lỗi thật tiếp theo sẽ cho biết nguyên nhân.

**Test:**
- 5 test mới, thêm một ca 500 vào test hợp đồng.
- Phép cắn: khôi phục khối catch-all cũ thì 4 test đỏ.
- Test cũ chuyển từ kỳ vọng 422 sang 500, đã được duyệt (hành vi thay đổi theo hợp đồng 2.5.0).
- `translate_text` + `contract` chạy 3 lượt với gói thật: mỗi lượt 335 passed, 0 failed.
- Log 3 lượt chạy cũ giữ nguyên; log 3 lượt sau khi sửa ghi ra tệp mới.

**Ghi chú:**
1. Nguyên văn `RuntimeError` ngày 20/11 vẫn chưa biết. Từ nay lỗi được ghi đủ vào nhật ký.
2. **Đánh đổi được chấp nhận:** tệp `model.bin` hỏng thật giờ trả 500 thay vì 422, vì CTranslate2 ném cùng loại `RuntimeError` cho lỗi tạm thời và lỗi tệp hỏng. Chấp nhận vì lúc nhập gói, `manage_packs` đã kiểm SHA-256 từng tệp, nên gói hỏng hầu như bị chặn từ bước đó.
3. **Nợ v5:** mượn tên sự kiện `pack_rejected` cho lỗi nạp tạm thời là lệch nghĩa. Thêm tên sự kiện riêng ở lần đổi hợp đồng của A2.

## Chủ dự án chạy toàn bộ test engine (21/11)
- **Kết quả:** 2605 passed, 3 skipped, 0 failed, chạy 33 phút.
- **Đối chiếu số học:** 2600 + 5 test mới trong `test_translate_text_load_errors.py` = 2605. Ca kiểm 500 được thêm vào bên trong các test hợp đồng đã có, không tạo hàm test mới. Test 422 cũ chỉ đổi tên, không đổi số lượng.
- **`load_repro_e024.py`:** công cụ chạy tay, tên không bắt đầu bằng `test_` nên pytest không thu thập. Giữ lại để tái hiện lỗi về sau.
