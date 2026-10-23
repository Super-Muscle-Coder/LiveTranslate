# Engine — ghi chú cho người phát triển

Gốc dự án `E:\LiveTranslate`. Mọi lệnh dưới đây chạy từ gốc dự án; chỉ dùng Python của `engine\.venv`.

## Tạo môi trường ảo

```
py -3.11 -m venv engine\.venv
engine\.venv\Scripts\python -m pip install -r engine\requirements.txt -r engine\requirements-dev.txt
```

`requirements.txt` hiện không có thư viện ngoài (chỉ thư viện chuẩn). `requirements-dev.txt` chỉ để kiểm thử, không vào bộ cài. Không bao giờ `pip install` ngoài `engine\.venv`.

## Chạy kiểm thử

```
cd engine
.venv\Scripts\python -m pytest -q
```

Test không ghi vào `%LOCALAPPDATA%\LiveTranslate`: tiến trình con chạy với `--data-root` là thư mục tạm, và `LOCALAPPDATA` trỏ vào một thư mục mồi. Bộ đối chiếu hợp đồng nằm ở `tests/contract/contract_types.py` (`object_keys("tên_kiểu")` trả khóa cấp ngoài của kiểu trong `data_schema.yaml`); dùng lại để so Entities với hợp đồng.

## Chạy Main

```
engine\.venv\Scripts\python engine\main.py [--mode cli|web|desktop] [--data-root DIR] <lệnh_con> ...
```

Chỉ chế độ `cli` chạy được (E-001, E-002, E-006); lệnh con hiện có: `import-pack`, `replay`. Không có lệnh con thì stdout là một dòng `error_body` (`ERR_VALIDATION`), mã thoát 2. Chế độ `web` (E-007) và `desktop` (E-010) in thông báo ra stderr, mã thoát 1. Ở chế độ `cli`, stdout chỉ có đúng một dòng JSON, mọi thứ khác ra stderr.

Main từ chối chạy (mã thoát 1) nếu `torch`, `faster_whisper` hoặc `whisper` import được.

## Thêm một lệnh con `cli`

Trong `main.py`, định nghĩa hàm `(args: list[str], context: EngineContext) -> (nhãn, thân)` rồi đăng ký vào `CLI_COMMANDS["tên-lệnh"]`. `nhãn` là nhãn kết quả của `api_contract` (200, 400...), `thân` là đối tượng của kiểu được ref hoặc `error_body`. Hàm không tự `print`; Main in thân bằng `print_result` và thoát bằng `cli_exit_codes[nhãn]` (`configs/engine.toml`). Router của workflow phải kiểm đầu vào đúng hợp đồng (từ chối trường thừa).

## Nhận `event_log`

`prepare_runtime` là workflow nền tảng duy nhất ở phiên này. Main tạo một đối tượng `event_log` và trao cho workflow cần nó qua `EngineContext.event_log` (hợp đồng: `consumed_by`). **Workflow khác không import mã của `prepare_runtime`**: chỉ nhận đối tượng từ Main (Adapters hoặc Services nhận qua hàm khởi tạo).

```
event_log.emit(stage, event, *, session_id=<phiên đang mở>, segment_id=None, stream_ms=None,
               value_ms=None, count=None, text=None, detail=None, peer_wall_ms=None,
               clock_offset_ms=None, client_id=None)
event_log.begin_session(session_id, log_text) -> đường dẫn tệp phiên   # translate_live gọi
event_log.end_session()
event_log.current_path();  event_log.dropped_count;  event_log.close()
```

`emit` kiểm hình dạng theo `log_event` và ném `EventShapeError` khi sai (lỗi lập trình). `text` chỉ được khác `None` khi phiên đang mở với `log_text=True`. Tên sự kiện nằm trong `configs/shared_values.toml`; thêm tên là thay đổi hợp đồng, không tự thêm.

## Mở rộng `environment_config`

Thêm khóa vào `configs/engine.toml`, thêm trường vào `EngineConfig` và `build_config` trong `main.py`. Cổng, token, origin phát triển thuộc E-007.


## Chạy kiểm thử theo làn (vận hành song song)

Mỗi làn chỉ chạy test của mình, không chạy cả `engine\tests` (luật L2 của `.plans/lanes.md`). Làn E-002:

```
engine\.venv\Scripts\python -m pytest engine\tests\manage_packs engine\tests\contract\test_manage_packs_contract.py engine\tests\prepare_runtime engine\tests\main -q
```

Test dựng gói giả bằng `engine/tests/manage_packs/mp_support.py` (`make_pack`) trong thư mục tạm; không bao giờ ghi vào `%LOCALAPPDATA%`.

## `engine import-pack`

