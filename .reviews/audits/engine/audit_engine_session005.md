# Audit E-005 (đợt 2, làn E-005) — `manage_glossary` + `translate_text`

Ngày: 23/10/2026. Người audit: Orchestrator. Khung: `audit_skeleton_v2.md`.

## 1. Kết luận: **Đạt**
Không điều kiện. Ba việc chuyển phiên sau (mục 8). Lời khai của agent khớp mọi số tôi chạy lại.

## 2. Phạm vi
Tạo: `engine/workflows/manage_glossary/` (6 tệp), `engine/workflows/translate_text/` (6 tệp), `engine/tests/manage_glossary/` (2), `engine/tests/translate_text/` (7, gồm `placeholder_sentences.json` và `placeholder_experiment.py`), `engine/tests/contract/test_manage_glossary_contract.py`, `engine/tests/contract/test_translate_text_contract.py`. Sửa: `engine/requirements.txt` (+`ctranslate2==4.8.3`, `sentencepiece==0.2.2`), `engine/tests/capture_audio/test_capture_audio_mic.py` (chỉ test, Việc 6b). `engine/main.py`, `configs/*.toml`, `capture_audio`, `recognize_speech`, `manage_packs`: so với cây đợt 1, mã **không đổi** (chỉ khác `.pyc`). Không có tệp ngoài `allow`; `engine/engine.pyproj` mtime cũ (không phải của phiên này).

## 3. Bằng chứng tự chạy (Linux, Python 3.11, ctranslate2 4.8.3, sentencepiece 0.2.2, numpy 1.26.4)
- Lệnh của tiêu chí 1: **186 passed, 6 skipped × 3** (khớp). Cả bộ engine trên cây gộp: **715 passed, 13 skipped × 3** (= 529 + 186; 7 + 6).
- Mô hình thật (gói `mt-envit5-1.0.0.zip` lấy từ máy của chủ dự án qua cầu thiết bị, `LT_PACKS_DIR` = thư mục zip, `-m models`): **6 passed**. Bản dịch 5 câu mỗi chiều trùng báo cáo (vi→en "Please tell me what time the meeting starts.", en→vi "Làm ơn cho tôi biết mấy giờ cuộc họp bắt đầu."). Trung vị 417 ms/câu trên sandbox 2 nhân (số Windows 142 ms của agent; hai máy không so được).
- Thí nghiệm Việc 4 chạy lại: `TERM{n}` **30/30 và 30/30**; `#{n}#` hỏng vì mô hình chèn khoảng trắng ("# 1 #"), đúng lời khai.
- Việc 6b: test 48 kHz chạy riêng 30 lần — **bản cũ 25/30 (đỏ 5 lần, tái hiện F1 của audit đợt 1), bản mới 30/30**. `capture_audio` cả thư mục: 75 passed, 1 skipped (khớp). Test mới còn khẳng định `chunks_dropped == 0`; giá trị "39 khối ra" (bộ đổi tần soxr giữ một khối) thay cho "đúng 40" của plan là đo thật, chấp nhận.
- Tiêu chí tĩnh: không import chéo giữa workflow; không có `"vi"`, `"en"`, `envit5`, `en: `, `vi: ` trong mã hai workflow; import hai workflow không nạp `torch`.

## 4. Phép cắn
Agent: 7/7 bị bắt. Orchestrator thêm 18 (kiểm bằng khung `bite5/run.py`, mỗi phép một cây mới, `-x`), **18/18 bị bắt**: khớp thuật ngữ phân biệt hoa/thường; khóa gộp thuật ngữ không casefold; `end()` không xóa phiên; `begin()` bỏ kiểm đang chạy; `translate` bỏ kiểm khớp session; dịch lại dùng câu đã che; bỏ kiểm chiều của gói; tắt bộ nhớ đệm mô hình; cho đường dẫn gói thoát thư mục; bỏ kiểm ký hiệu lạ; cắt tiền tố không giới hạn; mất `segment_id`; `save` xóa mọi chiều; trùng thuật ngữ phân biệt hoa/thường; không bỏ khoảng trắng thuật ngữ; đọc tệp hỏng rồi ghi đè; lệch một ở `max_entries`; bảng rỗng vẫn giữ.

## 5. Đối chiếu hợp đồng
`manage_glossary`: `get_glossary_http`/`save_glossary` có 200/400, `get_glossary_local` không có 400 nên chiều sai hình dạng là `ValueError`. `translate_text`: `begin_translation` 200/409/422, `translate_sentence` 200/409, `end_translation` 200/404. Khóa vào/ra khớp `data_schema`; lỗi ghi nhật ký không làm sập; `text` chỉ có khi `log_text=true`.

## 6. Quyết định ngoài plan (chấp nhận)
`hops` sai hình dạng là `ValueError`; kiểm ký hiệu chỉ khi có thuật ngữ khớp; tên tệp trong gói tìm theo phần tên trong `pack_file_layouts`; bộ thuật ngữ chụp một lần ở `begin` (lưu giữa phiên không đổi phiên đang chạy); đường trung gian chỉ dùng bộ người dùng của chiều tổng.

## 7. Ba điểm "Cần từ Orchestrator" — xử lý
1. **Gói dự phòng khi dịch chậm.** `translation_begin` không mang gói dự phòng nên workflow không có dữ liệu: đúng khi chưa làm. Cần thay đổi hợp đồng (hoặc bỏ câu trong mô tả); gom vào `.plans/contract_1_2_backlog.md`, quyết cùng plan E-008.
2. **`user_settings.glossary_enabled` không tới được `translate_text`** (không có trường nào mang cờ này ở `session_request`, `translation_begin`). Cũng cần thay đổi hợp đồng; cùng backlog. Hiện bộ thuật ngữ luôn áp dụng.
3. **Thiếu `shared_vocabulary.json` trong `required_files`.** Xác nhận bằng gói thật: có `shared_vocabulary.json`, hợp đồng không đòi; gói không có tệp này cũng đã được `manage_packs` kiểm sha256 theo `manifest.files`, và `translate_text` trả 422 an toàn. Hợp đồng **không đổi** (từ vựng có hai dạng: một tệp chung hoặc cặp nguồn/đích, `required_files` không biểu diễn được "hoặc"). Giao `build_pack` kiểm trước khi tạo zip: B-003 Việc 0b-3.

## 8. Việc chuyển phiên sau
- E-006 ráp: `TranslateTextRouter(config, event_log, glossary_lookup, *, model_factory=None, clock=None)`; `glossary_lookup = ManageGlossaryRouter.get_glossary_local`; `TranslateTextConfig.from_values(pack_file_layouts, read_workflow_configs())`; `ManageGlossaryConfig.from_values(glossary_file, read_workflow_configs())`. Plan E-006 đã nêu.
- Hai điểm http của `manage_glossary` chờ máy chủ cục bộ (E-007) với kiểm token/Host/Origin.
- Bản dịch giữ khoảng trắng quanh dấu gạch ("double - check") do SentencePiece giải mã: không phải lỗi của workflow; chuẩn hóa chữ của `score_run` (bỏ dấu câu) làm nó vô hại ở chấm điểm, nhưng sẽ hiện ở phụ đề. Ghi nhận cho E-008 nếu thấy khó coi khi thử người dùng.
