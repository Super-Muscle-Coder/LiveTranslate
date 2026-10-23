# bench — hướng dẫn phát triển

Layer bench của Live Translate: công cụ chạy riêng, **không vào bộ cài**. Phiên B-001 có workflow `build_pack` (tạo gói ngôn ngữ dạng zip). Các workflow khác (`run_replay`, `score_run`, `summarize_runs`, `validate_dataset`) thuộc phiên sau.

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
