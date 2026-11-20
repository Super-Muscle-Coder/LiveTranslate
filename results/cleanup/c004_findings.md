# C-004 — Rà soát dọn dẹp layer `bench/` (Phase 1, chỉ đọc)

Lane C-004, wave 59, chạy cục bộ. Hợp đồng 2.3.0 (`approved`). Cây git sạch lúc bắt đầu (`1329b00`). Phase 1 không sửa, không xóa tệp nào trong `bench/`; chỉ ghi vào `results/cleanup/c004_*`.

## 0. Số kiểm thử trước mọi thay đổi (baseline)

Máy Windows, `bench\.venv`, không đặt biến `LT_*` (nên `models`, `e2e`, `comet`, `browser` bỏ qua), lúc 20/11/2026 khi 5 lane cùng chạy.

| Lệnh | Kết quả | Tệp thô |
|---|---|---|
| `pytest bench\tests\contract bench\tests\build_pack -q` | **228 passed** | `c004_baseline_contract_buildpack.txt` |
| `pytest bench\tests -q` (toàn bộ) | **861 passed, 11 skipped**, 213,97 s | `c004_baseline_full.txt` |

- Prompt và CLAUDE.md §7 ghi mốc B-014 là **222** cho `contract`+`build_pack`; số thật hôm nay là **228** (+6). Lệch này là do test thêm sau B-014 (D-2 ngày 17/11), không phải lỗi; Phase 2 phải so với 228, không so với 222.
- Lần ghi toàn bộ gần nhất trong CLAUDE.md là 856 + 10 skipped (10/11); hôm nay 861 + 11 skipped (thêm test B-014/D-2).
- 11 skipped = 3 `e2e` + 6 `models` + 1 `comet` + 1 `browser`, đều là cờ tắt mặc định (`tests/conftest.py`, `test_rr_browser.py`). Không có test nào bị bỏ vì lý do khác.
- Hai lệnh pytest đều thoát 0. (Một thông báo "failed, exit 1" của công cụ nền chỉ do lệnh `tail -5 a b` sai cú pháp của tôi, không phải pytest.)

Các script kiểm tra tôi dùng nằm ở `results/cleanup/c004_scripts/` để chạy lại: `checkpoint_blocks.py`, `checkpoint_items.py`, `contract_keys.py`, `unused_symbols.py`, `config_keys.py`, `reachability.py` (chạy bằng `bench\.venv\Scripts\python -I <script>`).

**Lưu ý vận hành:** đừng `grep -r bench` vì `bench\.venv` và `bench\comet\.venv` rất lớn; dùng `git grep` (chỉ tệp theo dõi).

Tóm tắt: layer bench sạch hơn mong đợi. **Không có mô-đun nguồn nào chết, không có tệp test mồ côi.** Phát hiện chính nằm ở mức 2 (checkpoint cũ/sai khuôn) và vài lệch nhỏ ở mức 1, 3. Bảng ứng viên xóa ở mục 4 kết luận **không đề xuất xóa tệp nào**; chỉ có một hằng số chết (mức symbol) kèm đề xuất giữ.

---

## 1. Kiến trúc (WCA)

Kiểm: sơ đồ import (AST, gồm import lười), vai trò từng lớp, Main.

**Đạt:**
- 7 workflow đủ lớp (`entities`, `adapters`, `services`, `routers`, `configs.toml`) đúng tên với `clause_c_bench` của hợp đồng: `validate_dataset`, `build_pack`, `run_replay`, `run_text_eval`, `score_text_eval`, `score_run`, `summarize_runs`.
- **Không có import chéo workflow** (script `reachability`/regex trên mọi `.py` của `bench/workflows`: 0 lần). `score_run` lấy manifest qua callable `read_run` do Main trao; `score_text_eval` qua `read_manifest`; `summarize_runs` qua `score_in_process` (`main.py:312-313`, `:360`). Đúng quy ước 3.
- Chiều phụ thuộc trong workflow: `entities` không import gì; `adapters` chỉ import `entities`; `services` chỉ import `adapters` (làm kiểu) và `entities`; `routers` chỉ import `entities`, `services`. Services không tự khởi tạo Adapters (chỉ `ZipEntrySpec`, xem F1-3), không `open(`/`subprocess`/`shutil` (0 lần).
- Cấu hình chỉ Main đọc (`read_toml`, `main.py:131`); workflow nhận `raw` qua `from_toml`. Không `tomllib` trong workflow (0 lần).
- Thư viện nặng (`numpy`, `soxr`, `psutil`, `playwright`, `jiwer`, `sacrebleu`, `torch`, `transformers`, `ctranslate2`, `sentencepiece`, `winreg`) chỉ nạp lười trong hàm hoặc tiến trình con; test `test_importing_main_does_not_load_torch` giữ ràng buộc.
- Mọi khối ráp nối nằm ở Main; Main có `CLI_COMMANDS` đúng khuôn engine.

