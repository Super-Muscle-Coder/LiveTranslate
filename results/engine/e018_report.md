# E-018 — báo cáo (engine translate-text, hợp đồng 2.1.0)

**Kết luận:** `engine translate-text` chạy được với gói thật cả hai chiều; mọi lệnh kiểm trong plan đã chạy; toàn bộ engine 2505 passed + 3 skipped, 0 đỏ. Máy: i5-12450HX, Windows 11, Python 3.11, gói thật (`LT_PACKS_DIR`, `LT_MODELS_DIR`).

## Baseline (mục 0) — `e018_baseline_pytest.txt`
2 failed, 2429 passed, 3 skipped. Cả hai đỏ do hợp đồng 2.1.0 (không có đỏ lạ):
- `test_translate_live_contract.py::test_endpoint_keys_are_router_methods_and_addresses_match` — hợp đồng có thêm điểm `run_text_translation`, Router chưa có.
- `test_translate_live_contract.py::test_declared_labels_and_error_codes` — như trên (bảng nhãn).

## Quy tắc đã cài
- **Router (400 trước mọi cổng):** đúng 4 khóa; `direction` đúng kiểu; `mt_threads` nguyên (không bool) ≥ `MIN_MT_THREADS`; `sentences` danh sách không rỗng gồm chuỗi không toàn khoảng trắng; `output_path` tuyệt đối, thư mục cha có, không phải thư mục (tệp có sẵn được ghi đè). Tệp `--input` hỏng/không phải đối tượng → 400 ở Main.
- **Thực thi:** `resolve_route` → `begin_translation` (lane 1, một đích, `log_text` false) → `translate_sentence` từng câu theo thứ tự, `segment_id` từ 1 → `end_translation` trong `finally`. Không capture/nhận dạng/phụ đề/máy chủ; không ngữ cảnh giữa câu. Nhãn 404/422 chuyển nguyên từ cổng; lỗi khác → 500 `ERR_INTERNAL`, không tệp.
- **Đo:** đồng hồ đơn điệu; `translate_ms` quanh một `translate_sentence`; `load_ms` = `begin_translation`; làm tròn lên (sau `ROUND_DIGITS`). **Không có warm-up** ở phiên thật nên câu đầu tính như thật. Thuật ngữ theo `glossary_enabled` của thư mục dữ liệu (như replay).
- **Ghi:** UTF-8 không BOM, `ensure_ascii=False`, tệp tạm cùng thư mục + `os.replace`; lỗi thì dọn tệp tạm, tệp cũ giữ nguyên.
- **Main:** `translate-text` trong `CLI_COMMANDS`; web/desktop từ chối (mã 2); `build_text_translation_router` dựng riêng, không gọi `build_pipeline_routers`, không nạp sounddevice/sherpa_onnx/soxr (có test).

## Chỗ phải chọn thêm (cần Orchestrator xem)
1. `mt_threads`: phiên thật chỉ kiểm kiểu nguyên, không có hằng miền. Tôi thêm sàn `MIN_MT_THREADS = 1` (khớp `max(1, …)` của translate_text) để 0/âm là 400 thay vì lặng lẽ thành 1. Không có trần.
2. Các trường tuning translate_text không đọc: `engine replay` không có mặc định (nằm trong đơn). Đặt `[text_translation_tuning]` ở `translate_live/configs.toml` = 1 / true / 500 / 1500 (giá trị test replay và hiệu chuẩn dùng).
3. `direction` cùng ngôn ngữ nguồn và đích → 400 (không có đường dịch).
4. `pack_ids`: gói dịch theo thứ tự chặng, **bỏ trùng**.
5. `resolve_route` đòi cả gói VAD/ASR của chiều đó; thiếu gói nhận dạng cũng là 404 dù chỉ cần gói dịch (đúng như plan "đúng đường của phiên thật").

## Tệp
Sửa: `engine/main.py`, `engine/workflows/translate_live/{entities,adapters,routers,services}.py`, `configs.toml` (+ khối checkpoint của `main.py` và `services.py`). Thêm test: `tests/translate_live/test_text_translation.py`, `tests/main/test_main_translate_text.py`, `tests/e2e/test_e2e_translate_text.py`. Không xóa tệp.

## Test cũ đổi (chỉ tập kỳ vọng theo hợp đồng 2.1.0, không nới)
- `contract/test_translate_live_contract.py`: thêm 4 cặp khóa `TEXT_TRANSLATION_*`, thêm `run_text_translation` vào bảng địa chỉ/bên gọi/đầu vào/nhãn, thêm khẳng định mã lỗi 200/400/404/422.
- `main/test_main_import_pack.py`, `test_main_replay.py`, `test_main_web.py`: tập lệnh con thêm `"translate-text"` (đúng điều đăng ký mới).

## Kết quả
- Nhóm mới + bị ảnh hưởng x3 (`e018_new_1..3.txt`): 472 passed mỗi lần (gồm 6 e2e thật).
- E2E thật: vi→en 6 câu, en→vi 6 câu: `items`/thứ tự/bản dịch khác rỗng/`translate_ms` > 0 (62–125 ms), `load_ms` 391–422 ms; hai lần chạy và câu lặp trong một lần cho cùng bản dịch; quét toàn bộ thư mục dữ liệu không thấy câu mồi lẫn bản dịch của nó, mọi `log_event.text` null.
- Toàn bộ `engine\tests` một lần (`e018_full_pytest.txt`): **2505 passed, 3 skipped**, 1960 s.
- Phép cắn (`e018_mutations.txt`), đều bị bắt rồi khôi phục: đảo thứ tự câu; không nguyên tử; `log_text` true; nạp `sounddevice`; bỏ `end_translation`. (Lần đầu thử nạp `capture_audio.adapters` sống sót vì module đó nạp sounddevice muộn; thay bằng `import sounddevice` thì đỏ.)
- `check_scope` (`e018_check_scope.txt`): `ok: true`, E-018 19 tệp, không ngoài làn.

## Chưa kiểm
Máy tối thiểu thật; chạy với `--data-root` có cài đặt `glossary_enabled=false` (chỉ đi qua cùng đường như replay, chưa có test riêng); `.bak` tạm của phép cắn đã xóa, `git status` chỉ còn tệp trong làn.