```
engine\.venv\Scripts\python engine\main.py --mode cli --data-root DIR import-pack --archive_path <zip>
engine\.venv\Scripts\python engine\main.py --mode cli --data-root DIR import-pack --input <order.json>
```

`--input` là tệp JSON `{"archive_path": "<zip>"}`. Đúng một trong hai cách; cả hai hay không cái nào, hoặc tệp JSON không đọc được, không phải đối tượng, có trường thừa: `ERR_VALIDATION`. Stdout là đúng một dòng JSON (`pack_import_result` hoặc `error_body`); mã thoát: 200 -> 0, 400 -> 2, 404 -> 3, 422 -> 5, 500 -> 1. Gói được cài vào `<data-root>\packs\<pack_id>\` (bản cũ cùng `pack_id` bị thay, `replaced_version` cho biết phiên bản cũ).

## Cấu trúc zip của gói (B-001 dựng theo mục này)

Hợp đồng (`data_schema` mandatory_rules) và `manage_packs` (D1-D2, D4, D6):

- Zip có **đúng một thư mục gốc** tên `<pack_id>-<version>/`, trùng `pack_id` và `version` trong manifest. Mọi mục nằm dưới thư mục gốc; không mã hóa, không liên kết tượng trưng. **Mục thư mục được phép** (zip từ Explorer, 7-Zip, `zip -r`, `Compress-Archive` có chúng): tên kết thúc `/`, không dữ liệu; chúng qua cùng luật tên, đếm vào giới hạn mục, bị bỏ qua khi so tập tệp và không bao giờ được tạo riêng trên đĩa (thư mục rỗng không được cài). `__MACOSX/`, `.DS_Store`, `Thumbs.db` **không** được miễn trừ: zip có chúng bị từ chối (thư mục gốc thứ hai hoặc tệp thừa), hãy dọn trước khi nén.
- `<pack_id>-<version>/manifest.json` (UTF-8, có thể có BOM) đúng 15 khóa của `pack_manifest`.
- Tập tệp dưới thư mục gốc (trừ `manifest.json`) **bằng đúng** tập `files[].path`. `license.license_text_file` và `glossary_file` (nếu khác `null`) phải nằm trong `files`.
- Tên: `pack_id` gồm `a-z 0-9 . _ -`, 1-64 ký tự, không bắt đầu bằng dấu chấm, không kết thúc bằng dấu chấm, không phải tên dành riêng của Windows (`CON`, `NUL`...). `version` khớp `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`. Đường dẫn tệp chỉ gồm `A-Za-z0-9._-` và `/`, mỗi thành phần không rỗng, không `.`/`..`, không kết thúc bằng dấu chấm, không phải tên dành riêng của Windows; không tên trùng khi bỏ phân biệt hoa thường; không có tệp trùng tên thư mục của tệp khác.
- Giới hạn: tối đa 200 mục, 4096 MiB tổng, 2048 MiB mỗi tệp, tỷ lệ nén tối đa 200 với tệp lớn hơn 1 MiB.
- Mỗi tệp trong `files` có `sha256` (64 ký tự hex thường) và `size_bytes` đúng với nội dung.
- Vận hành: gỡ gói đổi tên thư mục sang `.staging\<pack_id>.<uuid>.removed` rồi xóa; xóa lỗi (antivirus giữ handle) chỉ cảnh báo stderr, gói vẫn coi là đã gỡ và lần khởi tạo sau thử xóa lại. Mục `.removed` không bao giờ được khôi phục; chỉ `.old` (bản cũ của nhập thay thế bị ngắt) được khôi phục khi `<pack_id>` không còn.

```json
{
  "manifest_version": 1,
  "pack_id": "example-mt",
  "version": "1.0.0",
  "kind": "mt",
  "languages": ["aa", "bb"],
  "directions": [{"source_lang": "aa", "target_lang": "bb"}, {"source_lang": "bb", "target_lang": "aa"}],
  "engine_type": "ct2_seq2seq",
  "commit_mode": null,
  "needs_punctuation": false,
  "min_tier": "minimum",
  "recommended_threads": 2,
  "min_engine_version": "0.1.0",
  "files": [
    {"path": "model.bin", "sha256": "<64 hex>", "size_bytes": 123},
    {"path": "LICENSE.txt", "sha256": "<64 hex>", "size_bytes": 45},
    {"path": "glossary.json", "sha256": "<64 hex>", "size_bytes": 2}
  ],
  "license": {"name": "...", "attribution_text": "...", "license_text_file": "LICENSE.txt",
              "upstream_url": "https://...", "upstream_revision": "..."},
  "glossary_file": "glossary.json"
}
```

Ràng buộc của manifest (rút gọn từ D7, D8):

| Trường | Ràng buộc |
|---|---|
| `manifest_version` | bằng `1` |
| `kind` / `engine_type` | `vad` <-> `silero_vad`; `asr` <-> `sherpa_offline_transducer` hoặc `sherpa_streaming`; `mt` <-> `ct2_seq2seq` |
| `vad` | `languages = []`, `directions = []`, `commit_mode = null` |
| `asr` | `languages` không rỗng, `directions = []`, `commit_mode` khác `null` (`streaming`, `segment_redecode`, `final_only`) |
| `mt` | `directions` không rỗng, `languages` = đúng tập mọi ngôn ngữ trong `directions`, `commit_mode = null` |
| `directions[]` | `source_lang != target_lang`; mã ngôn ngữ khớp `^[a-z]{2}$` |
| `min_tier` | `below_minimum`, `minimum` hoặc `recommended` |
| `recommended_threads` | số nguyên >= 1 |
| `min_engine_version` | các số cách nhau dấu chấm; lớn hơn phiên bản engine hiện hành -> `ERR_PACK_INVALID` |
| `files` | không rỗng; `size_bytes >= 0` |
| `license` | đủ 5 chuỗi; `attribution_text` và `license_text_file` không rỗng |

Khóa thừa hoặc thiếu ở bất kỳ cấp nào của manifest -> `ERR_PACK_INVALID`.


## `engine replay` (E-006)

```
engine\.venv\Scripts\python engine\main.py --mode cli --data-root DIR replay --input <file_session_request.json>
```

`--input` là tệp JSON đúng 4 khóa của `file_session_request`: `source` (`kind` phải là `file`), `direction`, `log_text`, `tuning`. Gói cần có sẵn trong `<data-root>\packs` (nhập bằng `import-pack`). Chặn tới khi phiên kết thúc (nguồn hết hoặc lỗi), rồi in đúng một dòng JSON: `session_summary` (kể cả khi `ended_reason` là `error`, lỗi nằm ở `error_code`) hoặc `error_body`. Mã thoát: 200 -> 0, 400 -> 2, 404 (thiếu gói) -> 3, 422 (gói hỏng) -> 5, 424 (không mở được tệp) -> 6, 500 -> 1. Ctrl+C dừng phiên đúng thứ tự rồi in `ERR_INTERNAL` "interrupted" (mã 1). Nhật ký phiên ở `<data-root>\logs\<session_id>.jsonl`; `session_start.detail` bắt đầu bằng `engine_version=<x>`; mỗi bản tin tới giao diện có một `message_sent` (`count` = `seq`).

### Sơ đồ nối dây (Main, `build_session_router`)

```
capture_audio --chunk--> recognize_speech --partial/final/failure--> translate_live --publish_item/notice--> publish_subtitles
      |  notice ------------------------------------------------------^   |  begin/translate/end_translation --> translate_text --> manage_glossary
      +--------------------------- start/stop_capture, begin/end_recognition, resolve_route (manage_packs) <---+