**Phát hiện (không sửa trong wave này theo plan; ghi để lên lịch phiên sau):**

| # | Vị trí | Vấn đề | Chứng cứ | Mức |
|---|---|---|---|---|
| F1-1 | `workflows/run_text_eval/routers.py:93-96` | Routers gọi `os.path.isdir` (đọc hệ tệp). Lớp Routers chỉ kiểm hình dạng; kiểm "thư mục cha tồn tại" là I/O, thuộc Adapters/Services. | `git grep` `os.path.isdir` trong `routers.py` của cả 7 workflow: chỉ chỗ này. Test `tests/run_text_eval/test_te_input.py:40` (`test_a_missing_parent_of_the_data_root_or_out_dir_is_400`) kiểm hành vi này qua Routers, nên khi chuyển lớp phải kiểm lại test. | thấp |
| F1-2 | `main.py:167-178` và `:191-202` | `parse_build_pack_args` và `parse_input_order` trùng hệt nhau (chỉ khác chuỗi `prog`). `build_pack_command` có thể dùng `parse_input_order(args, "bench build-pack")`. | Đọc hai hàm: thân giống từng dòng. `git grep` thấy `parse_build_pack_args` chỉ được `main.py:183` dùng, không test nào nhắc tên hàm; `test_main_cli.py` chỉ kiểm hành vi `--input` qua tiến trình con. | thấp |
| F1-3 | `workflows/build_pack/adapters.py:83` và `services.py:413` | `ZipEntrySpec` (dataclass giá trị) định nghĩa ở Adapters nhưng Services tự tạo. Giá trị thuần nên thuộc Entities. | `git grep ZipEntrySpec`: định nghĩa ở adapters, dùng ở services. | thấp |
| F1-4 | `main.py:226-229` (`engine_command`) | Tách chuỗi lệnh engine và dò tệp có thật nằm trong Main. Là logic nhỏ, không phải nghiệp vụ; theo ghi chú B-002 đã chủ ý. Ghi nhận, **không** cần sửa. | NOTES của Main. | thông tin |
| F1-5 | 7 `routers.py` | `error_body` lặp 7 lần, `_is_int`/`is_absolute` lặp 2-3 lần. Do quy ước 3 (workflow không import nhau) nên là trùng lặp có chủ ý; chỉ có thể gom nếu có thư viện chung ngoài workflow (cần quyết định kiến trúc). | `git grep "^def error_body"` ra 7 kết quả giống hệt. | thông tin |
| F1-6 | `workflows/build_pack/convert_ct2.py` | Tệp thứ sáu cạnh năm lớp, là điểm vào tiến trình con (`python -m workflows.build_pack.convert_ct2`), không thuộc năm lớp. Có chủ ý và đã ghi ở checkpoint (EXP-003, NOTES); không phải lỗi. | `configs.toml:12` `converter_module`. | thông tin |

---

## 2. Giao thức 07 và 08: khối checkpoint

Kiểm bằng `checkpoint_blocks.py` (tìm thẻ, bỏ tiền tố `# `, `yaml.safe_load`, đủ 5 trường đầu và 4 mục) và `checkpoint_items.py` (id theo `<workflow>-EXP-<n>`, EVIDENCE đủ `claim/how/result/recorded_at`, NOTES đủ `written_at`).

**Đạt:** mỗi trong 7 workflow có **đúng một** khối, ở đầu `services.py` (`component: services`, `clause: clause_c_bench`); Main có đúng một khối ở `main.py:1-74`; cả 9 khối parse được YAML. Không có khối ở `adapters/entities/routers`. Mọi EXPERIENCES của workflow đúng công thức id, mọi EVIDENCE/NOTES của workflow đủ trường. Không có UNSOLVED_PROBLEMS (0 vấn đề mở).

