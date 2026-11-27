# bench — hướng dẫn phát triển

Layer bench của Live Translate: công cụ chạy riêng, **không vào bộ cài**. Workflow hiện có: `run_text_eval` (B-008, `text-eval`, dịch tệp câu thử) và `score_text_eval` (B-009, `text-score`, chấm điểm lần chạy đó), `build_pack` (B-001, tạo gói ngôn ngữ dạng zip), `validate_dataset` và `run_replay` (B-002), `score_run` và `summarize_runs` (B-003, chấm điểm và so sánh các lần chạy). B-004 thêm lệnh `run-ui` (độ trễ tới lúc giao diện vẽ). `score_longform` (B-015, lệnh `longform-score`) chấm một lần chạy phát lại bài nói dài (hình dạng đơn và kết quả: kiểu `longform_score_order` và `longform_score` trong hợp đồng; giá trị nội bộ ở `workflows/score_longform/configs.toml`; test `tests/score_longform/`, `tests/contract/test_b015_contract.py`).

## Dựng venv (Python 3.11)

```
py -3.11 -m venv bench\.venv
py -3.11 -m pip --python bench\.venv\Scripts\python.exe install -r bench\requirements.txt
py -3.11 -m pip --python bench\.venv\Scripts\python.exe install -r bench\requirements-dev.txt
```

Máy có Avast/AVG chặn TLS: làm như `scripts/survey/README_survey.md` (đặt `SSL_CERT_FILE` và `PIP_CERT` trỏ tới tệp chứng chỉ tạo từ kho của Windows). Không dùng `--trusted-host`.

**COMET có venv riêng** (`bench\comet\.venv`; `unbabel-comet` cần numpy 1.26 và transformers 4.57, xung đột với ghim ở trên; không đổi ghim của B-001):

```
py -3.11 -m venv bench\comet\.venv
py -3.11 -m pip --python bench\comet\.venv\Scripts\python.exe install -r bench\comet\requirements.txt
bench\comet\.venv\Scripts\python bench\comet\download_model.py E:\LiveTranslate_models\comet
```

Lệnh cuối tải một lần `Unbabel/wmt22-comet-da` và các tệp tách từ của `xlm-roberta-large` về ngoài kho (khoảng 2,2 GB) và in commit đã tải; đường dẫn đặt ở `configs/bench.toml` (`comet_model_dir`, `comet_python`). Máy có diệt virus chặn TLS: làm như đoạn trên (đặt `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE`). COMET chỉ chạy CPU, offline, trong tiến trình con (`comet/score_comet.py`).

`torch` và `transformers` (venv `bench\.venv`) chỉ để chuyển đổi mô hình sang CTranslate2 trong **tiến trình con** (`workflows/build_pack/convert_ct2.py`); `bench/main.py` và các workflow không nhập chúng.

## Chạy test

```
bench\.venv\Scripts\python -m pytest bench\tests -q
```

- Mặc định chạy: test đơn vị, `tests/contract/` (đối chiếu hợp đồng 2.8.0), `tests/main/` (Main qua tiến trình con), và `tests/engine/` (cờ `engine`: dựng gói giả rồi cho **engine thật** nhập bằng `engine\.venv\Scripts\python engine\main.py --mode cli import-pack`; cần `engine\.venv`).
- `tests/engine/test_engine_run_replay.py` (cờ `engine`): nhập gói `vad-silero` thật bằng engine thật vào `data_root` của một lần chạy. Thư mục zip lấy từ `LT_PACK_ARCHIVES_DIR`, mặc định `E:\LiveTranslate_models\packs`; không có thì bỏ qua. (Không dùng `LT_PACKS_DIR`: biến đó là thư mục gói **đã cài** của cờ `models`.)
- Cờ `e2e` (bỏ qua mặc định, để bật tay sau E-006): `LT_E2E=1`, `LT_PACK_ARCHIVES_DIR`, `LT_MODELS_DIR`; chạy `bench run` thật với ba tệp `test_wavs` của Zipformer.
- Cờ `comet` (bỏ qua mặc định): chấm ba câu bằng COMET thật. Bật: `set LT_COMET_DIR=E:\LiveTranslate_models\comet` rồi `bench\.venv\Scripts\python -m pytest bench\tests\score_run\test_sr_adapters.py -m comet -q -s`.
- Cờ `models` (bỏ qua mặc định): kiểm hash từng tệp của bốn gói đã nhập và dịch thử ba câu mỗi chiều bằng `mt-envit5`. Bật:

```
set LT_PACKS_DIR=<data-root>\packs
bench\.venv\Scripts\python -m pytest bench\tests\models -q -s
```

Biến môi trường `LT_*` mà test bench đọc (không đổi tên biến nào):

