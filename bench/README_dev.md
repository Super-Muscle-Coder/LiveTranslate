# bench — hướng dẫn phát triển

Layer bench của Live Translate: công cụ chạy riêng, **không vào bộ cài**. Workflow hiện có: `build_pack` (B-001, tạo gói ngôn ngữ dạng zip), `validate_dataset` và `run_replay` (B-002). `score_run`, `summarize_runs` thuộc phiên sau.

## Dựng venv (Python 3.11)

```
py -3.11 -m venv bench\.venv
py -3.11 -m pip --python bench\.venv\Scripts\python.exe install -r bench\requirements.txt
py -3.11 -m pip --python bench\.venv\Scripts\python.exe install -r bench\requirements-dev.txt
```

Máy có Avast/AVG chặn TLS: làm như `scripts/survey/README_survey.md` (đặt `SSL_CERT_FILE` và `PIP_CERT` trỏ tới tệp chứng chỉ tạo từ kho của Windows). Không dùng `--trusted-host`.

`torch` và `transformers` chỉ để chuyển đổi mô hình sang CTranslate2 trong **tiến trình con** (`workflows/build_pack/convert_ct2.py`); `bench/main.py` và các workflow không nhập chúng.

## Chạy test

```
bench\.venv\Scripts\python -m pytest bench\tests -q
```

- Mặc định chạy: test đơn vị, `tests/contract/` (đối chiếu hợp đồng 1.1.0), `tests/main/` (Main qua tiến trình con), và `tests/engine/` (cờ `engine`: dựng gói giả rồi cho **engine thật** nhập bằng `engine\.venv\Scripts\python engine\main.py --mode cli import-pack`; cần `engine\.venv`).
- `tests/engine/test_engine_run_replay.py` (cờ `engine`): nhập gói `vad-silero` thật bằng engine thật vào `data_root` của một lần chạy. Thư mục zip lấy từ `LT_PACK_ARCHIVES_DIR`, mặc định `E:\LiveTranslate_models\packs`; không có thì bỏ qua. (Không dùng `LT_PACKS_DIR`: biến đó là thư mục gói **đã cài** của cờ `models`.)
- Cờ `e2e` (bỏ qua mặc định, để bật tay sau E-006): `LT_E2E=1`, `LT_PACK_ARCHIVES_DIR`, `LT_MODELS_DIR`; chạy `bench run` thật với ba tệp `test_wavs` của Zipformer.
- Cờ `models` (bỏ qua mặc định): kiểm hash từng tệp của bốn gói đã nhập và dịch thử ba câu mỗi chiều bằng `mt-envit5`. Bật:

```
set LT_PACKS_DIR=<data-root>\packs
bench\.venv\Scripts\python -m pytest bench\tests\models -q -s
```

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
- `cpu_percent` trong `resource_samples.jsonl` là phần trăm của **cả máy** (tổng CPU của cây tiến trình chia số CPU logic), đúng ngưỡng Bảng 7.2.
- Không có lượt khởi động: mọi lần lặp đều được ghi. Muốn bỏ lượt đầu (tài liệu 03 Bảng 3.2), đặt `repeat_count` thừa một và loại `repeat_index = 0` khi tổng hợp.
- `engine_version` lấy từ `detail` dạng `engine_version=<x>` của sự kiện `session_start` trong nhật ký; không có thì `"unknown"` kèm cảnh báo stderr.
- Đoạn chọn bằng `clip_ids` chạy đúng thứ tự đã liệt kê; `clip_ids` rỗng là mọi đoạn theo thứ tự manifest.
- `read_run_manifest` (in-process, cho `score_run`): `routers.RunReplayRouter.read_run({"run_dir": ...})`; thiếu `run_manifest.json` → 404, sai hình dạng → `ValueError`.
- Engine giả `tests/run_replay/fakes/fake_engine.py` là dụng cụ test, không bao giờ được Main chọn; âm thanh `synthetic_*` trong test chỉ để kiểm mã, không phải giọng nói.