Phát hiện (đều là sửa **văn bản**, hợp lệ cho Phase 2 mục 2; không sửa hành vi). Quy tắc 07 cấm sửa hoặc xóa lượt thử của UNSOLVED_PROBLEMS; ở đây không có mục đó. NOTES/EVIDENCE cũ không nên xóa theo "Never delete" của plan, nên đề xuất là **thêm ghi chú thay thế**, không xóa dòng cũ.

| # | Vị trí | Vấn đề | Chứng cứ | Đề xuất Phase 2 |
|---|---|---|---|---|
| F2-1 | `configs/shared_values.toml:1-17` | Khối thứ hai `component: main` với `workflow: bench_configs` (không phải tên workflow, hạ tầng cắt ngang hay `main`) nằm cạnh khối Main thật ở `main.py`. 07 chỉ cho **một** khối Main mỗi layer. | `checkpoint_blocks.py`: `wf=bench_configs comp=main`. | Hỏi Orchestrator: gộp nội dung vào khối Main (`main.py`) rồi bỏ khối này, hay giữ như ngoại lệ. **Không tự quyết.** |
| F2-2 | `configs/shared_values.toml:8-14` | EXPERIENCES và EVIDENCE là chuỗi thuần, không phải mapping `id/content`, `claim/how/result/recorded_at` → sai khuôn 07. | `checkpoint_items.py`: `EXP[0] not mapping (str)`, `EVID[0] not mapping (str)`. | Viết lại đúng khuôn (nội dung giữ nguyên). |
| F2-3 | `configs/shared_values.toml:14,18` | Văn bản cũ: "(2.0.0)" và "max_lanes = 2" trong khi bản sao là 2.3.0 và `max_lanes = 3` (dòng 19). | Đối chiếu `.contracts/data_schema.yaml:538-539`. Test `test_shared_values_toml_matches_contract_verbatim` đạt, nên giá trị đúng, chỉ chữ chú thích cũ. | Sửa chữ thành 2.3.0 và ghi mốc `max_lanes` 2→3. |
| F2-4 | `main.py:5-6` | `last_updated_by/at` là 27/10 nhưng các NOTES B-008, B-009 viết 10/11 (`main.py:63-73`). Đầu khối không phản ánh lần cập nhật cuối. | `checkpoint_items.py`: `last_updated_at 2026-10-27` so với `newest note 2026-11-10`. | Cập nhật hai trường đầu khi phiên Phase 2 sửa. |
| F2-5 | `workflows/validate_dataset/services.py:12`, `run_text_eval/services.py:12`, `score_text_eval/services.py:12` | `EVIDENCE: []` trong khi hợp đồng ghi `status: đã_hoàn_thiện` cho cả ba. 07 (mục "Gom và đối chiếu") coi đó là mâu thuẫn cần nêu; 06 bước 6.6 yêu cầu bằng chứng chạy thật. | `checkpoint_blocks.py`: `ev=0` cho ba workflow này. | **Chỉ ghi bằng chứng thật**: chạy lại test của từng workflow (ví dụ `pytest bench\tests\validate_dataset -q`) rồi dán số thật. Tuyệt đối không bịa (điều cấm 4). Cần Orchestrator quyết có làm không. |
| F2-6 | `workflows/score_run/services.py:71-72` (b) | NOTES nói câu rơi ngoài mọi cửa sổ "cảnh báo một dòng ra stderr" và run_score không có trường mang con số. Hiện đã có `unassigned_segments` (`entities.py:25`, `:518`) và không còn cảnh báo stderr (`git grep stderr` trong `services.py` của score_run: chỉ trong comment). B-004 note thứ hai đã thay thế, nhưng note (b) cũ vẫn viết ngược. | Đối chiếu `score_run/services.py:71` với note B-004 (a) bắt đầu ở `:82` và `entities.py`. | Thêm ghi chú "thay thế bởi B-004 (a)" ngay dưới note (b); không xóa note cũ. |
| F2-7 | `workflows/score_run/services.py:78` (g) | NOTES: "ui_rendered trong nhật ký → ValueError (chặng 1 chưa hỗ trợ)". Hiện `ui_rendered` được hỗ trợ (B-004, hợp đồng 1.2.0): `git grep ValueError` trong `score_run/services.py` không có kết quả, và EXP-003/EXP-004 mô tả cách xử lý. | Như trên; test `test_ui_rendered_events_are_ignored_when_the_run_has_no_ui_client` được nêu ở note run_replay. | Như F2-6. |
| F2-8 | `workflows/summarize_runs/services.py:54` (g) | NOTES: "unassigned_segments KHÔNG có trong run_score nên không vào báo cáo". Note kế (c) cùng khối nói đã thay đổi; hai note mâu thuẫn trong cùng khối. | Đọc `summarize_runs/services.py:54-60`. | Như F2-6. |
| F2-9 | `score_run/services.py:35`, `summarize_runs/services.py:30`, `build_pack/services.py:57-58` | EVIDENCE ghi số test cũ (506 passed/8 skipped, 163 passed/6 skipped, 23/10) không còn đúng; EVIDENCE chỉ giữ bản mới nhất theo 07 ("ghi đè mục cũ cùng khẳng định"). Số thật hôm nay ở mục 0. | So với baseline mục 0. | Ghi đè bằng số chạy lại (cùng lệnh `how`). Các EVIDENCE khác (COMET, phép cắn) vẫn đúng nguồn, giữ nguyên. |
| F2-10 | `workflows/run_replay/services.py` (NOTES R6, "B-004 Q1-Q8") | Một note ghi tên test cũ đã đổi (`test_command_table_is_the_four_bench_commands` → `..._five_...`); hiện test tên khác. Không sai về lịch sử. | Chỉ là ghi nhận lịch sử, cố ý. | Không cần sửa. |
| F2-11 | Tính nhất quán `last_updated_by` | Dạng `coding-agent@2026-10-27#004` (số phiên `004`/`B008`/`D-2`/`002`) không thống nhất, nhưng 07 cho phép "dự án quy định"; CLAUDE.md không quy định. | `checkpoint_blocks.py` cột `by=`. | Chỉ ghi nhận; không sửa. |

