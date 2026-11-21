# E-024 (D-6): báo cáo — ĐÃ SỬA (hợp đồng 2.5.0)

## Tái hiện (`engine/tests/translate_text/load_repro_e024.py`, gói thật mt-envit5-1.0.0; mỗi lượt: router mới, nạp hai chặng cùng một gói, dịch một câu)

| Tải | Lỗi / lượt |
|---|---|
| không tải | 0/20 |
| CPU 100 % mọi nhân (12 tiến trình) | 0/20 |
| RAM giữ 90 % bộ nhớ còn trống | 0/20 |
| RAM giữ 97 % | 0/20 |
| 8 luồng nạp mô hình song song | 0/20 |

Không tái hiện được; không có nguyên văn `RuntimeError` (log `e024_run_*.log`).

## Nguyên nhân gốc
Chắc chắn ở mã: `_load_model` bọc MỌI `Exception` của model_factory thành `PackInvalid` → router trả 422 `ERR_PACK_INVALID`, nên lỗi nạp tạm thời bị báo là "gói hỏng". Nguyên nhân của chính `RuntimeError` ngày 20/11 **chưa xác định**.

## Sửa (`engine/workflows/translate_text/`)
- `services.py` `_create_model`: chỉ `PackInvalid` (lỗi toàn vẹn gói đã biết) → 422, không thử lại. Lỗi khác: thử lại tối đa `model_load_retries` (mặc định 1) lần; hết lượt thì đi thẳng ra, router trả 500 `ERR_INTERNAL` (đã khai ở 2.5.0).
- Mỗi lần lỗi ghi `pack_rejected`, detail `load_failed;attempt=N/M;<Loại>: <thông điệp đầy đủ>`, cắt ở `load_detail_max_chars` = 200 (khớp event log). Tên sự kiện mượn theo quyết định chủ dự án; lệch nghĩa ghi là nợ v5 (tên riêng ở lần đổi hợp đồng A2).
- `configs.toml` + `entities.py`: `model_load_retries`, `load_detail_max_chars`, kiểm giá trị.

## Test
- Mới: `test_translate_text_load_errors.py` (5 test: thử lại rồi 500; hồi phục ở lần thử lại; PackInvalid 422 không thử lại; 0 lần thử lại; cắt detail) và ca 500 trong `contract/test_translate_text_contract.py` (nhãn 500 khai, mã `ERR_INTERNAL`, hình dạng lỗi).
- Phép cắn: đặt lại catch-all cũ → 4 test đỏ (3 mới + ca hợp đồng); đã khôi phục bản sửa.
- **Test cũ ĐÃ ĐỔI, có phê duyệt:** `test_begin_turns_a_model_load_failure_into_422_and_stays_free` → `test_begin_turns_a_persistent_model_load_failure_into_500_and_stays_free` (`test_translate_text_service.py`). Lý do: nó khóa đúng hành vi hợp đồng 2.5.0 thay (RuntimeError lúc nạp → 422). Nay: mọi lần thử đều lỗi, kỳ vọng 500 `ERR_INTERNAL`, đúng `1 + model_load_retries` lần thử, thông điệp lỗi không lọt vào thân phản hồi, phiên vẫn rảnh (begin lại được). Không nới ngưỡng nào. Phê duyệt: chủ dự án theo điều cấm 11.
- Ba lượt `engine/tests/translate_text` + `engine/tests/contract`, gói thật (`LT_PACKS_DIR=E:\LiveTranslate_models\packs`): **335 passed, 0 failed, 0 skipped** ×3 (`e024_pytest_after_fix_1..3.log`). `e024_pytest_run1..3.log` là các lượt trước khi sửa test cũ (334 + 1 failed), giữ nguyên.

## Chưa kiểm
- Nguyên văn và nguồn `RuntimeError` thật; thử lại 1 lần có đủ cho lỗi tạm thời thật hay không.
- Mô hình `model.bin` hỏng thật nay trả 500 (CT2 ném RuntimeError, không phân biệt được với lỗi tạm thời) thay vì 422; gói hỏng thường bị bắt sớm bởi kiểm tệp/SentencePiece (vẫn 422).
- Toàn bộ test engine (mốc 2600 + 3 skipped): chủ dự án chạy sau phiên. Test translate_live chưa chạy riêng.

## Checkpoint
Ghi: `engine/workflows/translate_text/{services.py,entities.py,configs.toml}`, `engine/tests/translate_text/{load_repro_e024.py,test_translate_text_load_errors.py,test_translate_text_service.py}`, `engine/tests/contract/test_translate_text_contract.py`, `results/engine/e024_*`. Không động tới Main, requirements, hợp đồng; không git add/commit/push.