```

Main dựng theo thứ tự `manage_packs`, `manage_glossary`, `translate_text`, `publish_subtitles`, `recognize_speech`, `capture_audio`, `translate_live`. Ba đầu nhận của nhận dạng và đầu nhận thông báo của thu âm trỏ tới `TranslateLiveRouter` qua `_LateBound` (dựng sau, cắt vòng). Chỉ `replay` ráp chuỗi; `import-pack` thì không (không nạp sounddevice/sherpa-onnx/ctranslate2).

## Kiểm thử của làn E-006

```
engine\.venv\Scripts\python -m pytest engine\tests\translate_live engine\tests\publish_subtitles engine\tests\main engine\tests\contract\test_translate_live_contract.py engine\tests\contract\test_publish_subtitles_contract.py -q
```

Test dùng cổng giả ghi lại thứ tự lời gọi (`tests\translate_live\tl_support.py`) nên không cần mô hình. Test đầu-cuối thật (đánh dấu `e2e`, bỏ qua mặc định) chạy `engine replay` trong tiến trình con trên `test_wavs` của nhà phát hành, ghép thành WAV trong thư mục tạm (xóa sau test):

```
$env:LT_PACKS_DIR="E:\LiveTranslate_models\packs"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"
engine\.venv\Scripts\python -m pytest engine\tests\e2e -m e2e -s -q
```

Cần bốn gói `vad-silero`, `asr-vi-zipformer`, `asr-en-parakeet`, `mt-envit5` (`*-1.0.0.zip`) trong `LT_PACKS_DIR`; mất khoảng 1 phút, chủ yếu nhập gói. `-s` in `session_summary` và số tham khảo.