**Protocol 08 (vận hành):** chỉ áp dụng cho Orchestrator/plan; coding agent không gom checkpoint. Không có sự cố hợp đồng đang mở nào trong checkpoint của bench (UNSOLVED_PROBLEMS rỗng ở cả 9 khối).

---

## 3. Khớp hợp đồng 2.3.0

Kiểm độc lập (không chỉ dựa test hiện có): `contract_keys.py` nạp `data_schema.yaml` qua `tests/contract/contract_types.object_keys` rồi so thứ tự khóa với mọi hằng `*_KEYS` trong `entities.py` (29 hằng) và mọi danh sách `*_keys` trong `configs.toml` (21 danh sách).

**Đạt:**
- **Điểm giao tiếp:** 10 điểm của `clause_c_bench` (`api_contract.yaml:669-794`) đều có trong code, đúng form: 7 lệnh `cli` (`build-pack`, `validate-dataset`, `run`, `run-ui`, `text-eval`, `text-score`, `summarize`) = `CLI_COMMANDS` ở Main; 3 điểm `in_process` (`read_run`, `read_manifest`, `score_in_process`) là hàm Routers. Mọi lệnh `bench ...` đúng chữ trong `address`. Không có lệnh nào ngoài hợp đồng.
- **Kiểu:** 29/29 hằng khóa trong `entities.py` bằng đúng thứ tự khóa hợp đồng; 21/21 danh sách trong `configs.toml` bằng hợp đồng (`dataset_manifest`, `dataset_clip`, `term_reference`, `text_eval_sentence`, `text_translation_summary/result/item`, `text_score_order`, `text_score_meta`, `summary_order`, `findings_report`, `suggestion`). Ngoài ra `ORDER_KEYS` ở Routers của `pack_build_order` (17 khóa), `replay_order`, `dataset_check_order` được test contract kiểm.
- **Mã lỗi:** bench chỉ dùng `ERR_VALIDATION`, `ERR_NOT_FOUND`, `ERR_DATASET_INVALID`, `ERR_ENGINE_FAILED`, `ERR_INTERNAL`, đều có trong `error_codes`; nhãn theo endpoint khớp (`LABELS_BY_CODE`, test `test_*_labels_and_codes_equal_the_contract` xanh).
- **`shared_values`:** `bench/configs/shared_values.toml` có đủ 7 khóa `shared_values` của hợp đồng 2.3.0 (`audio_pcm_format`, `log_schema_version`, `pack_file_layouts`, `max_lanes`=3, `subtitle_font_scale_range`, `subtitle_stream_close_codes`, `log_event_names`); test verbatim xanh.
- **Gửi qua ranh giới engine:** `file_session_request` (`source` đủ 5 khóa, `direction`, `log_text`, `tuning`), `web_replay_order`, `import_order` (`--archive_path`), `text_translation_order` (`ENGINE_ORDER_KEYS`, có assert ở `run_text_eval/services.py:201`) đúng hình dạng. Địa chỉ engine dùng (`import-pack`, `replay`, `replay-web`, `translate-text`) khớp `api_contract.yaml:278,521,532,544`.
- **status:** cả 7 workflow bench là `đã_hoàn_thiện` ở `data_schema.yaml` (đúng với code tồn tại và test xanh); mâu thuẫn duy nhất với checkpoint là F2-5 (EVIDENCE rỗng).

