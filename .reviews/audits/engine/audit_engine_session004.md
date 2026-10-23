# Audit E-004 (đợt 1, làn E-004) — `recognize_speech`

Ngày: 23/10/2026. Người audit: Orchestrator. Khung: `audit_skeleton_v2.md`.

## 1. Kết luận: **Đạt**
Không điều kiện. Hai ghi chú nhỏ cho phiên sau (mục 8).

## 2. Phạm vi
Tạo: `engine/workflows/recognize_speech/` (6 tệp), `engine/tests/recognize_speech/` (6 tệp), `engine/tests/contract/test_recognize_speech_contract.py`. Sửa: `engine/requirements.txt` (+`sherpa-onnx==1.13.8`, `sherpa-onnx-core==1.13.8`), `engine/configs/shared_values.toml` (+`pack_file_layouts`, nguyên văn hợp đồng 1.1.0). Khớp báo cáo, trong `allow`. Main không đổi (đúng plan).

## 3. Bằng chứng tự chạy (Linux, Python 3.11, sherpa-onnx 1.13.8, numpy 1.26.4)
- Bộ test của làn: **96 passed, 5 skipped × 3** (khớp).
- Test mô hình thật (mô hình tải độc lập trong sandbox): **5 passed**. Zipformer: 3 câu chốt, chữ và mốc **trùng từng ms** với số agent đo trên Windows — `(70-3678) "Rồi cũng hỗ trợ cho lâu lâu cũng cho gạo cho này kia."`, `(5030-6942) "Những nơi đã khống chế được căn bệnh."`, `(8294-9822) "Âm lượng tivi giảm."`; 11 chữ tạm, `stable_prefix_chars` tăng dần, không cắt giữa tiếng. Parakeet: 2 câu (`0.wav` có khoảng ngừng giữa hai câu). Nạp Zipformer → Parakeet → Zipformer cùng tiến trình: không hủy. Thời gian giải mã tham khảo (sandbox, không giới hạn nhân): Zipformer 137 ms, Parakeet 649 ms trung vị mỗi câu.
- `model_type=""` có trong adapter (hằng `AUTO_MODEL_TYPE`), có test khóa đối số.
- Tiêu chí 4: không import chéo; không tên ngôn ngữ/mô hình trong workflow.

## 4. Phép cắn
Agent: 10/10 bị bắt. Orchestrator thêm 10, **10/10 bị bắt**: bỏ kiểm ngôn ngữ của gói; bỏ kiểm tệp bắt buộc; luôn thêm dấu câu bất kể `needs_punctuation`; tiền tố ổn định không lùi về khoảng trắng; bỏ câu chốt rỗng của đoạn đã có chữ tạm; hàng đợi đầy mà vẫn nhận im lặng; không gọi `failure_sink`; nhận khối khi đang kết thúc; `final_emitted.value_ms` = thời gian giải mã thay vì độ trễ chốt; không xả đoạn cuối khi `end`.

## 5. Đối chiếu hợp đồng
Ba endpoint đúng nhãn (200/409/422; 200/409; 200/404); đầu vào sai hình dạng → `ValueError`; bốn kiểu ra đúng khóa; sự kiện thuộc `log_event_names`; `text` null khi `log_text=false`.

## 6. Quyết định ngoài plan (chấp nhận)
`vad_factory` cho test; `partial_revised.count` theo tiền tố thô (đo đúng số ký tự bị sửa); điểm cắt là đầu khung năng lượng thấp nhất; enum sai trong `pack_runtime_info` là `ValueError` (lỗi lập trình của bên gọi), lỗi nghĩa là 422.

## 7. Sự cố `pkill` của làn B-001
Báo cáo E-004 không ghi lần chạy nào bị ngắt; kết quả tái lập được. Coi như không ảnh hưởng.

## 8. Việc chuyển phiên sau
- Chữ tạm giống hệt lần trước vẫn được phát (lần 10 và 11 trên Zipformer): tốn một bản tin, không sai. E-006 có thể bỏ qua ở `translate_live` nếu cần — không bắt buộc.
- `end_recognition` hết `end_join_timeout_ms` mà luồng nền chưa xong thì trạng thái bị xóa nhưng luồng vẫn có thể gọi đầu nhận; `translate_live` (E-006) phải trả 409 cho sự kiện của phiên đã kết thúc (đã có trong plan L7).