| Biến | Nghĩa | Test dùng |
|---|---|---|
| `LT_PACKS_DIR` | Thư mục gói **đã cài** (`<data-root>\packs`, mỗi gói một thư mục con đã giải nén). Khác với biến cùng tên của engine (`translate_text`), nơi nó là thư mục chứa các **zip** | cờ `models`: `tests/models/test_installed_packs.py` (`tests/conftest.py` và chính tệp test bỏ qua với lý do "đặt LT_PACKS_DIR" khi thiếu biến hoặc thư mục không tồn tại; thư mục có thật mà rỗng thì `test_packs_dir_has_at_least_one_pack` đỏ) |
| `LT_PACK_ARCHIVES_DIR` | Thư mục chứa các **zip** gói của B-001 (mặc định `E:\LiveTranslate_models\packs`) | cờ `engine`: `tests/engine/test_engine_run_replay.py`; cờ `e2e`: `tests/e2e/test_e2e_replay.py` |
| `LT_MODELS_DIR` | Thư mục mô hình của S-001 (`test_wavs` của Zipformer) | cờ `e2e`: `tests/e2e/test_e2e_replay.py` |
| `LT_E2E` | `1` để bật test `e2e` (cần engine `replay` thật, E-006) | `tests/conftest.py` |
| `LT_COMET_DIR` | Thư mục có `wmt22-comet-da\` và `xlm-roberta-large\` | cờ `comet`: `tests/score_run/test_sr_adapters.py` |
| `LT_BENCH_BROWSER_TEST` | `1` để bật test mở **Edge thật** bằng Playwright (một trang tĩnh do test dựng trên 127.0.0.1, không cần engine) | cờ `browser`: `tests/run_replay/test_rr_browser.py` |

## Lệnh `build-pack`

```
bench\.venv\Scripts\python bench\main.py build-pack --input bench\orders\<pack_id>.json
```

Đầu vào là tệp JSON đúng 17 trường của `pack_build_order` (không thêm, không bớt). Kết quả là **một dòng JSON** ra stdout: `pack_archive` (5 trường) với mã thoát 0, hoặc `error_body` với mã thoát theo `configs/bench.toml` (400 → 2, 404 → 3, 500 → 1). Thông báo cho người đọc ra stderr.

Đường dẫn `license.license_text_file` và `glossary_source_file` là tuyệt đối hoặc tương đối so với `source_dir`. `output_dir` được tạo nếu chưa có; zip ghi đè zip cùng tên.

## Bố cục gói

Zip có đúng một thư mục gốc `<pack_id>-<version>/`; tên mục dùng `/`, không có mục thư mục, sắp theo tên, thời điểm mục cố định (hai lần dựng cho cùng sha256). Trong đó chỉ có: tệp bắt buộc theo `shared_values.pack_file_layouts` của hợp đồng, một tệp giấy phép (giữ tên gốc), `glossary.json` (nếu có) và `manifest.json`.

| `engine_type` | Tệp bắt buộc (đổi tên từ nguồn) | Chọn tệp nguồn |
|---|---|---|
| `silero_vad` | `silero_vad.onnx` | đúng một `*.onnx` |
| `sherpa_offline_transducer`, `sherpa_streaming` | `encoder.onnx`, `decoder.onnx`, `joiner.onnx`, `tokens.txt` | mỗi vai `<vai>*.onnx`; một ứng viên thì dùng; hai (một `.int8.`, một không) thì chọn theo `quantization` |
| `ct2_seq2seq` | `model.bin`, `config.json`, `source.spm`, `target.spm`, `ct2_options.json` (+ `shared_vocabulary.*` đi kèm) | thư mục CTranslate2 (chuyển từ bản Hugging Face khi `convert_from='ctranslate2_from_hf'`, hoặc chính `source_dir` khi `'none'`); `ct2_options.json` phải có sẵn trong `source_dir` |

Bảng vai → mẫu tên nằm ở `workflows/build_pack/configs.toml`, không ở mã.

**Hai đường chuyển đổi (`convert_from = ctranslate2_from_hf`, D-2).** `convert_ct2.py` đọc `model_type` trong `config.json` của nguồn: `marian` (OPUS-MT) dùng bộ chuyển Marian chuẩn của CTranslate2, từ vựng lấy từ `vocab.json` của mô hình (từ vựng chung, `source.spm`/`target.spm` là hai SentencePiece khác nhau); loại khác (T5/envit5) giữ đường cũ với shim dựng từ một tệp SentencePiece (`spiece.model`). Đơn lệnh không đổi; `source_dir` của Marian vẫn cần `source.spm`, `target.spm` và `ct2_options.json` (nguồn Hugging Face không có tệp cuối, tự thêm vào bản sao nguồn).

## Thêm một gói mới

1. Có sẵn `engine_type` trong `configs.toml`: chỉ cần tệp lệnh `bench/orders/<pack_id>.json` (17 trường) trỏ tới thư mục mô hình nguồn và văn bản giấy phép; chạy `build-pack`. Không sửa mã.
2. Gói dịch `ct2_seq2seq`: đặt `ct2_options.json` (đúng hình dạng `ct2_options` của hợp đồng: `source_prefix_template`, `strip_output_prefix_templates`; chỗ thay `{source_lang}`, `{target_lang}`) **cạnh** thư mục nguồn mô hình; tệp này là dữ liệu vận hành do dự án tạo, không phải của nhà phát hành. Với envit5 đã đặt ở `E:\LiveTranslate_models\envit5_translation_hf\ct2_options.json`.
3. `engine_type` mới: thay đổi mở rộng hợp đồng (`shared_values.pack_file_layouts`), do Orchestrator làm; sau đó thêm bảng `[engine_types.<tên>]` vào `configs.toml` và `bench/configs/shared_values.toml`.
4. Không dùng bộ thuật ngữ của bộ dữ liệu thử D-1 làm thuật ngữ mặc định của gói (rò dữ liệu kiểm tra).

## Bốn gói tạm hiện có (B-001, phiên bản 1.0.0; các tệp lệnh gói v4/v5 khác nằm cùng thư mục `orders/`)

Zip nằm ngoài kho ở `E:\LiveTranslate_models\packs\` (không vào git):

| Gói | Tệp lệnh | Zip |
|---|---|---|
| Lọc tiếng nói Silero | `orders/vad-silero.json` | `vad-silero-1.0.0.zip` |
| Nhận dạng tiếng Việt Zipformer | `orders/asr-vi-zipformer.json` | `asr-vi-zipformer-1.0.0.zip` |
| Nhận dạng tiếng Anh Parakeet | `orders/asr-en-parakeet.json` | `asr-en-parakeet-1.0.0.zip` |
| Dịch Anh↔Việt envit5 (CTranslate2 int8) | `orders/mt-envit5.json` | `mt-envit5-1.0.0.zip` |

Nhập vào engine để dùng: `engine\.venv\Scripts\python engine\main.py --mode cli --data-root <thư mục> import-pack --archive_path <zip>`.

## Lệnh `validate-dataset`

```
bench\.venv\Scripts\python bench\main.py validate-dataset --input <tệp.json>
```

`<tệp.json>` là `{"dataset_dir": "<thư mục bộ dữ liệu>"}`. Một dòng JSON ra stdout: `dataset_report` (mã thoát 0, kể cả khi `ok` là `false`), hoặc `error_body` (400 → 2; 404 → 3: thư mục hoặc `dataset_manifest.json` không có). Chỉ đọc, không sửa tệp nào. `ok` là `true` khi không có vấn đề mã `E_`.

| Mã | Ý nghĩa |
|---|---|
| `E_MANIFEST_SHAPE` | manifest hoặc một đoạn sai khóa/kiểu/enum, hoặc không phải JSON UTF-8 (manifest sai cấp ngoài thì dừng ngay) |
| `E_ID_FORMAT` | `dataset_id`, `clip_id`, `speaker_id` không theo `formats.id` (a-z, 0-9, `.`, `_`, `-`; 1-64 ký tự) |
| `E_DUPLICATE_CLIP_ID` | `clip_id` trùng |
| `E_LANGUAGE_FORMAT` | `language` hoặc `translation_target_lang` không phải hai chữ cái thường |
| `E_CONSENT_MISSING` | `consent_ref` rỗng |
| `E_AUDIO_PATH` / `E_AUDIO_MISSING` / `E_AUDIO_FORMAT` | `audio_file` không tương đối hoặc có `..` / không có tệp / không phải WAV PCM 16 bit một kênh (tần số bất kỳ) |
| `E_DURATION_MISMATCH` | độ dài thật lệch `duration_ms` quá 50 ms |
| `E_SILENCE_HAS_REFERENCE` | đoạn `expect_silence` mà có đáp án |
| `E_REFERENCE_MISSING` | đoạn không im lặng của bộ có chấm điểm mà `reference_text` null |
| `E_TRANSLATION_LANG` | có `reference_translation` mà ngôn ngữ đích null hoặc bằng `language` |
| `E_SILENCE_FLAG` | bộ `silence_noise` có đoạn không `expect_silence` |
| `W_NO_TERMS` | đoạn của bộ `terminology` không có thuật ngữ |
| `W_SPEAKER_IN_BOTH_SPLITS` | một người nói có đoạn ở cả `selection` và `test` (cảnh báo: bộ D-1a một người nói chia theo câu) |
| `W_SPLIT_NONE` | đoạn `split='none'` trong bộ cần chia (`scripted_speech`, `terminology`, `mic_variants`) |

Danh sách mã nằm ở `workflows/validate_dataset/configs.toml`. `speaker_count` không tính `speaker_id` là `none` (đoạn nhiễu của công cụ thu).

## Lệnh `run`

```
bench\.venv\Scripts\python bench\main.py run --input <tệp.json>
```

`<tệp.json>` là `replay_order` (10 trường). Với mỗi trong `repeat_count` lần lặp: dựng `engine_data_root\<run_id>` mới, nhập các gói bằng `engine --mode cli --data-root <d> import-pack`, ghép các đoạn thành một WAV 16 kHz trong thư mục tạm (1000 ms im lặng đầu, mỗi đoạn tiếp 2000 ms im lặng), chạy `engine --mode cli --data-root <d> replay --input <file_session_request>` với `tuning` tường minh, lấy mẫu CPU/RSS của cả cây tiến trình engine mỗi giây, chép nhật ký phiên, ghi `out_dir\<run_id>\{run_manifest.json, log_events.jsonl, resource_samples.jsonl}`. WAV ghép bị xóa sau mỗi lần chạy, kể cả khi lỗi. Kết quả: một dòng JSON `list[run_manifest]` (mã thoát 0) hoặc `error_body` (400 → 2, 404 → 3, 422 `ERR_DATASET_INVALID` → 5, 502 `ERR_ENGINE_FAILED` → 7). Lần lặp lỗi: các lần đã xong còn nguyên trên đĩa.

- `engine_executable` (lệnh chạy engine) ở `configs/bench.toml`, tương đối so với gốc kho; `--mode cli` do Services thêm.
- `cpu_core_limit` là **giả lập**: bench đặt `cpu_affinity` của tiến trình engine (và tiến trình con) vào N CPU logic đầu theo chỉ số, ghi `giả lập N nhân` ra stderr và vào `run_manifest.cpu_core_limit`. Trên CPU lai P/E không chọn được loại nhân. Mọi số đo có giới hạn nhân phải ghi rõ là giả lập.
- `cpu_percent` trong `resource_samples.jsonl` là phần trăm **của máy được đo**: tổng CPU của cây tiến trình engine chia cho `cpu_core_limit` khi có giới hạn (máy giả lập N nhân), ngược lại chia cho số CPU logic. Sửa theo audit B-002: chia cho số CPU logic dù có giới hạn thì thấp hơn thật (2 nhân chạy kín chỉ hiện ~17% trên máy 12 luồng) và so với ngưỡng "CPU p95" của Bảng 7.2 (phần trăm của máy mục tiêu) sẽ quá lạc quan.
- Không có lượt khởi động: mọi lần lặp đều được ghi. Muốn bỏ lượt đầu (tài liệu 03 Bảng 3.2), đặt `repeat_count` thừa một và loại `repeat_index = 0` khi tổng hợp.
- `engine_version` lấy từ `detail` dạng `engine_version=<x>` của sự kiện `session_start` trong nhật ký; không có thì `"unknown"` kèm cảnh báo stderr.
- Đoạn chọn bằng `clip_ids` chạy đúng thứ tự đã liệt kê; `clip_ids` rỗng là mọi đoạn theo thứ tự manifest.
- `read_run_manifest` (in-process, cho `score_run`): `routers.RunReplayRouter.read_run({"run_dir": ...})`; thiếu `run_manifest.json` → 404, sai hình dạng → `ValueError`.
- Engine giả `tests/run_replay/fakes/fake_engine.py` là dụng cụ test, không bao giờ được Main chọn; âm thanh `synthetic_*` trong test chỉ để kiểm mã, không phải giọng nói.

## Lệnh `run-ui` (B-004: độ trễ tới lúc giao diện vẽ)

```
bench\.venv\Scripts\python bench\main.py run-ui --input <tệp.json>
```

Cùng input `replay_order` và cùng trình tự với `run` (Services dùng chung, chỉ khác bước chạy engine và mở giao diện). Khác ở chỗ: gọi `engine --mode cli --data-root <d> replay-web --input <web_replay_order> --ready-file <đường dẫn>` rồi mở giao diện chỉ phụ đề bằng **Edge có sẵn** qua Playwright (`channel="msedge"`, không cửa sổ, 1280×720, mỗi lần chạy một trình duyệt và một context mới). Ghi `run_manifest.ui_client_id` (client_id của đúng giao diện đó) và `run_manifest.ui_browser` (ví dụ `msedge 130.0.2849.80 headless pinned=7`).

- **Yêu cầu:** Edge cài sẵn; thư viện `playwright` (ghim ở `requirements.txt`; **không** chạy `playwright install`, bench không tải trình duyệt); `ui\dist` đã build; engine venv.
- **Tệp sẵn sàng chứa token.** Nó nằm trong một thư mục tạm riêng (`lt-bench-ready-*`, ngoài thư mục lần chạy), bị xóa ngay sau khi đọc (cả khi sai) và thư mục bị xóa sau mỗi lần chạy. Bench không ghi URL, token hay `ui_url` vào thư mục lần chạy, `details` hay stderr; stderr của engine khi lỗi được in lại với mọi `token=<giá trị>` đổi thành `token=<redacted>`. Lỗi của Playwright chỉ ghi tên lớp lỗi (`browser: <tên lớp>`), vì thông điệp của nó có thể chứa URL.
- **Trang mở bằng `&view=subtitles_only`** và bench không bấm gì trên trang, không đọc DOM: số đo chỉ lấy từ nhật ký engine.
- **Nhật ký:** lượt hỏi giờ của giao diện đến **trước** phiên nên `clock_offset_estimated` (`session_id = null`) nằm ở nhật ký tiến trình của engine, không ở nhật ký phiên. `run-ui` chép **mọi** `<data-root>\logs\engine-*.jsonl` vào thư mục lần chạy, **giữ nguyên tên tệp**, cạnh `log_events.jsonl`. `ui_client_id` lấy từ `client_id` của `clock_offset_estimated` và `ui_rendered` trong cả hai nhật ký; phải đúng một giá trị, không thì 502 `ui: <n> client_id` và thư mục lần chạy bị xóa.
- **Ghim nhân:** có `cpu_core_limit` thì ghim cả cây tiến trình trình duyệt (`msedge.exe`, `chrome.exe`, `chromium`, `headless_shell` sinh sau lúc mở) vào đúng tập nhân của engine, lặp trong `affinity_settle_ms` và mỗi lần lấy mẫu. `ui_browser` ghi thêm ` pinned=<n>` (n = số tiến trình đã ghim được) hoặc ` unpinned` (kèm một dòng stderr "giả lập một phần"; lần chạy không hỏng). Mẫu CPU/RSS chỉ là của cây engine, **không** tính trình duyệt dù trình duyệt dùng chung các nhân đó.
- **Lỗi (502 `ERR_ENGINE_FAILED`):** `ui: ready_timeout` / `ui: ready_file_invalid` / `ui: engine_exited <mã>` (không có tệp sẵn sàng đúng; bench giết cây engine), `ui: ERR_NOT_READY` (engine không thấy giao diện nào trong `ui_wait_ms`), `ui: <n> client_id`, `browser: <tên lớp lỗi>` (không mở được trình duyệt hay trang). Hết hạn tổng = độ dài dòng ghép × `timeout_factor` + `timeout_margin_s` + `ui_wait_ms`. Trình duyệt luôn đóng **sau** khi engine đã thoát hoặc bị giết, trong `finally`.
- **Giá trị** ở `workflows/run_replay/configs.toml`, bảng `[web]`: `ui_wait_ms = 60000` (lần đầu mở Edge có thể chậm), `ui_linger_ms = 3000` (giữ máy chủ thêm để `render_ack` cuối tới), `ready_timeout_s = 60`, `ready_poll_ms = 50`, kênh, `headless`, cỡ khung.
- **Giới hạn của trình duyệt không cửa sổ:** mốc `ui_rendered` là lúc **giao diện báo đã vẽ xong** khung hình chứa bản tin (`render_ack`), không phải lúc ảnh rời màn hình thật: độ trễ tới mắt người còn cộng thêm vòng quét của màn hình. Edge `headless` không có cửa sổ để che hay thu nhỏ; bench không thao tác gì trên trang.
- **Manifest cũ:** `run_manifest.json` của các lần chạy **trước 1.2.0** thiếu hai khóa mới nên bị `read_run` và `summarize` từ chối (422 hoặc `ValueError`). Chạy lại các lần chạy đó.
- **Kiểm chức năng, không phải số đo chính thức:** chạy khi máy không yên (nhiều phiên cùng chạy) chỉ để xem chuỗi chạy được và mốc giao diện chậm hơn mốc engine bao nhiêu.

### Bảng U — độ trễ theo mốc giao diện (do `score_run` tính khi `ui_client_id` khác null)

Tất cả theo đồng hồ hệ thống của engine (`wall_ms`):

- `t_ref(câu) = wall_ms(final_emitted) − value_ms(final_emitted)` (lúc dứt câu); `t_start(câu) = wall_ms(partial_emitted, count = 1) − value_ms(của nó)`.
- `render(seq)` = nhỏ nhất của `peer_wall_ms − clock_offset_ms` trên các `ui_rendered` của `ui_client_id` (cùng phiên) có `count ≥ seq`: **xác nhận dồn**, một `ui_rendered` với `count = N` phủ mọi bản tin `seq ≤ N`. **Dấu:** `clock_offset_ms` là giao diện trừ engine, nên đổi về đồng hồ engine bằng `peer_wall_ms − clock_offset_ms`. Độ lệch là của `clock_offset_estimated` gần nhất của cùng `client_id` ghi trước đó (chưa có lượt nào trước thì dùng lượt đầu tiên của client; không có lượt nào thì 422 `clock_offset`). Hai nhật ký (phiên và tiến trình) được gộp theo `wall_ms`.
- Bản tin không có `ui_rendered` nào phủ thì bỏ khỏi mẫu; quá `max_unacked_ratio` (0,02) số phép đo cần (tính theo bộ ba chữ đầu tiên / chốt câu / bản dịch của mỗi câu) thì 422 `unacked <n>/<m>`, dưới ngưỡng thì một dòng stderr.
- `render(seq) − wall_ms(message_sent)` âm quá `clock_tolerance_ms` (20) nghĩa là đồng hồ lệch hay ghép sai: 422 `clock seq <n>`.
- `translate_only_ms`, RTF và `finalize_decode_ms` luôn theo mốc trong engine.

## Lệnh `summarize` (B-003: `score_run` + `summarize_runs`)

```
bench\.venv\Scripts\python bench\main.py summarize --input <tệp.json>
```

`<tệp.json>` là `summary_order` (5 trường): `run_dirs` (thư mục lần chạy của các cấu hình cần xem), `dataset_dir`, `baseline_run_dirs` (rỗng = không so sánh; mọi thư mục nền cùng một `label`), `bootstrap_rounds` (>= 1000, nhỏ hơn thì 400), `output_dir`. Một dòng JSON ra stdout: `findings_report` (`report_path`, `comparison_count`, `suggestions`) với mã thoát 0, hoặc `error_body` (400 → 2, 404 → 3, 422 → 5). Báo cáo là `output_dir\findings_<yyyymmddThhmmss>.md` (UTC), không bao giờ ghi đè báo cáo có sẵn. Bench chỉ đọc thư mục lần chạy; chỉ ghi báo cáo. Mỗi lần chạy nạp COMET một lần (khoảng 25 giây trên máy phát triển).

`score_run` (in-process, `called_by: summarize_runs`) chấm một lần chạy (`run_dir` + `dataset_dir`) và trả `run_score`; chỉ lấy `run_manifest` qua `read_run_manifest` của `run_replay`. Cần nhật ký có chữ (`bench run` luôn bật `log_text`), không thì 422.

### Ý nghĩa các đại lượng

| Đại lượng | Cách tính | Nguồn |
|---|---|---|
| Tỷ lệ lỗi từ / ký tự | Chuẩn hóa chữ (NFC, viết thường, thống nhất dấu thanh `oa/oe/uy` về kiểu mới, số → chữ theo `workflows/score_run/number_words/<ngôn ngữ>.toml`, bỏ dấu câu trừ dấu nháy trong từ) áp như nhau cho đáp án và kết quả nhận dạng; jiwer; **tổng lỗi chia tổng từ của cả bộ**, không trung bình câu. Tiếng Việt mỗi tiếng một đơn vị | nhật ký (`final_emitted.text`) |
| Gán câu vào đoạn | Câu chốt thuộc đoạn khi `start <= stream_ms <= end + gap_assign_ms` (1000 ms); câu ngoài mọi đoạn bị bỏ khỏi chất lượng từng đoạn và **đếm vào `run_score.unassigned_segments`** (số `final_emitted` không quy được; báo cáo cảnh báo khi khác 0, lấy giá trị lớn nhất của các lần lặp) | `clip_offsets` của `run_manifest` |
| chrF++, COMET | Trên **bản dịch của chuỗi xử lý**, so với `reference_translation`. Đoạn không có đáp án dịch, hoặc hướng chỉ phụ đề, thì `null`. Điểm dịch trên chữ đúng là việc của S-002. chrF++ trong `run_score` là điểm câu; báo cáo dùng trung bình điểm câu | `translate_done.text` |
| Thuật ngữ | Đúng khi bản dịch (NFC, casefold) chứa một cách dịch chấp nhận được | `term_reference` |
| Phụ đề tự sinh | Số câu có chữ khác rỗng rơi vào đoạn; ở đoạn `expect_silence`, khác 0 là lỗi | nhật ký |
| Chữ đầu tiên (`first_text_ms`) | **Mốc engine** (`ui_client_id = null`): `partial_emitted.value_ms` của lần cập nhật đầu (`count = 1`). **Mốc giao diện** (`bench run-ui`): `render(seq) − t_start`, `seq` là của `message_sent` đầu có `detail = source_partial` (không có thì `source_final`), `t_start = wall_ms − value_ms` của `partial_emitted` có `count = 1` (không có thì dùng `t_ref`) | nhật ký |
| Chốt câu (`finalize_ms`) | Mốc engine: `final_emitted.value_ms`. Mốc giao diện: `render(seq) − t_ref` với `seq` của `message_sent` `source_final`, `t_ref = wall_ms − value_ms` của `final_emitted` (lúc dứt câu) | nhật ký |
| Tới bản dịch (`translation_ms`) | Mốc engine: `mono_ms(message_sent bản dịch) − mono_ms(final_emitted) + final_emitted.value_ms`. Mốc giao diện: `render(seq) − t_ref` với `seq` của `message_sent` `translation` | nhật ký |
| Dịch một câu (`translate_only_ms`) | `translate_done.value_ms` | engine (luôn) |
| RTF nhận dạng | trung vị của `decode_ms / độ dài đoạn nói` (`final_emitted.detail`, `speech_end.value_ms`) | engine (luôn) |
| Giải mã chốt câu (`finalize_decode_ms`) | `decode_ms` trong `detail` của `final_emitted`. `detail` phải đúng `decode_ms=<x.y>` hoặc `decode_ms=<x.y>;lane=<n>` (hợp đồng 2.0.0; một chữ số lẻ; dạng không có `;lane=` là của nhật ký bản 1.0.0, vẫn đọc được); có mà sai dạng thì 422, không có `detail` thì không thêm mẫu. Báo cáo: "chờ VAD dứt câu ≈ trung vị chốt câu − trung vị giải mã" (**xấp xỉ**) | engine (luôn) |
| Phân vị | Trung vị thường; p95 theo **thứ hạng gần nhất** (phần tử thứ `ceil(0,95·n)`), không nội suy; n = 0 thì 0 và "không có mẫu" | |
| CPU p95, RAM đỉnh, RAM cuối | Từ `resource_samples.jsonl` (CPU theo máy được đo, xem trên) | bench lấy mẫu |
| Nhấp nháy | Tổng số từ chữ tạm bị xóa hoặc sửa chia tổng số từ câu chốt; số lần sửa trung bình mỗi câu có chữ tạm | nhật ký |
| Tốc độ đọc vượt | Tỷ lệ câu chốt có ký tự/giây vượt 17 (vi) hoặc 20 (en); chỉ để mô tả | nhật ký |

**Nguồn mốc độ trễ theo từng cấu hình:** "engine" khi mọi lần chạy có `run_manifest.ui_client_id = null` (`bench run`): đó **không** phải độ trễ tới màn hình. "giao diện" khi mọi lần chạy có `ui_client_id` (`bench run-ui`): tính tới lúc giao diện đã vẽ (bảng U bên dưới). Lẫn hai nguồn trong một cấu hình là 400 `runs mix latency sources`. Khi `ui_client_id = null`, sự kiện `ui_rendered` trong nhật ký bị bỏ qua.

### Cách đọc báo cáo

1. Đọc khối **Cảnh báo** đầu báo cáo trước: số người nói ("một người nói" nghĩa là kết luận chỉ chắc cho giọng đó), giả lập nhân (`cpu_core_limit`), nguồn mốc độ trễ ("engine" hay "giao diện" kèm `ui_browser`), cấu hình có câu chốt không quy được về đoạn nào, "mô phỏng" cho bộ thử khó (`ds-disfluent`, `ds-mispron`).
2. Bảng chất lượng, độ trễ, tài nguyên: mỗi ô là trung vị của các lần lặp; p95 của độ trễ tính trong từng lần rồi lấy trung vị các lần.
3. Mục **So với cấu hình nền**: hiệu số = cấu hình trừ nền; khoảng tin cậy 95% từ bootstrap ghép cặp (từ 1000 vòng, `seed` cố định) trên các đoạn chung, giữ số đoạn của từng người nói. **Khác thật** khi khoảng không chứa 0.
4. Mục **Ngưỡng Bảng 7.2 bị vượt**: để người quyết định bước 1-2 của quy tắc 7.1.
5. Mục **Đề xuất**: chỉ bước 3 (chỉ số chính: lỗi từ cho nhận dạng, COMET cho dịch; khâu tinh chỉnh dùng lỗi từ làm chốt chặn), 4 (độ trễ: chốt câu cho nhận dạng, thời gian dịch cho dịch, tới bản dịch cho tinh chỉnh; hòa dưới `tie_ms` = 20 ms) và 5 (bộ nhớ đỉnh thấp hơn; vẫn hòa thì giữ nền). Khâu xác định từ `session_start.detail` (`asr=`, `mt=`, `asr_threads=`, `mt_threads=`, `partials=`).

### Phép thử bật tay (chưa chạy: cần E-006 và dữ liệu D-1a)

Việc của Orchestrator hoặc chủ dự án khi chuẩn bị O-3. Với `ds-clean` phần `selection`, bốn gói (mỗi gói một cấu hình, `label` khác nhau, một cấu hình làm nền):

```
bench\.venv\Scripts\python bench\main.py run --input <replay_order_của_từng_cấu_hình>.json
bench\.venv\Scripts\python bench\main.py summarize --input <summary_order>.json
```

`replay_order`: `repeat_count = 4`, `clip_ids` là các đoạn `selection`, `pack_archives` là các zip của cấu hình đó, `tuning` tường minh. Bỏ thư mục `repeat_index = 0` (lần khởi động nguội) khi điền `run_dirs` và `baseline_run_dirs` của `summary_order`.

## Lệnh `longform-score` (B-015, v5 A0: chấm một lần chạy phát lại bài nói dài)

```
bench\.venv\Scripts\python bench\main.py longform-score --input <longform_score_order>.json
```

Dùng để đo cách engine chốt câu và đặt dấu câu trên bài nói dài, so với `answer_key.json` dựng sẵn cạnh bộ dữ liệu (hợp đồng 2.8.0; kiểu từ 2.4.0). Chấm các lần chạy do `bench run` tạo (cần `log_text` bật để có chữ chốt). Kết quả là một dòng JSON `list[longform_score]` (mã thoát 0) **và** tệp `<output_dir>/<run_id>/longform_score.json` (chấm lại cùng lần chạy thì ghi đè), hoặc `error_body` (400 → 2, 404 → 3, 422 `ERR_DATASET_INVALID` → 5). Không gọi mạng.

Đầu vào `longform_score_order` (đúng tám khóa; mọi đường dẫn tuyệt đối, mọi số nguyên dương):

```json
{
  "run_dirs": ["E:\LiveTranslate_work\out\v5dev-vi-r0-20261120t101500"],
  "dataset_dir": "E:\LiveTranslate_work\datasets\v5dev-vi-longform-v3",
  "answer_key_path": "E:\LiveTranslate_work\datasets\v5dev-vi-longform-v3\answer_key.json",
  "boundary_tolerance_ms": 500,
  "long_segment_seconds": 15,
  "long_segment_words": 30,
  "short_segment_ms": 1500,
  "output_dir": "E:\LiveTranslate_work\scores"
}
```

- Đầu ra mỗi lần chạy: `segments_scored`, phân bố độ dài câu theo giây và số từ (median, p90, p99, max) cùng tỉ lệ câu dài quá `long_segment_seconds` / `long_segment_words`, F1 ranh giới (tổng và theo mức khoảng lặng, ghép một-một trong `boundary_tolerance_ms`), F1 dấu câu `.` `,` `?` `!` (gióng từ bằng `difflib`; `null` khi chữ chốt không có dấu), `finalize_ms` (median, p95 theo thứ hạng gần nhất), `fragmented_ratio` (câu ngắn hơn `short_segment_ms` mà không dứt ở ranh giới gốc hay cuối đoạn).
- Số đo là số nền, không đại diện lời nói tự nhiên: ranh giới là chỗ nối nhân tạo.
- Giá trị nội bộ (sự kiện, `gap_assign_ms`, phần trăm, dấu câu) ở `workflows/score_longform/configs.toml`. Lệnh `run_replay.read_run` được Main trao cho workflow này; hai workflow không import nhau.
- **Biến môi trường:** không có. Chỉ cần đơn, bộ dữ liệu và thư mục lần chạy.
- **Rào chặn bộ kiểm tra:** `dataset_id` bắt đầu bằng `v5test-` bị từ chối (400, `ERR_VALIDATION`), vì bộ kiểm tra chỉ dùng một lần. Tiền tố ở `forbidden_dataset_id_prefixes` trong `configs.toml`; chỉ mở khi chạy kiểm tra chính thức do Orchestrator ra lệnh.
- Hạn chế đã biết: đáp án L2-ARCTIC không có dấu câu nên F1 dấu câu bộ đó vô nghĩa (xem `results/bench/b015_report.md`).
- Test: `tests/score_longform/` (`test_sl_flow.py`), `tests/contract/test_b015_contract.py`, `tests/main/test_main_b003.py` (bảng lệnh).

## Lệnh `text-eval` (B-008, v3 S1: dịch tệp câu thử, không âm thanh)

```
bench\.venv\Scripts\python bench\main.py text-eval --input <text_eval_order>.json
```

Dịch các câu của một tệp câu thử bằng `engine translate-text` (hợp đồng 2.1.0) để đo riêng khâu dịch. **Không chấm điểm** (việc của phiên sau). Kết quả là một dòng JSON `text_eval_manifest` (mã thoát 0) hoặc `error_body` (400 → 2, 404 → 3, 422 → 5, 502 → 7). Không gọi mạng.

Ví dụ `text_eval_order` (đúng bảy khóa, mọi đường dẫn tuyệt đối):

```json
{
  "label": "v3-dev-envit5",
  "sentences_path": "E:\LiveTranslate_work\script\eval_sentences.jsonl",
  "direction": {"source_lang": "vi", "target_lang": "en"},
  "mt_threads": 4,
  "engine_data_root": "E:\LiveTranslate_work\engine_data",
  "pack_archives": [],
  "out_dir": "E:\LiveTranslate_work\out"
}
```

- `sentences_path`: JSONL `text_eval_sentence`, sinh bằng `py -3.11 .reviews\tools\v3_script_tool.py build .plans\owner\v3_dev <thư_mục_ra>` (tệp `eval_sentences.jsonl`). Chỉ câu có `language` bằng `direction.source_lang` được dịch, theo thứ tự tệp; câu có tham chiếu thì `translation_target_lang` phải bằng `direction.target_lang` (không thì 422).
- `pack_archives` rỗng = dùng gói đã có trong `engine_data_root`, không nhập gì. Có zip thì nhập tuần tự bằng `engine import-pack` vào chính `engine_data_root` (không thêm thư mục con theo `run_id`).
- **Ràng buộc bốn gói:** `engine translate-text` đi đúng đường của phiên thật nên đòi đủ gói VAD và gói nhận dạng (ASR) của **ngôn ngữ nguồn** cùng gói dịch của chiều đó. Thiếu một gói thì engine trả 404 và bench trả **502 `ERR_ENGINE_FAILED`** với `details` `ERR_NOT_FOUND` và thông điệp nêu ràng buộc này. Với bốn gói của v2 (`vad-silero`, `asr-vi-zipformer`, `asr-en-parakeet`, `mt-envit5`) cả hai chiều chạy được.
- Thư mục lần chạy `<out_dir>/<run_id>/` (`run_id` = `<label>-r0-<yyyymmddThhmmss>`, `label` tối đa 45 ký tự): `sentences.jsonl` (bản **chép** của tệp câu; manifest trỏ vào đây), `text_translation_order.json` (đơn đưa cho engine), `text_translation_result.json`, `text_eval_manifest.json`, `environment.json` (CPU, số nhân, RAM, Python, phiên bản thư viện, `engine_version`; tệp phụ, không phải kiểu của hợp đồng). Lỗi sau khi tạo thư mục thì thư mục lần chạy bị xóa, `engine_data_root` giữ nguyên.
- Mã lỗi: 400 sai hình dạng đơn (kể cả thư mục cha của `engine_data_root`/`out_dir` không có); 404 thiếu `sentences_path` hoặc zip; 422 tệp câu sai (`details` ghi mã nội bộ như `E_LINE_SHAPE line 7`, không đường dẫn) hoặc không có câu nào của ngôn ngữ nguồn; 502 engine hỏng, hết hạn, tóm tắt hoặc tệp kết quả sai hình dạng.
- Test: `tests/run_text_eval/` (engine giả `fakes/fake_engine.py`), `tests/contract/test_b008_contract.py`, `tests/main/test_main_b008.py`; cờ `e2e` (`tests/e2e/test_e2e_text_eval.py`, cần `LT_E2E=1` và `LT_PACK_ARCHIVES_DIR`) chạy engine thật trên tệp câu dựng từ kịch bản `v3_dev`, hai chiều.

## Lệnh `text-score` (B-009, v3 S1: chấm điểm một lần chạy `text-eval`)

```
bench\.venv\Scripts\python bench\main.py text-score --input <text_score_order>.json
```

Chấm một thư mục lần chạy của `text-eval` trên chữ đúng (hợp đồng 2.2.0): chrF++ và COMET mức câu, thuật ngữ đúng, thống kê cả lần chạy và riêng các câu chủ dự án tự viết lại, thời gian dịch có và không có câu đầu. Kết quả là một dòng JSON `text_score` (mã thoát 0; cảnh báo ra stderr) **và** tệp `<run_dir>/text_score.json` (ghi tạm rồi đổi tên; chấm lại cùng lần chạy thì ghi đè). Lỗi: 400 → 2, 404 → 3, 422 → 5. Không gọi mạng.

Ví dụ `text_score_order` (đúng hai khóa, cả hai đường dẫn tuyệt đối):

```json
{
  "run_dir": "E:\LiveTranslate_work\out\v3-dev-envit5-r0-20261110t101500",
  "meta_path": "E:\LiveTranslate_work\script\score_meta.jsonl"
}
```

- `run_dir`: thư mục lần chạy do `text-eval` tạo (phải có `text_eval_manifest.json`; không có thì 404). Bench đọc manifest qua `read_text_eval_manifest` của `run_text_eval`, rồi đọc bản chép tệp câu và `text_translation_result.json` mà manifest trỏ tới.
- `meta_path`: JSONL `text_score_meta` (`sentence_id`, `owner_reference`, `terms`), sinh cùng lúc với tệp câu bằng `py -3.11 .reviews\tools\v3_script_tool.py build .plans\owner\v3_dev <thư_mục_ra>` (tệp `score_meta.jsonl`). Meta chứa **cả hai chiều**: dòng của câu không thuộc lần chạy bị bỏ qua (một dòng `note:` ra stderr), nhưng mọi dòng đều được kiểm hình dạng; câu của lần chạy thiếu dòng meta là 422.
- **Ghép theo `sentence_id`** (`sentence_ids[index]` của manifest), không theo vị trí. Thứ tự trong kết quả là thứ tự `index`.
- **Thang điểm:** `chrf_plus_plus` thang **0-100** (sacrebleu `CHRF(word_order=2)`, mức câu, đúng như `score_run`), `comet` thang **[0, 1]** (`Unbabel/wmt22-comet-da`, CPU, cả lô một lần trong tiến trình con của `bench\comet\.venv`). Cả hai là `null` khi câu không có `reference_translation`. Điểm mức bộ là trung bình điểm câu bỏ `null`.
- `terms_total` = số thuật ngữ của câu trong meta; `terms_correct` = số thuật ngữ mà bản dịch chứa một cách dịch chấp nhận (NFC, không phân biệt hoa thường).
- `owner_rewritten`: thống kê riêng các câu `owner_reference` true của lần chạy; `null` nếu không có câu nào.
- `translate_ms_without_first` bỏ câu có `index` 0 **của cả lần chạy**, không phải câu đầu của tập con (tập con không chứa index 0 giữ nguyên mọi mẫu). `percentile_pair`: p95 theo thứ hạng gần nhất (như `score_run`); không còn mẫu nào thì toàn 0 với `sample_count` 0.
- `comet_model` = `Unbabel/wmt22-comet-da@<commit>` (commit đọc từ siêu dữ liệu tải mô hình; không đọc được thì chỉ tên).
- Mã `422` có `details` như `E_META_MISSING t1-3`, `E_RESULT_SHAPE item 4`, `E_SENTENCE_SHAPE line 7` (mã nội bộ, không chứa chữ của câu hay đường dẫn đầy đủ). `404` khi thiếu manifest, `meta_path`, hoặc thư mục mô hình COMET (`comet_model_dir`, chỉ khi có câu cần chấm). Con COMET lỗi thì 500 như `score_run`.
- Test: `tests/score_text_eval/` (COMET giả, lần chạy tổng hợp dựng tay, chrF++ tính tay), `tests/contract/test_b009_contract.py`, `tests/main/test_main_b009.py`, `tests/run_text_eval/test_te_read_manifest.py`; cờ `e2e` (`tests/e2e/test_e2e_text_score.py`, cần `LT_E2E=1`, `LT_PACK_ARCHIVES_DIR`, COMET theo `bench.toml`) chạy `text-eval` rồi `text-score` thật trên bộ `v3_dev`, hai chiều.