**Phát hiện:**

| # | Vị trí | Vấn đề | Chứng cứ | Mức |
|---|---|---|---|---|
| F3-1 | `workflows/run_text_eval/services.py:212-213` | Ghi `environment.json` vào thư mục lần chạy; không phải kiểu hợp đồng (hợp đồng chỉ nêu `text_eval_manifest`, `result_path`). NOTES (g) đã ghi đây là "tệp phụ". Là tệp ngoài hợp đồng được ghi ra đĩa, nên báo Orchestrator xem có cần khai báo hay giữ nguyên. Không phải lỗi sản phẩm. | NOTES (g); `configs.toml` `environment_name`. | thấp |
| F3-2 | Địa chỉ `in_process` so với tên hàm | Hợp đồng: `address: "read_run_manifest"`, `"read_text_eval_manifest"`, `"score_run"`; code đặt hàm tên là **khóa endpoint** (`read_run`, `read_manifest`, `score_in_process`). Theo test `test_router_method_name_is_the_endpoint_key` đó là quy ước đã chốt từ B-001; nhưng hợp đồng nói "address là tên hàm". Chỉ lệch chữ, hành vi đúng. | `api_contract.yaml:83,724-725,747-748,773-774` so với `routers.py`. | thông tin (quyết định hợp đồng, không phải bench) |
| F3-3 | Chú thích phiên bản cũ | `workflows/*/configs.toml` dòng 1 (run_replay, score_run, summarize_runs, validate_dataset) ghi "data_schema.yaml 1.1.0"; `README_dev.md:33` ghi "hợp đồng 1.2.0"; `score_run/configs.toml:41` "1.2.0". Hình dạng kiểu thật đã khớp 2.3.0 (xem trên) nên chỉ là chữ cũ. | `git grep` mẫu phiên bản. | thấp (chỉ chữ) |
| F3-4 | `configs/bench.toml` `[cli_exit_codes]` | Có thêm nhãn 409, 424, 503, 401 mà bench không bao giờ trả (hợp đồng bench chỉ có 200/400/404/422/502/500). Có chủ ý "giống bảng của engine" (dòng chú thích). Không ảnh hưởng. | `api_contract.yaml:669-794`. | thông tin |
| F3-5 | `tests/models/test_installed_packs.py:20` | Test (bỏ qua mặc định) cứng 4 gói v1 (`PACK_IDS = [vad-silero, asr-vi-zipformer, asr-en-parakeet, mt-envit5]`), trong khi gói đang giao là 7 gói (thêm ru và opus-mt). Không kiểm gói mới. Là khoảng trống bao phủ, **không phải mã chết**, nên không đề nghị xóa. | `LT_PACKS_DIR` mặc định bỏ qua; gói ở `E:\LiveTranslate_models\packs_v4\` có 7 zip. | thấp |

Không phát hiện mâu thuẫn nào là lỗi sản phẩm thật. **Không có điểm giao tiếp hay trường nào có trong code mà thiếu trong hợp đồng, và ngược lại.**

---

## 4. Mã chết và test cũ

Phương pháp (hai kiểm độc lập cho từng kết luận):
- **(a) Tham chiếu:** `git grep` theo tên mô-đun, tên tệp và tên ký hiệu trên toàn bộ kho (không chỉ `bench/`), gồm `configs.toml`, `pytest.ini`, spec PyInstaller, chuỗi nhập động; và quét AST các ký hiệu cấp module chỉ xuất hiện đúng tại dòng định nghĩa (`unused_symbols.py`).
- **(b) Đạt tới từ điểm vào:** duyệt đồ thị import từ `main.py` (kể cả import lười), `reachability.py`; và chạy cả bộ test (mục 0).

Kết quả:
- **Mô-đun nguồn "không đạt tới từ Main bằng import":** chỉ `comet/download_model.py`, `comet/score_comet.py`, `workflows/build_pack/convert_ct2.py` và các `__init__.py` rỗng. Cả ba đều là điểm vào tiến trình con hoặc công cụ chạy tay có tham chiếu cấu hình/tài liệu: `score_comet.py` ở bảng `[comet] script` của `score_run/configs.toml:23` và `score_text_eval/configs.toml:17`; `convert_ct2.py` ở `build_pack/configs.toml:12` (`converter_module`); `download_model.py` ở `README_dev.md:20`. **Không phải mã chết.**
- **Test:** mọi `*_support.py`, `fakes/*.py`, `contract_types.py`, `conftest.py` đều được tệp test khác nhập (không mồ côi). Không có tệp test nào ngoài mẫu `test_*.py` của pytest. Test bị bỏ qua đều là cờ có chủ ý (mục 0).
- **Khóa cấu hình không ai đọc:** `config_keys.py` → 0 khóa mồ côi (hai khóa `thresholds.wer_percent_by_language.vi/en` được đọc bằng khóa theo ngôn ngữ, là dữ liệu).
- **Ký hiệu cấp module chỉ định nghĩa, không dùng:** 9 kết quả; 8 là hợp lệ (`_Parser.error` do argparse gọi; `SentencePieceShim.get_vocab/convert_ids_to_tokens` do thư viện chuyển đổi gọi theo kiểu duck-typing; `*_KEYS` ở `run_replay/entities.py:25-26`, `score_text_eval/entities.py:13`, `validate_dataset/routers.py:14` chỉ để test hợp đồng đối chiếu, test dùng chúng). Một thật sự thừa: `CONVERT_NONE` (xem bảng).
- **`bench/orders/*.json`:** cả 8 tệp đều được `.plans`, `.reviews`, `results/bench`, `packaging` nhắc tới như đơn dựng gói đang dùng hoặc để truy vết (`b012_make_orders.py`, `packaging/smoke_installer.py`, `packaging/tests/test_installer_logic.py`, `roadmap_v4.md`); gói tương ứng có ở `E:\LiveTranslate_models\packs*`. Đơn `asr-en-parakeet-2.0.0.json` dựng gói Parakeet Unified bị loại ở S5-A nhưng vẫn là nguồn gốc của zip `packs_v4\asr-en-parakeet-2.0.0.zip` và được `p006_plan` nêu tên: **giữ**.
- **Phụ thuộc (`requirements*.txt`):** không phân tích để xóa (wave này cấm đổi phụ thuộc); chỉ ghi nhận không có thư viện ghim nào hoàn toàn không dùng ở mức import trực tiếp (phần còn lại là phụ thuộc bắc cầu của torch/transformers/jiwer/sacrebleu/playwright).
- **Rác cây làm việc:** `bench/__pycache__`, `*/__pycache__`, `.venv`, `comet/.venv` không bị git theo dõi (cây sạch), nên không đủ điều kiện xóa.

### Bảng ứng viên xóa

Điều kiện chung: chỉ tệp đã theo dõi (`git ls-files --error-unmatch`). Cột "Hai kiểm" ghi (a) và (b).

| # | Tệp / ký hiệu | Vì sao nghi không dùng | (a) Tham chiếu toàn kho | (b) Đạt tới / chạy thử | Rủi ro | Kết luận |
|---|---|---|---|---|---|---|
| D1 | `bench/workflows/build_pack/services.py:126` hằng `CONVERT_NONE = "none"` (không phải cả tệp) | Định nghĩa nhưng không ai dùng; chỉ `CONVERT_CT2_FROM_HF` dùng (`:202`, `:273`). Giá trị `"none"` được kiểm ở chỗ khác bằng so với `CONVERT_CT2_FROM_HF` và enum trong `configs.toml`. | `git grep -n CONVERT_NONE` toàn kho: **1 kết quả** (chính dòng định nghĩa); không có ở `.plans`, `results`, `packaging`, test. Không có `import *`, `getattr`/`globals()` trên module này. | Quét AST (`unused_symbols.py`): chỉ xuất hiện tại dòng định nghĩa ở cả src lẫn tests. Chưa chạy thử đổi tên: Phase 1 không sửa mã (sẽ chạy `contract`+`build_pack` sau khi xóa ở Phase 2, nếu được duyệt). | thấp | **Đề xuất xóa một dòng nếu Orchestrator duyệt** (ngoài tinh thần "xóa tệp", nên cần duyệt riêng); nếu không, giữ. |
| D2 | `bench/orders/asr-en-parakeet-2.0.0.json` | Dựng gói Parakeet Unified đã bị loại ở S5-A (CLAUDE.md §7). | Được dẫn ở `.plans/bench/session012_plan.md`, `session013_plan.md`, `.plans/packaging/p006_plan.md`, `.plans/roadmap_v4.md`, `results/bench/b012_make_orders.py`, `results/bench/b012_build.json`, `.reviews/audits/bench/audit_bench_b012.md`; zip `packs_v4\asr-en-parakeet-2.0.0.zip` còn tồn tại. | Không import; dùng bằng tay qua `bench build-pack --input`. Không tệp mã nào đọc nó theo tên. | thấp-vừa | **keep — unsure**: là bản ghi nguồn gốc của một gói đã giao/dựng; không xóa. |
| D3 | `bench/tests/models/test_installed_packs.py` | Cứng 4 gói v1, bỏ qua mặc định, không bao phủ 7 gói đang giao (F3-5). | Nêu ở `README_dev.md:41`, `bench/pytest.ini` (cờ `models`), `tests/conftest.py:16`. | Test đang chạy được khi có `LT_PACKS_DIR`; không chạy mặc định. Chưa chạy với gói thật trong wave này (máy bận). | vừa | **keep — unsure**: cũ nhưng còn đúng cho 4 gói v1, và còn là cổng kiểm hash. Nên cập nhật ở phiên sau, không xóa. |
| D4 | 3 hằng `*_KEYS` (`run_replay/entities.py:25-26`, `score_text_eval/entities.py:13`, `validate_dataset/routers.py:14`) | Chỉ test hợp đồng dùng. | `git grep`: dùng ở `tests/contract/*`. | Xóa sẽ làm đỏ test hợp đồng. | vừa | **keep** (cố ý làm điểm đối chiếu hợp đồng). |

**Tổng kết mục 4:** không có tệp nào được đề xuất xóa. Duy nhất D1 là ứng viên mức dòng; D2-D4 đều "keep". Nếu Orchestrator muốn dọn tối thiểu, hàng được duyệt chỉ cần là D1.

---

## 5. Việc nằm ngoài lane (không làm, chỉ báo)

- CLAUDE.md §7 ghi "bench `contract`+`build_pack` 222 passed ×3 (17/11, B-014)": số thật hôm nay 228 (mục 0). Cập nhật dòng này là việc của Orchestrator.
- Hợp đồng (F3-2): `address` của điểm `in_process` là tên hàm khác tên hàm trong code. Nếu muốn hết lệch, đổi `address` về khóa endpoint ở hợp đồng (thay đổi `.contracts`, ngoài quyền của lane).

## 6. Dừng tại đây

Phase 1 xong. Chưa xóa, chưa sửa tệp nào ngoài `results/cleanup/c004_*`. Chờ Orchestrator trả lại danh sách hàng được duyệt (D1?) và quyết định cho F2-1, F2-5, F1-x (nếu muốn). Sau đó, Phase 2: xóa đúng hàng duyệt, sửa văn bản checkpoint mức 2 (F2-2, F2-3, F2-4, F2-6..F2-9), chạy lại test, đối chiếu **228** (contract+build_pack) và **861 passed + 11 skipped** (toàn bộ) trừ test đã xóa, viết `c004_report.md`.
