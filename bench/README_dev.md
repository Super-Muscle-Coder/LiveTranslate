# bench — hướng dẫn phát triển

Layer bench của Live Translate: công cụ chạy riêng, **không vào bộ cài**. Workflow hiện có: `build_pack` (B-001, tạo gói ngôn ngữ dạng zip), `validate_dataset` và `run_replay` (B-002), `score_run` và `summarize_runs` (B-003, chấm điểm và so sánh các lần chạy).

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

- Mặc định chạy: test đơn vị, `tests/contract/` (đối chiếu hợp đồng 1.1.0), `tests/main/` (Main qua tiến trình con), và `tests/engine/` (cờ `engine`: dựng gói giả rồi cho **engine thật** nhập bằng `engine\.venv\Scripts\python engine\main.py --mode cli import-pack`; cần `engine\.venv`).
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
| `LT_PACKS_DIR` | Thư mục gói **đã cài** (`<data-root>\packs`, mỗi gói một thư mục con đã giải nén). Khác với biến cùng tên của engine (`translate_text`), nơi nó là thư mục chứa các **zip** | cờ `models`: `tests/models/test_installed_packs.py` (`tests/conftest.py` bỏ qua cờ này khi thiếu biến) |
| `LT_PACK_ARCHIVES_DIR` | Thư mục chứa các **zip** gói của B-001 (mặc định `E:\LiveTranslate_models\packs`) | cờ `engine`: `tests/engine/test_engine_run_replay.py`; cờ `e2e`: `tests/e2e/test_e2e_replay.py` |
| `LT_MODELS_DIR` | Thư mục mô hình của S-001 (`test_wavs` của Zipformer) | cờ `e2e`: `tests/e2e/test_e2e_replay.py` |
| `LT_E2E` | `1` để bật test `e2e` (cần engine `replay` thật, E-006) | `tests/conftest.py` |
| `LT_COMET_DIR` | Thư mục có `wmt22-comet-da\` và `xlm-roberta-large\` | cờ `comet`: `tests/score_run/test_sr_adapters.py` |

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

## Thêm một gói mới

1. Có sẵn `engine_type` trong `configs.toml`: chỉ cần tệp lệnh `bench/orders/<pack_id>.json` (17 trường) trỏ tới thư mục mô hình nguồn và văn bản giấy phép; chạy `build-pack`. Không sửa mã.
2. Gói dịch `ct2_seq2seq`: đặt `ct2_options.json` (đúng hình dạng `ct2_options` của hợp đồng: `source_prefix_template`, `strip_output_prefix_templates`; chỗ thay `{source_lang}`, `{target_lang}`) **cạnh** thư mục nguồn mô hình; tệp này là dữ liệu vận hành do dự án tạo, không phải của nhà phát hành. Với envit5 đã đặt ở `E:\LiveTranslate_models\envit5_translation_hf\ct2_options.json`.
3. `engine_type` mới: thay đổi mở rộng hợp đồng (`shared_values.pack_file_layouts`), do Orchestrator làm; sau đó thêm bảng `[engine_types.<tên>]` vào `configs.toml` và `bench/configs/shared_values.toml`.
4. Không dùng bộ thuật ngữ của bộ dữ liệu thử D-1 làm thuật ngữ mặc định của gói (rò dữ liệu kiểm tra).

## Bốn gói tạm hiện có (B-001, phiên bản 1.0.0)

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
| Gán câu vào đoạn | Câu chốt thuộc đoạn khi `start <= stream_ms <= end + gap_assign_ms` (1000 ms); câu ngoài mọi đoạn bị bỏ và cảnh báo ở stderr | `clip_offsets` của `run_manifest` |
| chrF++, COMET | Trên **bản dịch của chuỗi xử lý**, so với `reference_translation`. Đoạn không có đáp án dịch, hoặc hướng chỉ phụ đề, thì `null`. Điểm dịch trên chữ đúng là việc của S-002. chrF++ trong `run_score` là điểm câu; báo cáo dùng trung bình điểm câu | `translate_done.text` |
| Thuật ngữ | Đúng khi bản dịch (NFC, casefold) chứa một cách dịch chấp nhận được | `term_reference` |
| Phụ đề tự sinh | Số câu có chữ khác rỗng rơi vào đoạn; ở đoạn `expect_silence`, khác 0 là lỗi | nhật ký |
| Chữ đầu tiên (`first_text_ms`) | `partial_emitted.value_ms` của lần cập nhật đầu (`count = 1`) | **mốc engine** |
| Chốt câu (`finalize_ms`) | `final_emitted.value_ms` | **mốc engine** |
| Tới bản dịch (`translation_ms`) | `mono_ms(message_sent bản dịch) − mono_ms(final_emitted) + final_emitted.value_ms` | **mốc engine** |
| Dịch một câu (`translate_only_ms`) | `translate_done.value_ms` | engine |
| RTF nhận dạng | trung vị của `decode_ms / độ dài đoạn nói` (`final_emitted.detail`, `speech_end.value_ms`) | engine |
| Phân vị | Trung vị thường; p95 theo **thứ hạng gần nhất** (phần tử thứ `ceil(0,95·n)`), không nội suy; n = 0 thì 0 và "không có mẫu" | |
| CPU p95, RAM đỉnh, RAM cuối | Từ `resource_samples.jsonl` (CPU theo máy được đo, xem trên) | bench lấy mẫu |
| Nhấp nháy | Tổng số từ chữ tạm bị xóa hoặc sửa chia tổng số từ câu chốt; số lần sửa trung bình mỗi câu có chữ tạm | nhật ký |
| Tốc độ đọc vượt | Tỷ lệ câu chốt có ký tự/giây vượt 17 (vi) hoặc 20 (en); chỉ để mô tả | nhật ký |

**Nguồn mốc độ trễ ở chặng 1 là engine**, chưa có mốc giao diện (`ui_rendered`, B-004): đó không phải độ trễ tới màn hình. Gặp sự kiện `ui_rendered` trong nhật ký thì `score_run` báo `ValueError` (chưa hỗ trợ).

### Cách đọc báo cáo

1. Đọc khối **Cảnh báo** đầu báo cáo trước: số người nói ("một người nói" nghĩa là kết luận chỉ chắc cho giọng đó), giả lập nhân (`cpu_core_limit`), nguồn mốc độ trễ ("engine"), "mô phỏng" cho bộ thử khó (`ds-disfluent`, `ds-mispron`).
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
