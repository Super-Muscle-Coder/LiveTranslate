# E-031: gói punct nạp lỗi thì làn chạy như 4.0.x (hợp đồng 2.8.0)

Phiên 041, 24/11/2026, cục bộ, Windows. `LT_MODELS_DIR=E:\LiveTranslate_models`, `LT_PACKS_DIR=E:\LiveTranslate_models\packs`.

## Thay đổi
- `recognize_speech/services.py`: `begin` gọi `_try_load_punct`; mọi `Exception` của `_load_punct` (kể cả `PackInvalid`) đã ghi `pack.pack_load_failed` (`<pack_id>@<version>;attempt=1/1;<Loại>: <thông điệp>`, cắt 200) rồi trả `None` -> làn không dựng `SentenceAssembler` (đường 4.0.x). Thiếu tệp punct kiểm trong `_load_punct` (không còn 422 ở `_check_packs`; sai kind/engine_type/ngôn ngữ/thiếu layout vẫn 422). VAD/ASR không đổi (422/500).
- `recognize_speech/adapters.py`: `OnnxPunctuator.load_checked` = nạp + chạy thử `PUNCT_WARMUP_WORDS`; `routers.py` dùng làm mặc định (lỗi lần chạy đầu lộ lúc begin, làn chạy 4.0.x từ đầu phiên).
- `translate_live`: không đổi mã (nó chỉ chuyển `punct_pack` xuống rồi nhận khung); thêm test nhất quán. Lưu ý: `lane.punct_pack`/`session.pack_ids` vẫn gồm gói punct nên `remove_pack` vẫn 409 trong phiên.
- Checkpoint của `recognize_speech` và `translate_live` đã cập nhật.

## Phạm vi lỗi đã chọn
- Lỗi nạp KHÔNG được nhớ: phiên sau thử nạp lại (có test).
- Lỗi lúc đang chạy sau khi đã nạp: `_predict_punct` ghi `pack_load_failed` một lần, ngừng gọi mô hình, trả kết quả trung tính (p_end 0, không dấu); sổ chỉ chốt theo lặng/Y_max/độ dài/xả. Làn không sập; câu đã chốt không hoàn tác.

## Ghim hợp đồng 2.7.0 -> 2.8.0
1. `engine/configs/shared_values.toml` dòng 1.
2. `engine/tests/contract/test_contract_config.py` dòng 57 (`CONTRACT_VERSION`) và tên test dòng 60.
Các chú thích "2.7.0" còn lại (manage_settings, export_diagnostics, e030_measure) ghi nơi `ui_theme` được thêm, giữ nguyên.

## Test
- Mới `tests/recognize_speech/test_punct_load_fallback.py`: 13 test (5 tiêm lỗi: `model.onnx` hỏng bằng onnxruntime thật, thiếu `tokenizer.json`, `onnxruntime` import lỗi, tạo phiên lỗi, lỗi lần chạy đầu; 5 golden trùng `golden_flag_off.json`; ASR 422/500 giữ nguyên; gói lành vẫn ghép câu; lỗi không được nhớ). Mỗi test tiêm lỗi kiểm: begin 200, có `pack_load_failed`, không `sentence_committed`, không `punct_applied`, có final.
- Sửa theo hành vi mới: 4 test trong `test_punct_pack.py`, 1 trong `test_sentence_assembly.py`; thêm 1 test ở `translate_live/test_translate_live_sentence_assembly.py`.
- Phép cắn (bắt hết): B1 raise lại -> 15 đỏ; B2 bỏ `pack_load_failed` -> 15 đỏ; B3 làn lỗi vẫn ghép câu -> 10 đỏ; B4 bỏ bắt lỗi lúc chạy -> 1 đỏ. Tệp khôi phục (diff trống).
- Toàn bộ engine: **2767 passed, 8 skipped, 0 failed** (30:21), `results/engine/e031_full2_20261124_193526.log`. (Log `e031_full_20261124_193419.log` là lần hỏng thu thập do lỗi cú pháp trong khối checkpoint của tôi, đã sửa; giữ làm vết.)
- Bốn thư mục cuối (`recognize_speech`, `translate_live`, `contract`, `main`; mỗi thư mục một lần, không ×3): **820 passed, 3 skipped, 0 failed** (16:17), `results/engine/e031_final4_20261124_200602.log`.

## Mốc thời gian
- Tệp mã sửa cuối: `engine/workflows/recognize_speech/services.py` 2026-11-24 19:35:21.
- Log cuối: `e031_final4_20261124_200602.log` kết thúc 2026-11-24 20:22:20 (sau mọi tệp mã).

## Chưa kiểm
- `onnxruntime` hoặc gói hỏng thật trên máy khác (diệt virus, thiếu runtime C++); bản dựng PyInstaller.
- Phiên đầy đủ `translate_live` + `recognize_speech` thật với gói punct hỏng (chỉ cổng giả và harness).
- Bốn thư mục chạy một lần, chưa chạy ×3 liên tiếp như bước 1 của plan.
- 3 skip của bốn thư mục và 8 skip toàn bộ không phân tích riêng.
