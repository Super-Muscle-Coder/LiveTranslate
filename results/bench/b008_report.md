# B-008 — báo cáo (bench `text-eval`, workflow `run_text_eval`, hợp đồng 2.1.0)

**Kết luận:** `bench text-eval` chạy được với engine và gói thật cả hai chiều (vi→en 170 câu, en→vi 174 câu, không câu rỗng); mọi lệnh kiểm của plan đã chạy; toàn bộ `bench\tests` 708 passed + 10 skipped, 0 đỏ. Máy: i5-12450HX, Windows 11, Python 3.11, gói thật (`LT_PACK_ARCHIVES_DIR=E:\LiveTranslate_models\packs`, `LT_MODELS_DIR=E:\LiveTranslate_models`). Không động tới `engine/`, `.contracts/`, `.plans/`.

## Baseline (Việc 0)
- **Lần 1** (`b008_baseline_pytest_run1_lt_packs_dir_is_zips.txt`): 2 failed, 617 passed, 3 skipped, 4 errors. Cả 6 đỏ nằm ở cờ `models` (`tests/models/test_installed_packs.py`): lời nhắc đặt `LT_PACKS_DIR` = thư mục chứa **zip**, còn bench hiểu biến này là thư mục gói **đã cài** (`<data-root>\packs\<pack>\manifest.json`, xem `README_dev.md`), nên không tìm thấy `manifest.json`. Không do 2.1.0, không do mã: lỗi cấu hình biến môi trường của người chạy.
- **Lần 2** (`b008_baseline_pytest.txt`, bỏ `LT_PACKS_DIR`, đặt `LT_PACK_ARCHIVES_DIR` như README): **617 passed, 9 skipped, 0 đỏ**. Không test ghim phiên bản/tập điểm giao tiếp nào đỏ vì 2.1.0. `bench/configs/shared_values.toml` còn khớp hợp đồng (`test_build_pack_contract.py` xanh; 2.1.0 không đổi `shared_values`).
- Cần Orchestrator xem: lời nhắc mở đầu của bench nên ghi `LT_PACK_ARCHIVES_DIR` thay cho `LT_PACKS_DIR`.

## Quy tắc đã cài
- **400 (Router, trước mọi việc nặng):** đúng bảy khóa; `label` đúng `formats.id` và đủ ngắn để `run_id` ≤ 64 (tối đa 45 ký tự); `direction` hai mã hai chữ cái thường **khác nhau**; `mt_threads` nguyên (không bool) ≥ 1; `sentences_path`, `engine_data_root`, `out_dir`, từng `pack_archives` là đường dẫn tuyệt đối; `pack_archives` là danh sách; thư mục cha của `engine_data_root` và `out_dir` phải có.
- **404 (Services):** `sentences_path` không phải tệp; zip trong `pack_archives` không có (details chỉ là tên tệp). Cả hai trước khi tạo bất cứ thư mục nào.
- **422:** tệp không UTF-8; dòng không rỗng không phải đối tượng đúng năm khóa; `sentence_id` sai `formats.id` hoặc trùng; `language`/`translation_target_lang` sai mã; `text` rỗng/toàn khoảng trắng; `reference_translation` không phải chuỗi không rỗng/null; null không đi đôi với `translation_target_lang` null; câu **được chọn** có đích khác `direction.target_lang`; không còn câu nào sau khi lọc. Dòng trống bị bỏ qua. Câu của ngôn ngữ khác chỉ bị kiểm hình dạng, không kiểm đích.
- **Chọn câu:** `language == source_lang`, giữ thứ tự tệp. Chép `sentences.jsonl` vào thư mục lần chạy; manifest trỏ vào bản chép.
- **Engine:** `import-pack` tuần tự cho từng zip (không gọi gì nếu rỗng), rồi một lần `translate-text --input <order trong run_dir> --data-root <engine_data_root>`, đều `--mode cli`, tiến trình con có hạn (`translate_base_timeout_s` 600 + 30 s/câu; nhập gói 900 s), hết hạn thì giết cả cây. Mã thoát khác 0, hết hạn, không đủ chính một dòng stdout `text_translation_summary` đúng khóa/kiểu, `sentence_count` ≠ số câu, `output_path` ≠ `result_path`, thiếu tệp kết quả, `items` sai số lượng/`index` không là 0..n-1/thiếu khóa/`translation` không phải chuỗi → **502**. `ERR_NOT_FOUND` từ engine → 502 kèm thông điệp ràng buộc bốn gói.
- **Manifest:** đúng mười khóa, `sentence_ids` theo `index`; `engine_version`, `pack_ids`, `load_ms` từ tóm tắt của engine; `started_wall_ms` đồng hồ hệ thống. In ra stdout một dòng. `environment.json` kèm theo (CPU, nhân logic/vật lý, RAM, OS, Python, phiên bản psutil/numpy/soxr/ctranslate2/sentencepiece, `engine_version`) — **tệp phụ, không phải kiểu hợp đồng**.
- Không chấm điểm, không gọi mạng, không thư viện mới (psutil đã có trong ghim; nạp lười chỉ khi cần giết cây/đo máy).

## Chỗ tôi tự chọn (cần Orchestrator xem)
1. Thư mục cha của `engine_data_root`/`out_dir` không có → **400** (theo cách E-018 xử `output_path`); plan chỉ ghi "thư mục cha có" ở mục 400, không nói rõ mã. Zip không có → 404 (như `run_replay`).
2. `run_id = <label>-r0-<yyyymmddThhmmss>` (cùng quy tắc `run_replay`, `repeat_index` 0). Hai lần chạy cùng `label` trong cùng một giây → thư mục trùng → 400 (không ghi đè).
3. Data root của engine là **chính** `engine_data_root` (không thêm thư mục con theo `run_id` như `run_replay`), vì `pack_archives` rỗng phải dùng gói đã có trong đó.
4. `started_wall_ms` đọc ngay trước khi chạy `translate-text` (sau khi nhập gói).
5. Kiểm tệp kết quả chỉ theo plan (số `items`, `index`, kiểu); **không** so `source` với câu gốc.
6. `EngineRunner` riêng của workflow (không import `run_replay`, quy ước 3); không lấy mẫu CPU/RSS vì plan không yêu cầu cho `text-eval`.
7. Hằng số có tên trong `workflows/run_text_eval/configs.toml`, kể cả mã `E_*` trong `details` của 422.

## Tệp
Thêm: `bench/workflows/run_text_eval/{__init__,adapters,entities,routers,services}.py`, `configs.toml`; `bench/tests/run_text_eval/{conftest,te_support,test_te_input,test_te_flow,test_te_errors}.py`, `fakes/fake_engine.py`; `bench/tests/contract/test_b008_contract.py`; `bench/tests/main/test_main_b008.py`; `bench/tests/e2e/test_e2e_text_eval.py`; `results/bench/b008_*`.
Sửa: `bench/main.py` (lệnh `text-eval`, `run_text_eval_router`, ghi chú checkpoint), `bench/pytest.ini` (thêm `tests/run_text_eval` vào `pythonpath`), `bench/README_dev.md`, `bench/tests/main/test_main_b003.py` (**một test cũ đổi**: `test_command_table_is_the_five_bench_commands` → `..._six_...`, tập lệnh thêm `"text-eval"`; đúng điều đăng ký mới, không nới gì). Khối checkpoint ở đầu `services.py` (mới) và `main.py`. Không xóa tệp.

## Kết quả
- Nhóm mới + bị ảnh hưởng ×3 (`b008_new_1..3.txt`: `run_text_eval`, `contract`, `main`, e2e `text-eval`): **199 passed** mỗi lần.
- Toàn bộ `bench\tests` một lần (`b008_full_pytest.txt`): **708 passed, 10 skipped** (baseline 617 + 91 test mới; 10 skipped = cờ `comet`/`browser`/`e2e` khác, đúng như trước, cộng 1 e2e mới khi không đặt `LT_E2E`), 0 đỏ.
- Phép cắn (`b008_mutations.txt`), cả ba bị bắt rồi khôi phục (`restored: True`): (1) đảo thứ tự câu đã chọn → `test_only_sentences_of_the_source_language_are_translated_in_file_order` đỏ; (2) bỏ lọc ngôn ngữ → đỏ (`-x` dừng ở test đầu tiên bị ảnh hưởng); (3) không chép tệp câu → `test_the_sentences_file_is_copied_into_the_run_directory_and_the_manifest_points_at_the_copy` đỏ.
- `check_scope.py --lanes-file .plans\lanes\wave37.toml check` (`b008_check_scope.txt`): `ok: true`, B-008 26 tệp, `outside_lanes` rỗng, không tệp cấm, không động vào vùng Orchestrator.
- **E2E thật** (`b008_e2e.txt`, 3 lần chạy; tệp câu dựng bằng `v3_script_tool.py build` từ `.plans/owner/v3_dev` vào thư mục tạm; nhập bốn gói ở chiều đầu, chiều sau dùng lại `engine_data_root`):

| Chiều | Số câu | `load_ms` (3 lần) | Thời gian chạy lệnh | `translate_ms` lớn nhất | Gói dịch |
|---|---|---|---|---|---|
| vi→en | 170 | 500 / 515 / 469 (lần đầu 906 khi chạy riêng) | 22,7–24,2 s (lần đầu có nhập gói ~31 s) | 188–266 | `mt-envit5` |
| en→vi | 174 | 437 / 407 / 390 | 21,8–23,1 s | 281–297 | `mt-envit5` |

Mỗi lần: số câu = số câu của chiều đó trong tệp, `sentence_ids` đúng thứ tự tệp, `index` 0..n-1, không bản dịch rỗng, mọi `translate_ms` > 0, `engine_version` 0.1.0, có `environment.json`, `sentences_path` trỏ vào bản chép. Chạy CPU, máy không yên hoàn toàn (hai phiên song song): **số thời gian chỉ để kiểm chức năng, không phải số đo chính thức** (quy ước 8).

## Chưa kiểm
- Máy tối thiểu thật; chạy với bản gói khác `mt-envit5` (chỉ có một gói dịch ở bộ này).
- Nhánh `ERR_NOT_FOUND` thật của engine khi thiếu gói ASR (chỉ kiểm bằng engine giả); nhánh hết hạn kiểm bằng engine giả (đặt hạn 1,5 s), không bằng engine thật.
- `environment.json` trên máy không có `winreg` (không phải Windows) rơi về `platform.processor()`: chưa kiểm ngoài Windows.
- Test `test_text_eval_is_listed_in_the_contract_as_a_workflow_with_no_scoring` trong `test_b008_contract.py` yếu (chỉ kiểm chuỗi `text_eval_manifest` có trong mô tả); các test còn lại của tệp đó mới là phần ràng buộc chính.
- Hai lần chạy cùng `label` trong cùng một giây: kiểm yếu (chấp nhận hoặc `run_id` khác hoặc 400), vì dấu thời gian tính theo giây.
