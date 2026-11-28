# Engine — ghi chú cho người phát triển

Gốc dự án `E:\LiveTranslate`. Mọi lệnh dưới đây chạy từ gốc dự án; chỉ dùng Python của `engine\.venv`.

## Tạo môi trường ảo

```
py -3.11 -m venv engine\.venv
py -3.11 -m pip --python engine\.venv\Scripts\python.exe install -r engine\requirements.txt -r engine\requirements-dev.txt
py -3.11 -m pip --python engine\.venv\Scripts\python.exe install --no-deps -r engine\requirements-nodeps.txt
```

Dòng thứ ba bắt buộc (E-033 làm theo README từ đầu trong venv tạm: thiếu nó thì `tokenizers`, thư viện của gói dấu câu, không có trong venv). Cần Python 3.11 cài sẵn cho `py -3.11` (máy dự án còn 3.13 và 3.14 nhưng engine chỉ chạy bản 3.11).

`requirements.txt` là thư viện chạy, ghim chính xác (vào bộ cài; từ E-007a có `fastapi`, `uvicorn`, `python-multipart`). `requirements-dev.txt` chỉ để kiểm thử, không vào bộ cài. Cài vào venv bằng pip của Python hệ thống (quy ước 16): `py -3.11 -m pip --python engine\.venv\Scripts\python.exe install -r engine\requirements.txt -r engine\requirements-dev.txt`. Không bao giờ `pip install` ngoài `engine\.venv`.

## Chạy kiểm thử

```
engine\.venv\Scripts\python -m pytest engine\tests -q -rs -p no:cacheprovider
```

Chạy từ gốc dự án (`pytest.ini` nằm ở `engine\`, nên `pythonpath` và `testpaths` vẫn đúng). Không đặt biến môi trường thì test cần gói hoặc mô hình thật bị bỏ qua (lý do in bởi `-rs`); chạy đủ thì xem đoạn "Toàn bộ `engine\tests`" ở mục "Kiểm thử của làn E-006". Một tệp nhanh để thử môi trường mới: `engine\.venv\Scripts\python -m pytest engine\tests\manage_settings\test_manage_settings.py -q` (vài giây).

Test không ghi vào `%LOCALAPPDATA%\LiveTranslate`: tiến trình con chạy với `--data-root` là thư mục tạm, và `LOCALAPPDATA` trỏ vào một thư mục mồi. Bộ đối chiếu hợp đồng nằm ở `tests/contract/contract_types.py` (`object_keys("tên_kiểu")` trả khóa cấp ngoài của kiểu trong `data_schema.yaml`); dùng lại để so Entities với hợp đồng.

## Chạy Main

```
engine\.venv\Scripts\python engine\main.py [--mode cli|web|desktop] [--data-root DIR] <lệnh_con> ...
```

Chế độ `cli` (E-001, E-002, E-006), `web` (E-007a, mặc định) và `desktop` (E-010; xem mục "Chế độ desktop") chạy được. Lệnh con của `cli`: `import-pack`, `replay`, `replay-web`, `translate-text` (hai lệnh sau có mục riêng bên dưới). Không có lệnh con thì stdout là một dòng `error_body` (`ERR_VALIDATION`), mã thoát 2. Ở chế độ `cli`, stdout chỉ có đúng một dòng JSON, mọi thứ khác ra stderr. Chế độ `web` không có lệnh con (đưa lệnh con vào: `ERR_VALIDATION` ra stderr, mã thoát 2).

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

Thêm khóa vào `configs/engine.toml`, thêm trường vào `EngineConfig` và `build_config` trong `main.py`. Cổng, origin phát triển, giới hạn thân và tải lên của máy chủ cục bộ nằm ở bảng `[web]` (xem "Chế độ web"); token không phải cấu hình mà sinh mỗi lần khởi động.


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

Toàn bộ `engine\tests` (đợt 94, E-032) chạy với thư mục gói gộp v1 + v5 (có gói punct, tiếng Đức, tiếng Nga): `$env:LT_PACKS_DIR="E:\LiveTranslate_g11\packs_all"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"` rồi `engine\.venv\Scripts\python -m pytest engine\tests -q -rs`; khoảng 33 phút. Không chạy song song suite của làn khác (hết bộ nhớ khi nạp mô hình) và đóng app Live Translate đã cài (nó ghi vào `%LOCALAPPDATA%\LiveTranslate`).

Cần bốn gói `vad-silero`, `asr-vi-zipformer`, `asr-en-parakeet`, `mt-envit5` (`*-1.0.0.zip`) trong `LT_PACKS_DIR`; mất khoảng 1 phút, chủ yếu nhập gói. `-s` in `session_summary` và số tham khảo.


## Chế độ web (E-007a)

```
engine\.venv\Scripts\python engine\main.py [--mode web] [--data-root DIR] [--port N] [--no-browser]
```

Máy chủ FastAPI + uvicorn (h11) chỉ nghe `127.0.0.1`, cổng ngẫu nhiên (`--port N` hoặc `[web].server_port` để cố định; cổng bận: thông báo ra stderr, mã thoát 1). Token phiên sinh mới mỗi lần chạy. `--port` và `--no-browser` chỉ có nghĩa ở `--mode web`; dùng với `cli` thì `ERR_VALIDATION` (mã thoát 2).

Khi máy chủ đã nhận kết nối, engine in **đúng một** dòng ra stderr (đây là nơi duy nhất token xuất hiện; không vào tệp, nhật ký hay phản hồi) rồi mở trình duyệt mặc định tại đúng địa chỉ đó (bỏ qua nếu `--no-browser`; mở thất bại chỉ là cảnh báo):

```
listening: http://127.0.0.1:<cổng>/#api=http%3A%2F%2F127.0.0.1%3A<cổng>&token=<token>
```

Tham số nằm ở đoạn `#` (fragment) để trình duyệt không bao giờ gửi chúng đi; giao diện phải đọc rồi xóa bằng `history.replaceState`, giữ token trong `sessionStorage`. Dừng: Ctrl+C hoặc SIGTERM (uvicorn đóng kết nối, engine dừng phiên đang chạy rồi đóng nhật ký, mã thoát 0). Hợp đồng không có điểm `/shutdown`.

Mọi điểm HTTP kiểm theo thứ tự Host (`127.0.0.1:<cổng>` hoặc `localhost:<cổng>`) → Origin (nếu có: origin của chính engine, hoặc `[web].dev_ui_origin` khi khác rỗng) → `Sec-Fetch-Site` (`cross-site` bị từ chối) → token trong tiêu đề `X-LT-Token`. Sai bất kỳ điều nào: `401 ERR_UNAUTHORIZED`, cùng một thân. Token trong query không được nhận (chỉ điểm form `http_download` dùng query `token`, E-009). `GET` vào đường không thuộc bảng và không mang `X-LT-Token` là điều hướng của trình duyệt: chỉ kiểm Host, phục vụ trang `ui_dist_dir` (SPA: đường không có phần mở rộng trả `index.html`; chưa biên dịch UI thì trả một trang chẩn đoán cố định). `/docs`, `/redoc`, `/openapi.json` luôn 404.

Mã: `cross_cutting/web_server/` (`config.py` cấu hình, `routes.py` bảng tuyến, `guard.py` cổng kiểm, `body.py` đọc yêu cầu, `static.py` trang tĩnh, `app.py` ứng dụng, `launcher.py` ổ cắm/uvicorn/trình duyệt). Main chỉ ráp (`web_command`).

### 15 điểm HTTP của E-007a (lúc đó; nay `ROUTES` trong `routes.py` có 25 dòng HTTP và `WS_ROUTES` có 1 điểm WebSocket, đó là bảng đúng)

| Điểm | Router (phương thức) | Nhãn khai báo |
|---|---|---|
| `GET /session/current` | `translate_live.get_session_state` | 200 |
| `POST /session/start` | `translate_live.start_session` | 200 400 404 409 422 424 503 |
| `POST /session/stop` | `translate_live.stop_session` | 200 400 404 |
| `GET /packs` | `manage_packs.list_installed_http` | 200 |
| `POST /packs/verify` | `manage_packs.verify_installed` | 200 |
| `POST /packs/import` | `manage_packs.import_pack_http` | 200 400 404 422 |
| `POST /packs/upload` (multipart) | `manage_packs.import_pack_upload` | 200 400 422 |
| `POST /packs/remove` | `manage_packs.remove_pack` | 200 400 404 409 |
| `GET /packs/licenses` | `manage_packs.list_licenses` | 200 |
| `GET /settings` | `manage_settings.get_settings` | 200 |
| `PUT /settings` | `manage_settings.save_settings` | 200 400 |
| `GET /glossary` (query) | `manage_glossary.get_glossary_http` | 200 400 |
| `PUT /glossary` | `manage_glossary.save_glossary` | 200 400 |
| `GET /audio/devices` | `inspect_audio_input.list_devices` | 200 |
| `POST /audio/probe` | `inspect_audio_input.probe_device` | 200 400 424 |

Nhãn của Router = mã HTTP cùng số; thân là JSON UTF-8. Nhãn 200 với `ref: none` (`POST /packs/remove`) trả thân JSON `null`; danh sách trả mảng. Lỗi hình dạng vận chuyển (JSON hỏng/NaN/không phải đối tượng, `Content-Type` sai, thân vượt `json_body_max_bytes`, query lặp, thân hay query ở điểm `input: none`, multipart thừa/thiếu/trùng phần hoặc vượt `upload_max_mb`) là `400 ERR_VALIDATION`. Ngoại lệ không bắt được, hoặc nhãn Router trả mà hợp đồng không khai báo: `500 ERR_INTERNAL` "internal error"; stderr chỉ có tên lớp ngoại lệ và `METHOD path`. `POST /session/start` trả `503 ERR_NOT_READY` cho tới khi E-008 nạp hồ sơ máy — đúng hợp đồng.

Không còn điểm `external` nào hoãn: E-008 thêm `/machine/*`, E-009 thêm `/diagnostics/*` (xem "Chẩn đoán (E-009)"). E-007b đã thêm `POST /clock/probe` (điểm HTTP thứ 16) và WebSocket phụ đề, xem mục "WebSocket phụ đề (E-007b)".

### Thêm một điểm giao tiếp HTTP

Thêm một dòng `Route(...)` vào `ROUTES` trong `routes.py` (phương thức, đường dẫn, form, tên Router, tên phương thức, kiểu đầu vào, nhãn khai báo) và đảm bảo Router có phương thức đó; thêm Router mới thì thêm vào `build_web_routers` của Main. `tests/web/test_contract_coverage.py` bắt tuyến dư, tuyến sót (phải xếp vào "đã làm" hoặc "hoãn") và nhãn sai.

### Chạy với giao diện ở máy chủ phát triển khác cổng

Đặt `[web].dev_ui_origin` (ví dụ `"http://localhost:5173"`) trong `configs/engine.toml`. Origin đó được qua cổng kiểm, phản hồi có `Access-Control-Allow-Origin` (+ `Vary: Origin`); `OPTIONS` tiền kiểm (không mang token) chỉ 204 khi Host đúng và Origin đúng bằng nó. Origin khác vẫn 401. Trang phải mang `#api=...&token=...` giống bản engine phục vụ.

### Kiểm thử của làn E-007a

```
engine\.venv\Scripts\python -m pytest engine\tests\manage_settings engine\tests\web engine\tests\main engine\tests\contract\test_manage_settings_contract.py engine\tests\translate_live -q
```

Test máy chủ dùng Router giả (`tests/web/web_support.py`) và `TestClient`; test qua ổ cắm thật dùng uvicorn trong một luồng của test trên cổng 0 (không bao giờ cổng cố định). Test đầu-cuối thật (`e2e`, bỏ qua mặc định) ở `tests/e2e/test_e2e_web.py`, bật bằng `LT_PACKS_DIR`, `LT_PACK_ARCHIVES_DIR`, `LT_MODELS_DIR` như E-006.


## WebSocket phụ đề (E-007b)

Ba điểm của `publish_subtitles` cho giao diện: `WS /ws/subtitles`, `WS-MSG render_ack`, `POST /clock/probe`. Máy chủ chạy uvicorn với `ws="wsproto"` (thuần Python, thư viện `wsproto` ghim trong `requirements.txt`; **không** dùng gói `websockets`). Mã: `cross_cutting/web_server/subtitles_ws.py` (kết nối, vòng gửi, vòng nhận, bảng kết nối), bảng `WS_ROUTES` trong `routes.py`, ráp ở `app.create_app`; Main chỉ trao cùng **một** `PublishSubtitlesRouter` của chuỗi phiên.

### Kết nối

```
ws://127.0.0.1:<cổng>/ws/subtitles?client_id=<id>&last_seq=<n>&token=<token>
```

- Đúng ba khóa, mỗi khóa một lần (thiếu, thừa, trùng: từ chối). `client_id` khớp `^[a-z0-9-]{1,64}$` (giao diện tự sinh khi mở trang); `last_seq` là chữ số thập phân ASCII không dấu, không phần thập phân, 1-18 chữ số.
- Cổng kiểm chạy **trước** khi chấp nhận: Host, Origin, `Sec-Fetch-Site`, token trong query `token`. Sai: bắt tay HTTP **403**, không bản tin nào được gửi và Router không bị `subscribe`. Token không bao giờ vào nhật ký, stderr hay phản hồi (trang web nên dùng `new WebSocket(url)`; trình duyệt không cho đặt tiêu đề tùy ý nên token đi trong query).
- Tham số hỏng (nhãn 400 của hợp đồng): bắt tay HTTP **400** thân `{"code":"ERR_VALIDATION","message":"invalid subscribe_request","details":null}` trước khi chấp nhận (phần mở rộng `websocket.http.response` của uvicorn+wsproto).
- Vượt `[web].ws_max_clients` (16) giao diện khác nhau: đóng trước khi chấp nhận (HTTP 403). Cùng `client_id` nối lại thì **thay** kết nối cũ, không tính thêm.

### Bản tin và mã đóng

Mỗi khung là **một khung văn bản JSON UTF-8** đúng hình `stream_message` (`seq`, `channel`, `engine_wall_ms`, `subtitle`, `notice`), `seq` tăng dần, không nhảy với một giao diện không chậm. Nối lại theo `last_seq` (EXP-004 của `publish_subtitles`): `0` chỉ bản tin mới; còn trong lịch sử thì từ `last_seq+1`, bỏ chữ tạm đã chốt hoặc bị thay; quá cũ hoặc lớn hơn `seq` hiện có thì chỉ câu chốt và bản dịch còn trong lịch sử. Người nhận chậm: hàng đợi giới hạn bỏ chữ tạm cũ, không bao giờ bỏ câu chốt (`queue_replaced` trong nhật ký); người phát không bị chậm.

**Bốn mã đóng lấy từ `shared_values.subtitle_stream_close_codes`** (hợp đồng 1.2.0; `configs/shared_values.toml`, `WebConfig.ws_close_codes`), không còn hằng số ghi tay trong `subtitles_ws.py`. Sau khi đã mở, engine chỉ đóng bằng các mã này; mã khác (ví dụ 1006) nghĩa là mất kết nối. Sai token, Host hay Origin lúc mở là **HTTP 403 không thân** (trước bắt tay), cả khi vượt `ws_max_clients`; lỗi định dạng `subscribe_request` là HTTP 400 có `error_body` — hai loại này không có mã đóng.

| Khóa (`shared_values`) | Mã | Khi nào |
|---|---|---|
| `replaced` | 1000 | cùng `client_id` nối lại; kết nối cũ đóng |
| `engine_stopping` | 1001 | tắt máy chủ (đóng hết trước khi dừng, trong ~0,3 s) |
| `message_too_big` | 1009 | khung nhận vượt `ws_max_message_bytes` (4096) |
| `try_later` | 1013 | gửi một khung quá `ws_send_timeout_s` (5 s): giao diện treo bị đóng |

Cài đặt `subtitle_font_scale` cũng đọc dải từ `shared_values.subtitle_font_scale_range` ({min 0.5, max 3.0}, hai đầu được nhận); `configs.toml` của `manage_settings` không còn `font_scale_min/max` (một nguồn duy nhất).

### `render_ack` (khung văn bản JSON gửi lên)

`{"client_id": <của kết nối>, "session_id": ..., "seq": n, "rendered_wall_ms": ms}`: đúng 4 khóa. Hợp lệ thì ghi **một** sự kiện `ui_rendered` (`stage` `ui`, `count` = `seq`, `peer_wall_ms` = `rendered_wall_ms`, `client_id`). Bản tin sai hình, sai kiểu (`bool` không phải số), `client_id` khác của kết nối, khung nhị phân hay không phải JSON: **bị bỏ**, một dòng stderr `web_server: ignored malformed render_ack` (không kèm nội dung); kết nối vẫn sống. Chỉ khung quá lớn mới đóng kết nối (1009).

### `POST /clock/probe`

Body `{"client_id", "client_wall_ms"}`, trả `{"client_wall_ms": <nguyên văn>, "engine_wall_ms": <đồng hồ hệ thống lúc nhận>}`; sai hình dạng: `400 ERR_VALIDATION`. Mỗi lần gọi ghi `clock_offset_estimated` (`stage` `session`) với `clock_offset_ms = client_wall_ms - engine_wall_ms` và phiên đang mở (hoặc null).

**Hạn chế của `clock_offset_ms`:** ước lượng **một chiều**, gồm cả độ trễ gửi (cỡ ms trên loopback, có thể hàng chục ms khi máy bận); không phải độ lệch đồng hồ chính xác. Chọn lượt tốt nhất (ví dụ độ lệch nhỏ nhất qua nhiều lượt đầu phiên) là việc của bên đọc nhật ký, không phải của engine.

### Nhắc cho giao diện (U-001)

Không giả định `session_ready` đến trước `source_ended` với tệp rất ngắn (F5 của E-006). `client_id` sinh ngẫu nhiên mỗi lần mở trang theo mẫu trên; mở lại trang với `client_id` mới thì nhận như một giao diện mới (dùng `last_seq` đã lưu trong bộ nhớ của thẻ để nối lại).

### Kiểm thử của làn E-007b

```
engine\.venv\Scripts\python -m pytest engine\tests\publish_subtitles engine\tests\web engine\tests\main engine\tests\contract\test_publish_subtitles_contract.py engine\tests\manage_settings engine\tests\translate_live -q
```

Máy khách WebSocket của test (`tests/web/ws_support.py`) là `wsproto` phía khách trên ổ cắm thô, nên đặt được Host/Origin tùy ý; không thêm gói `websockets`. Đầu-cuối: `tests/e2e/test_e2e_subtitles_ws.py` (phần tiến trình thật không cần mô hình; phần phụ đề thật cần `LT_PACKS_DIR`, `LT_MODELS_DIR`). Đo F4: `engine\.venv\Scripts\python engine\tests\publish_subtitles\measure_f4.py`.


## Máy và hiệu chuẩn (E-008)

Ba điểm HTTP mới của `assess_machine`, một của `inspect_hardware`: `GET /machine/hardware`, `POST /machine/assess`, `GET /machine/profile`, `PUT /machine/tier`. `POST /session/start` trả `503 ERR_NOT_READY` cho tới khi hồ sơ máy được áp dụng.

### Đọc phần cứng (`inspect_hardware`, không quyền admin, không mạng)

Mọi lệnh gọi hệ thống nằm sau giao diện probe (`adapters.WindowsHardwareProbe`), test thay bằng probe giả. Nguồn: `sys.getwindowsversion()` (Windows 11 từ bản dựng 22000), `winreg` (tên CPU, WebView2 `pv` ở HKLM `WOW6432Node` rồi HKCU), `ctypes` (`GetLogicalProcessorInformationEx` cho nhân vật lý và luồng logic mọi nhóm bộ xử lý, `GlobalMemoryStatusEx` làm tròn xuống MB, `IsProcessorFeaturePresent(40)` cho AVX2, `GetSystemPowerStatus`), `shutil.disk_usage` trên thư mục dữ liệu gốc. Số thanh RAM: `powershell.exe ... Get-CimInstance Win32_PhysicalMemory`, hạn chờ 8 s (`wmi_timeout_s`), lỗi/hết hạn/đầu ra lạ -> `ram_stick_count = null`, `ram_channel_mode = 'unknown'`, không ném lỗi. Hai thanh chỉ cho biết `dual_or_more` theo SỐ thanh: cắm sai khe vẫn có thể chạy một kênh. Không đọc số seri, tên người dùng, tên máy, địa chỉ MAC. Mỗi lần đọc ghi một `hardware_inspected` với các cờ ngắn (`avx2`, `sticks`, `channel`, `power`, `webview2`).

### Hiệu chuẩn (`translate_live.run_calibration`)

Hai đoạn WAV PCM 16 bit, **một hoặc hai kênh, mọi tần số** (từ E-009b: chủ dự án đặt thẳng tệp thu bằng `dt.py`, 44,1 kHz, không cần đổi tay; `capture_audio` đổi về 16 kHz mono bằng `soxr` và lấy trung bình hai kênh khi phát đoạn, adapter của `translate_live` chỉ kiểm định dạng và đọc độ dài), 10-12 s, **4-5 câu ngắn** (xem "Thu đoạn mẫu" dưới), **do chủ dự án cung cấp** (bản ghi thật, bộ `calibration` của D-1a) đặt ở `engine\calibration\cal_vi.wav` và `cal_en.wav` (tên và mã ngôn ngữ trong `translate_live/configs.toml`). Thiếu: `404 ERR_PACK_MISSING` (`details` chỉ có **tên tệp**, ví dụ `cal_vi.wav`); không phải WAV PCM 16 bit, quá 2 kênh, hỏng hoặc không đủ câu để đo: `422 ERR_PACK_INVALID` (`details` có tên tệp hoặc mã ngôn ngữ của đoạn và lý do ngắn, không đường dẫn đầy đủ). `POST /machine/assess` chuyển nguyên các nhãn này (404, 409, 422; trước E-009b nhãn 422 thành 500). Không bao giờ tự tạo âm thanh. Mỗi đoạn chạy chuỗi thật **theo thời gian thực** (thu tệp hệ số 1.0, nhận dạng và dịch cùng lúc, không phát phụ đề, không ghi chữ): tổng cộng ~28 s mỗi lượt, ~84 s với 3 lượt (E-009c). Đoạn tiếng Việt dịch sang tiếng Anh và ngược lại (ngôn ngữ của đoạn kia). Đoạn không có đường dịch bị bỏ (cảnh báo stderr); không còn đoạn nào: `404`.

Định nghĩa số đo (mỗi đoạn, từ E-009): `finalize_ms` = **giá trị lớn nhất** của (lúc câu chốt tới - lúc thu bắt đầu - `end_stream_ms`), không âm, đồng hồ đơn điệu, làm tròn lên; `translate_ms` = **giá trị lớn nhất** thời gian một lần `translate_sentence`, làm tròn lên. Với <= 19 mẫu, lớn nhất chính là p95 của Bảng 7.2 (ngưỡng giữ nguyên, phép gộp chặt hơn trung vị của E-008). Trước khi thu mỗi đoạn có **một lần dịch khởi động** (câu cố định `calibration_warmup_text` theo ngôn ngữ của đoạn, bỏ kết quả, không đo, không ghi chữ) để lần dịch đầu không mang chi phí nạp nguội vào số đo. Đoạn cho **ít hơn `calibration_min_sentences` (3) câu chốt có chữ** là đoạn mẫu không đủ để đo: `422 ERR_PACK_INVALID`, `details` ghi "đoạn mẫu cần ít nhất 3 câu". `asr_rtf` = giây CPU của **cả tiến trình** trong lúc thu / giây âm thanh. Đó là cận trên của CPU nhận dạng (gồm VAD, thu, dịch cùng lúc), không phải riêng bộ nhận dạng. Hiệu chuẩn và phiên dịch loại trừ nhau: `409 ERR_CONFLICT` cả hai chiều.

**Phép đo nhiều lượt (E-009c, G2).** Phép đo một lượt dao động theo trạng thái máy (thí nghiệm: `results/engine/e009c_calibration_report.md`, công cụ `tests/assess_machine/calibration_experiment.py` và `calibration_analysis.py`). Từ E-009c mỗi đoạn được đo `calibration_passes` (= 3, `translate_live/configs.toml`) lượt, theo thứ tự lượt-chính-trước (vi, en, vi, en, vi, en). Kết quả mỗi đoạn: `finalize_ms` và `translate_ms` = **trung vị của giá trị lớn nhất từng lượt** (làm tròn lên); `asr_rtf` = CPU của mọi lượt / giây âm thanh của mọi lượt; `audio_ms` = độ dài một lượt. Lần dịch khởi động chỉ ở lượt đầu của mỗi đoạn. `calibration_min_sentences` áp cho TỪNG lượt (một lượt thiếu câu: 422). Hình dạng `calibration_result` không đổi. **Thời gian đo máy: ~84 s** (3 lượt x ~28 s) thay cho ~28 s; giao diện đang ghi "20-60 giây" (ghi cho Orchestrator). Thiết lập tiến trình: E-009c không thấy thiết lập nào ổn định hơn; từ E-009e engine tự tắt điều tiết thực thi của chính nó (mục "Tắt điều tiết năng lượng" ngay dưới).

### Tắt điều tiết năng lượng (E-009e, `cross_cutting/process_qos.py`)

**Nguyên nhân.** Khi cửa sổ console chạy engine bị cửa sổ khác che, Windows hạ tốc độ tiến trình (điều tiết thực thi, EcoQoS): nhận dạng tiếng Anh chậm 4-6 lần (`decode_ms` 1100-1800 ms thay cho ~300 ms) và phép đo máy ra `below_minimum` dù máy mạnh. Bằng chứng (chủ dự án, 30/10): cmd bị che chưa có biện pháp là chậm 6/7 lần; tắt điều tiết bằng tay là nhanh 3/3. Chi tiết: `.reviews/audits/engine/audit_engine_session013.md`, mục "Cập nhật 30/10". Công cụ tự động của E-009d không tái hiện được lỗi (`results/engine/e009d_report.md`).

**Biện pháp.** `apply_process_qos(config)` gọi `SetProcessInformation(GetCurrentProcess(), ProcessPowerThrottling = 4, {Version 1, ControlMask EXECUTION_SPEED = 1, StateMask 0})` rồi đọc lại bằng `GetProcessInformation`. `StateMask = 0` là TẮT điều tiết (1 mới là bật). Chỉ Windows; nền khác không làm gì. Không cần admin. Lỗi API chỉ thành đúng một dòng stderr `process_qos: <API> failed, win32 error <mã>`, engine vẫn chạy. Main gọi **đúng một lần** ở mọi chế độ (cli, web, desktop), sau khi đọc cấu hình và TRƯỚC khi dựng Router.

**Cấu hình** (`configs/engine.toml`, mục `[process_qos]`; Main đọc, thiếu hay sai kiểu thì lỗi rõ ràng):

| Khóa | Mặc định | Ý nghĩa |
|---|---|---|
| `enabled` | `true` | `false`: không làm gì |
| `apply_to_parent` | `false` | `true`: áp thêm lên tiến trình CHA, nhưng chỉ khi ảnh của cha (`QueryFullProcessImageNameW`) bằng `sys.executable`. Đó là bộ chuyển tiếp của venv (`.venv\Scripts\python.exe` chạy thông dịch viên thật làm tiến trình con; mã engine chạy ở tiến trình con). Không bao giờ chạm `cmd.exe`, `wt.exe`, `explorer.exe` hay tiến trình khác |

Chưa biết có cần `apply_to_parent` không (phép thử tay đã áp cả hai tiến trình). Dùng giai đoạn 1 (`false`) trước; không đạt thì đổi dòng này thành `true` (không cần sửa mã).

**Kiểm lại bằng tay** (máy thật, cắm sạc): chạy engine bình thường trong cmd (không chạy script tắt điều tiết nào), mở giao diện, bấm "Đo lại máy" nhiều lần: 2 lần hai cửa sổ cạnh nhau, rồi 3 lần với trình duyệt phóng to che cmd, 3 lần với Notepad phóng to che cả hai. Đọc `decode_ms` trung vị của đoạn en trong nhật ký và mức máy. Tiêu chí đạt ở `.plans/engine/session014_plan.md`, Việc 3.

### Cho P-001 / E-010

- Kiểm lại từ `engine.exe` đã đóng gói (PyInstaller onedir): ở đó không có bộ chuyển tiếp của venv, cha là `cmd.exe`/`explorer.exe`, nên `apply_to_parent` không có tác dụng và không cần; chỉ phép áp lên chính tiến trình là việc đáng kiểm (cùng phép đo máy với cửa sổ bị che).
- Chế độ `desktop` (E-010) dùng đúng hàm này qua Main (một lần, trước Router); không viết bản riêng. Cửa sổ pywebview là cửa sổ của chính tiến trình, nên kiểm thêm khi cửa sổ ứng dụng bị che.
- Chưa kiểm trên Windows 10 (chỉ máy Windows 11 của chủ dự án).

### Bản chạy thử `.exe` (P-001a)

- **Đã làm:** `packaging\build_portable.py` (dựng lặp lại được: nguồn từ `git ls-files`, venv dựng riêng ở `E:\LiveTranslate_build\p001a\venv`, PyInstaller 6.22.3 onedir từ `packaging\engine.spec`, `ui\dist` cạnh `engine.exe`, thư mục `data` rỗng, zip di động); `packaging\smoke_portable.py` (kiểm khói hai nơi, một nơi có dấu cách và tiếng Việt có dấu); bộ chạy thử `packaging\portable_kit\`. Lệnh: `py -3.11 packaging\build_portable.py` rồi `py -3.11 packaging\smoke_portable.py`.
- **Main nhận biết đóng băng:** `resolve_base_dirs` trong `main.py`. Frozen: `ENGINE_DIR = sys._MEIPASS` (`_internal`), `REPO_ROOT` = thư mục chứa `engine.exe`; giao diện ở `<thư mục chứa engine.exe>\ui\dist` (`ui_dist_dir = "ui/dist"` không đổi). `engine\calibration\*.wav` bị `.gitignore` nên script chép từ cây làm việc (bắt buộc có).
- **`PyYAML==6.0.3`** đã ghim trong `requirements.txt` (kéo theo bởi `ctranslate2`).
- **Còn lại cho E-010 / P-001:** chế độ `desktop` (pywebview, `native_dialogs`) và `--noconsole` hoặc exe thứ hai (bản này là console: đóng cmd là tắt engine); Inno Setup cài theo người dùng; ký số; kiểm Defender/SmartScreen và Windows 10 trên máy thật; phép đo máy từ `engine.exe` (`POST /machine/assess`) và micro thật.

### Thu đoạn mẫu (`cal_vi.wav`, `cal_en.wav`)

Mỗi đoạn: **10-12 s, 4-5 câu ngắn** (mỗi câu 1-2 s) cách nhau khoảng lặng **~1 s**, giọng tự nhiên, micro gần; định dạng WAV PCM 16 bit, một hoặc hai kênh, tần số bất kỳ (tệp thu thẳng bằng `dt.py` ở 44,1 kHz dùng được; adapter chỉ từ chối bằng `422` khi không phải PCM 16 bit hoặc quá hai kênh). Đọc câu có nghĩa đầy đủ, dứt câu rõ (bộ nhận dạng chốt câu ở chỗ lặng). Một đoạn chỉ có 1-2 câu dài sẽ bị `422`. Đặt ở `engine\calibration\`; tiếng Anh và tiếng Việt cùng quy cách. Bản test đầu-cuối ghép từ `test_wavs` của nhà phát hành (dài tới 15 s vì không có đoạn 10 s đủ ba câu).

### `assess_machine`

- **Khởi động bình thường:** giao diện gọi `POST /machine/assess {"force_recalibration": false}` một lần sau mỗi lần engine khởi động (Main không gọi workflow lúc chạy). Hồ sơ lưu `machine_profile.json` còn hợp lệ (hình dạng đúng, `pack_fingerprint` khớp) thì **không hiệu chuẩn lại nhưng vẫn áp dụng** nó. Đổi tập gói hoặc `force_recalibration: true` thì hiệu chuẩn lại (20-25 s, giao diện nên hiện tiến trình chờ). Hai `assess` đồng thời: một cái chạy, cái kia `409`.
- **`pack_fingerprint`:** sha256 của các dòng `pack_id@version:size_bytes` đã sắp xếp (gói có `integrity != 'failed'`).
- **Số đo gộp:** `measurements` lấy **giá trị xấu hơn** (lớn hơn) của hai đoạn cho từng số.
- **Chọn mức** theo Bảng 7.2: `recommended` khi `finalize_ms <= 1000`, `translate_ms <= 300`, `asr_rtf <= rtf_recommended_max`; `minimum` khi `<= 1500`, `<= 500`, `asr_rtf <= rtf_minimum_max`; còn lại `below_minimum`. **`rtf_*_max` = 1.0 là giá trị của Orchestrator**, không có trong tài liệu, chờ số đo thật (S-002/B-004) hiệu chỉnh. Mọi ngưỡng ở `assess_machine/configs.toml`.
- **Số luồng:** bảng 4.9 cho cận trên mỗi mức; số thật = `min(cận trên, giới hạn R1-R6 của máy)`: nhận dạng 1 luồng khi chạy cùng dịch (`asr_threads_with_mt_cap`), dịch `<= min(3, luồng logic - 1)`. Bộ số luồng ban đầu của hiệu chuẩn là của mức `minimum` trên máy này.
- **Không AVX2:** không hiệu chuẩn (bộ nhận dạng sẽ lỗi); trả `below_minimum`, `tier_source = 'calibration'`, `measurements = null`, kèm `machine_unsupported`.
- **`PUT /machine/tier`:** chọn mức -> `tier_source = 'manual'`, giữ `measurements` và `pack_fingerprint`; `{"tier": null}` -> quay về mức tính từ `measurements` (`409` nếu không có số đo). Chưa có hồ sơ hợp lệ: `409`. Hồ sơ mới chỉ tác dụng với phiên kế tiếp (phiên đang chạy giữ bộ số luồng của nó).

### Mã `advice` cho giao diện (U-004)

| Mã | Khi nào | Nên hiện |
|---|---|---|
| `add_second_ram_stick` | đúng một thanh RAM và tổng RAM <= 8192 MB | Gợi ý lắp thêm thanh RAM thứ hai (kênh đôi nhanh hơn) |
| `use_light_mode` | mức `minimum` mà `finalize_ms` trong 20% dưới ngưỡng 1500 ms | Gợi ý tắt chữ tạm / chọn mức thấp hơn |
| `machine_unsupported` | mức `below_minimum`, hoặc thiếu AVX2, hoặc RAM < 4096 MB | Cảnh báo máy dưới yêu cầu, không hứa chất lượng |
| `plug_in_power` | đang chạy pin | Gợi ý cắm sạc. Engine **không** tự hiệu chuẩn lại khi đổi nguồn điện (tài liệu 02: để phiên bản sau) |

### Kiểm thử của làn E-008

```
engine\.venv\Scripts\python -m pytest engine\tests\inspect_hardware engine\tests\assess_machine engine\tests\translate_live engine\tests\web engine\tests\main engine\tests\publish_subtitles engine\tests\manage_settings engine\tests\contract\test_inspect_hardware_contract.py engine\tests\contract\test_assess_machine_contract.py engine\tests\contract\test_translate_live_contract.py -q
```

Đầu-cuối thật (cần gói và mô hình; đoạn hiệu chuẩn ghép và cắt 15 s từ `test_wavs` của nhà phát hành vào thư mục tạm, không đụng `engine\calibration\`): `$env:LT_PACKS_DIR="E:\LiveTranslate_models\packs"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"` rồi `engine\.venv\Scripts\python -m pytest engine\tests\e2e -m e2e -s -q`. Phép đo cần máy yên: đừng chạy việc nặng khác.

## Chẩn đoán (E-009)

Hai điểm: `POST /diagnostics/export` (`export_diagnostics.export_bundle`, nhãn 200 400) và `GET /diagnostics/download` (`download_bundle`, form `http_download`, nhãn 200 400 404). Hạ tầng web: bảng `ROUTES` có 22 dòng lúc E-009 (nay 25); ở điểm tải về **token đi trong query `token`** (không có tiêu đề `X-LT-Token`), cổng kiểm bỏ `token` khỏi query trước khi trao phần còn lại cho Router; thân 200 là `application/zip` với `Content-Disposition: attachment; filename="<tên>"`.

**Gói là một zip, chỉ hai loại nội dung:**

| Tệp trong zip | Nguồn |
|---|---|
| `logs/<tên tệp gốc>.jsonl` | mọi tệp `*.jsonl` trong `log_dir` (nhật ký tiến trình `engine-*.jsonl` và nhật ký phiên `s*.jsonl`) |
| `settings.json` | `manage_settings.get_settings_local` (đúng các khóa của `user_settings`: 9 lúc E-009, nay 13) |

**Không có trong gói (quy ước 6):** âm thanh; chữ nhận dạng và bản dịch — mọi trường `text` của mọi dòng nhật ký thành `null`, **kể cả phiên đo** (`log_text = true`); token; hồ sơ máy và báo cáo phần cứng; gói mô hình; đường dẫn tới dữ liệu người dùng ngoài những gì nhật ký/cài đặt vốn có. Dòng nhật ký không phải đối tượng JSON hợp lệ (hỏng, dở dang vì phiên đang ghi, có `NaN`) bị **bỏ**, không chép thô; số dòng bỏ in một dòng stderr (không có nội dung).

**Giới hạn:** tổng cỡ gốc (chưa nén) của nhật ký gom vào gói <= `max_bundle_bytes` (200 MB), tệp mới nhất (thời điểm sửa) trước; tệp không vừa phần còn lại thì lấy **phần cuối** của nó (cắt ở ranh giới dòng) rồi dừng. Phiên đang chạy vẫn xuất được (chỉ đọc tới cỡ lúc liệt kê).

**Tên và nơi lưu:** `diagnostics-<yyyymmddThhmmss UTC>-<4 hex>.zip` trong `exports_dir` (chế độ web), ghi nguyên tử (tệp tạm cùng thư mục + `os.replace`); sau mỗi lần xuất giữ `keep_bundles` (5) gói mới nhất (gói vừa tạo luôn được giữ), không đụng tệp khác trong `exports_dir`. `target_path` khác `null` ở chế độ web: `400 ERR_VALIDATION` "target_path is only accepted in desktop mode" (Main trao cờ `accept_target_path`, mặc định false; E-010 bật ở desktop). Tải về: `file_name` phải khớp ĐÚNG `bundle_name_pattern`, sai (`..`, `/`, `\`, `%2f` giải mã, NUL, tên lạ) -> `400`; đúng mẫu mà không có tệp -> `404 ERR_NOT_FOUND`. Cả gói nằm trong bộ nhớ khi tải (hợp đồng ghi nội dung là `bytes`; trần 200 MB của nhật ký giữ đỉnh chấp nhận được, zip nén nhỏ hơn nhiều).

**Sự kiện nhật ký (E-009b, hợp đồng 1.2.0):** mỗi lần xuất **thành công** ghi đúng một `machine.diagnostics_exported` (`count` = `files_included`, `detail` = `bytes=<size_bytes>`), **sau** khi zip đã ghi nguyên tử; không tên tệp, không đường dẫn, không chữ. Xuất lỗi thì không có sự kiện; lỗi ghi nhật ký không làm hỏng việc xuất (một dòng stderr cảnh báo, không nội dung). Dòng stderr `bundle exported` của E-009 đã bỏ. Sự kiện nằm trong nhật ký **sau** gói vừa tạo (gói không chứa chính sự kiện của nó). Tải về (`GET /diagnostics/download`) không ghi sự kiện.

### Nhãn lỗi cho U-004 (giao diện chẩn đoán)

| Điểm | Nhãn | `code` | Khi nào | Nên hiện |
|---|---|---|---|---|
| `POST /diagnostics/export` | 400 | `ERR_VALIDATION` | thân sai hình dạng; `target_path` khác `null` (ở chế độ web luôn không hợp lệ: giao diện web luôn gửi `null`) | Lỗi nội bộ của giao diện, không cho người dùng sửa |
| `POST /diagnostics/export` | 500 | `ERR_INTERNAL` | không đọc được cài đặt, đĩa đầy/ghi lỗi | "Không tạo được gói chẩn đoán" + thử lại |
| `GET /diagnostics/download` | 400 | `ERR_VALIDATION` | tên không khớp mẫu | Lỗi nội bộ (giao diện lấy tên từ `zip_path` của lần xuất, không tự gõ) |
| `GET /diagnostics/download` | 404 | `ERR_NOT_FOUND` | gói đã bị xóa (giữ 5 gói mới nhất) | "Gói không còn, hãy xuất lại" |
| cả hai | 401 | `ERR_UNAUTHORIZED` | thiếu/sai token, Host hay Origin lạ | Như mọi điểm khác |

Giao diện tải bằng liên kết `GET /diagnostics/download?file_name=<tên>&token=<token>` (điều hướng/`<a download>`), tên lấy từ phần tên tệp cuối của `zip_path`.

## Đưa engine lên hợp đồng 1.2.0 (E-009b)

### Danh sách micro (`inspect_audio_input`)

`GET /audio/devices` chỉ trả thiết bị có `max_input_channels >= 1`, `host_api` thuộc `listed_host_apis = ["MME", "Windows WASAPI"]` (đúng chuỗi `sounddevice` trả; `configs.toml` của workflow) và tên **không** bắt đầu bằng `@` (đường dẫn thiết bị thô như `@System32\drivers\...`). Không lọc theo tên khác: tên đổi theo ngôn ngữ Windows (cũng không loại "Microsoft Sound Mapper" hay "Stereo Mix"). `POST /audio/probe` với thiết bị ngoài danh sách là `424 ERR_DEVICE_UNAVAILABLE` (nhãn đã có), kể cả khi thiết bị đó là mặc định nhưng bị lọc. **`capture_audio` không đổi**: thiết bị đã lưu trong cài đặt mà nay bị lọc thì thu âm vẫn tìm theo tên + host API như trước, giao diện nên để người dùng chọn lại khi tên không còn trong danh sách.

### `glossary_enabled`

`ManageSettingsRouter` do `build_pipeline_routers` dựng (nên `engine replay` cũng có), `build_web_routers` dùng lại đúng đối tượng đó. `TranslateTextRouter` nhận `settings_lookup` (`get_settings_local`) và đọc cờ **đúng một lần** ở `begin_translation`: `false` thì không gọi `glossary_lookup`, không đọc bộ thuật ngữ mặc định của gói, không có ký hiệu giữ chỗ nào cho tới `end_translation` (hiệu chuẩn cũng theo cờ vì đi qua cùng `begin_translation`). Nhãn khác 200, giá trị không phải bool hay ngoại lệ: coi như `true`, một dòng stderr không chứa chữ. Đổi cài đặt giữa phiên không tác dụng với phiên đang chạy; phiên sau theo cài đặt mới.

### Gói đang dùng (409)

`translate_live.get_packs_in_use` trả `pack_ids` của tuyến (VAD, ASR, mọi chặng dịch) của phiên đang chạy (từ lúc có tuyến tới lúc phiên kết thúc hẳn, kể cả đang dừng), của lần hiệu chuẩn đang chạy, rỗng khi không có. Main nối nó vào `ManagePacksService` (như `glossary_lookup`). `POST /packs/remove` và hai điểm nhập (`POST /packs/import`, `POST /packs/upload`) hỏi **ngay lúc** thao tác: `pack_id` nằm trong danh sách thì `409 ERR_CONFLICT`, `message` "pack in use by the running session", `details` = `pack_id`, không đổi gì trên đĩa. Nhập gói **mới** vẫn được khi có phiên. Nhập hỏi hai lần (sau khi đọc manifest, và ngay trước khi đổi tên thư mục). Lối vào lỗi (nhãn khác 200) là `500`, không đoán là "không dùng". `engine import-pack` (cli) không có phiên nên không bao giờ 409.

### Thông báo `session_stopped`

Khi `stop_session` dừng một phiên đang chạy (`ended_reason = user_stop`), `translate_live` phát `session_notice {level: "info", code: "session_stopped", detail: null, stream_ms}` đúng một lần, **sau** bản tin phụ đề cuối của phiên (mọi bản dịch đã xả) và **trước** khi `stop_session` trả (và trước `session_end` trong nhật ký). `stream_ms` = vị trí **đầu** khối âm thanh cuối đã xử lý (`(chunks_total - 1) * chunk_ms`), `null` nếu chưa có khối nào. Không phát khi phiên kết thúc vì `source_ended` hay lỗi.

### `session_started.log_text`

Mang đúng `log_text` của `session_request` (có ở `POST /session/start` và `GET /session/current`). Phiên tệp (`engine replay`, `replay-web`) không có `session_started` (không có hồ sơ máy nên không có `tier`): `GET /session/current` trả `current: null` kể cả khi đang chạy.

### Bảng nhãn cho U-004

| Điểm | Nhãn | `code` | `details` / ghi chú | Nên hiện |
|---|---|---|---|---|
| `POST /machine/assess` | 404 | `ERR_PACK_MISSING` | tên tệp đoạn thiếu, ví dụ `cal_vi.wav`; hoặc thiếu gói để dịch | "Thiếu đoạn mẫu / gói: cài lại" |
| `POST /machine/assess` | 409 | `ERR_CONFLICT` | đang có phiên, hiệu chuẩn hay lệnh `replay-web` giữ chỗ | "Đang bận" |
| `POST /machine/assess` | **422** | `ERR_PACK_INVALID` | tên tệp/ngôn ngữ của đoạn và lý do ngắn (không PCM 16 bit, quá 2 kênh, hỏng, dưới 3 câu có chữ); không đường dẫn | "Đoạn mẫu hỏng: cài lại bản chuẩn" |
| `POST /packs/remove` | **409** | `ERR_CONFLICT` | `message` "pack in use by the running session", `details` = `pack_id` | "Gói đang được phiên dùng: dừng phiên trước" |
| `POST /packs/import`, `POST /packs/upload` | **409** | `ERR_CONFLICT` | như trên (nhập đè gói đang dùng) | như trên |
| `POST /session/start` | 409 | `ERR_CONFLICT` | cũng khi `replay-web` đang giữ chỗ (409 thắng 503 "chưa có hồ sơ máy") | |
| `GET /session/current` | 200 | | `current.log_text` (mới); `active: true, current: null` khi `replay-web` chờ giao diện **và suốt phiên tệp** (phiên tệp không có `session_started`: tier `none` không thuộc `tier_name`) | |

Thứ tự `session_stopped`: bản tin phụ đề cuối -> `notice session_stopped` -> `POST /session/stop` trả 200. Bốn mã đóng WebSocket: 1000 `replaced`, 1001 `engine_stopping`, 1009 `message_too_big`, 1013 `try_later` (xem "Bản tin và mã đóng"). Mở WebSocket sai token/Host/Origin: HTTP **403** không thân (trình duyệt chỉ thấy "không kết nối được").

## `engine replay-web` (cho bench)

Bench (B-004) dùng lệnh này để đo độ trễ tới lúc **một giao diện thật vẽ**. Chế độ cli, máy chủ web thật, không trình duyệt:

```
engine --mode cli [--data-root D] replay-web --input <web_replay_order.json> --ready-file <đường dẫn tuyệt đối>
```

Đơn (`--input`, đúng ba khóa): `{"session": <file_session_request>, "ui_wait_ms": 1000..600000, "ui_linger_ms": 0..60000}` (miền ở `translate_live/configs.toml`). `--ready-file` bắt buộc: **đường dẫn tuyệt đối**, thư mục cha có sẵn, tệp **chưa tồn tại** (có rồi: 400, không ghi đè). Cờ thiếu, lạ, `--port`, `--no-browser`, đơn sai: **400** (mã thoát 2), trước khi mở máy chủ.

Thứ tự (R3): (1) kiểm cờ và đơn; (2) dựng Router như chế độ web (cùng đối tượng với chuỗi phiên); (3) mở máy chủ (cùng `create_app`, `127.0.0.1`, cổng ngẫu nhiên, token mới, mọi luật token/Host/Origin giữ nguyên, **không mở trình duyệt, không in địa chỉ**); (4) chờ máy chủ nhận kết nối tối đa `[replay_web].server_start_timeout_s` (30 s) — quá hạn: 500, không ghi tệp; (5) ghi `{"ui_url": "<url>"}` vào `--ready-file` (tệp tạm cạnh nó rồi `os.replace`, UTF-8, đúng một khóa); (6) `translate_live.run_web_file_session` trên luồng chính; (7) khi nó trả: máy chủ tắt (mọi WebSocket đóng **1001**), chờ tắt xong (`server_stop_timeout_s` 10 s); (8) xóa `--ready-file` nếu còn (cả khi lỗi/Ctrl+C); (9) in **một** dòng JSON kết quả ra stdout (sau khi máy chủ đã tắt) rồi thoát. `ui_url` có dạng `http://127.0.0.1:<cổng>/#api=<...>&token=<...>`; **token không bao giờ ra stdout, stderr hay nhật ký** — chỉ đi qua tệp sẵn sàng (chứa token: bên đọc xóa sau khi đọc; bên mở trang có thể thêm khóa `view` vào fragment).

`run_web_file_session` (R4): **giữ chỗ phiên ngay khi được gọi** — `POST /session/start` và `POST /machine/assess` trả 409, `GET /session/current` trả `{"active": true, "current": null}` — rồi `publish_subtitles.wait_for_subscriber({timeout_ms: ui_wait_ms})`. Không giao diện nào trong hạn: nhả chỗ, `503 ERR_NOT_READY` (`details` "no UI connected within ui_wait_ms"), mã thoát 8. Có giao diện: chạy phiên tệp bằng **đúng đường mã của `engine replay`** (tuning tường minh, không cần hồ sơ máy, `tier=none`, cùng nhật ký), phiên xong thì giữ chỗ và máy chủ thêm `ui_linger_ms` (để `render_ack` cuối tới) rồi trả `session_summary`. `POST /session/stop` giữa chừng dừng phiên như thường (`user_stop`, có `session_stopped`). Trong lúc phiên chạy, gỡ/nhập đè gói của nó là 409. Phiên tệp của `replay-web` không có `session_started` (tier `none` không thuộc `tier_name`), nên `GET /session/current` là `{active: true, current: null}` suốt phiên, không chỉ lúc chờ giao diện.

`wait_for_subscriber` (R5): giao diện phải **vừa đang kết nối** (`WS /ws/subtitles`) **vừa đã hỏi giờ** (`POST /clock/probe`) ít nhất một lần (thứ tự bất kỳ). Trả giao diện kết nối sớm nhất thỏa điều kiện kèm `clock_offset_ms` của lượt hỏi gần nhất của nó. Chờ bằng `threading.Condition` (không vòng chờ bận, không giữ khóa của đường phát). Lượt hỏi giờ diễn ra **trước** phiên nên sự kiện `clock_offset_estimated` có `session_id = null` và nằm ở tệp nhật ký tiến trình (`engine-*.jsonl`), không ở tệp của phiên; bench đọc cả hai.

Mã thoát (R7, bảng `[cli_exit_codes]`): 200 -> 0; 400 -> 2; 404 -> 3; 422 -> 5; 424 -> 6; 503 -> 8; lỗi khác -> 1. Số đo thời gian khởi động (máy phát triển: i5-12450HX, Windows 11, Python 3.11.9, máy yên, 5 lần): từ lúc chạy lệnh tới khi tệp sẵn sàng xuất hiện **1,31-2,11 s** (trung vị 1,50 s); đây là phần nạp thư viện và dựng Router, máy chủ tự nó nhận kết nối trong vài chục ms sau đó. Phiên thật tệp 14,7 s ở hệ số 1,0 cho `source_ended` sau ~16 s.

Kiểm thử: `tests/main/test_main_replay_web.py` (máy chủ thật, Router phát phụ đề thật, Router phiên giả), `tests/translate_live/test_translate_live_e009b.py`, `tests/publish_subtitles/test_wait_for_subscriber.py`; đầu-cuối mô hình thật vi->en và vi->vi: `tests/e2e/test_e2e_replay_web.py` (cần `LT_PACKS_DIR`, `LT_MODELS_DIR`).

## Kiểm tay micro (M2, chủ dự án làm trên Windows)

Phần tự động (M1, `tests/web/test_mic_notices_ws.py`) chứng minh các thông báo micro tới giao diện đúng thứ tự, đúng mức, đúng hình `session_notice` và `mic_lost` không dừng phiên. Phần cần phần cứng thật:

1. Mở engine web (`engine\.venv\Scripts\python engine\main.py`), bắt đầu phiên bằng micro USB, nói vài câu.
2. **Rút micro USB giữa phiên:** giao diện phải nhận thông báo `mic_lost` (mức `warn`), phiên vẫn "đang chạy". **Cắm lại:** nhận `mic_recovered` (mức `info`), nói tiếp thì phụ đề chạy tiếp.
3. **Tắt quyền micro của Windows** (Cài đặt > Quyền riêng tư > Micrô) rồi gọi `POST /audio/probe` với thiết bị đó: trả `200` với `status = "open_failed"` (thiết bị có nhưng không mở được; thiết bị không còn trong danh sách mới là `424`).
4. Ghi kết quả (đã thấy / không thấy từng thông báo) vào báo cáo phiên.

## Đường dẫn có dấu (E-009f)

`sentencepiece` trên Windows không mở được đường dẫn không ASCII, nên `Ct2Translator.load` đọc `.model` bằng Python và nạp bằng `model_proto` (bytes). Kiểm: `tests/translate_text/test_translate_text_spm_bytes.py` (giả + mô hình thật, `-m models`) và `tests/e2e/test_e2e_accented_path.py` (`import-pack` và `replay` vi->en, en->vi dưới `data_root` có dấu và dấu cách, `-m e2e`, chỉ Windows).

## Chế độ desktop (E-010)

Chạy: `engine\.venv\Scripts\python engine\main.py --mode desktop [--data-root DIR]`. Một cửa sổ pywebview (WebView2) hiện giao diện `ui\dist`; không mở trình duyệt, không cần cmd. Workflow giữ nguyên; chỉ Main và hạ tầng cắt ngang đổi.

- **Ráp (Main, `desktop_command`):** cùng `build_web_routers` như `web` nhưng `accept_target_path=True` (đường dẫn từ `pick_save_path` đi vào `export_diagnostics` như dữ liệu từ end_user). Máy chủ uvicorn chạy ở luồng nền (`launcher.start_background_server`), cửa sổ ở luồng chính (pywebview bắt buộc). URL trang giống `web`: `http://127.0.0.1:<cổng>/#api=...&token=...`. Bảng `[desktop]` và `[native_dialogs]` của `engine.toml` (kích thước cửa sổ không lưu giữa các lần chạy).
- **Vòng đời (`cross_cutting/desktop_shell/services.py`, `run_desktop`):** khóa một bản chạy → kiểm WebView2 → máy chủ nền → luồng canh → cửa sổ. Đóng cửa sổ: `server.stop` (WebSocket đóng 1001, chờ tối đa `WS_CLOSE_WAIT_S`), rồi `launcher.stop_active_session`, thoát 0. Máy chủ nền chết hay lỗi sau khi cửa sổ đã hiện: đóng cửa sổ, thoát `exit_code_shell_failed` (10).
- **Một bản chạy:** mutex tên `Local\LiveTranslate.Desktop.<16 hex băm data_root đã giải quyết>`. Bản thứ hai cùng `data_root` hiện `MessageBoxW` (`instance_busy_message`) rồi thoát 11. Khác `data_root` chạy song song. Chỉ `desktop` dùng mutex.
- **Lùi về web:** thiếu WebView2 Runtime (Registry EdgeUpdate, chỉ đọc), hoặc pywebview ném lỗi / trả về mà cửa sổ chưa từng hiện → tắt máy chủ nền, chạy `launcher.run_web` (mở trình duyệt mặc định) với CÙNG Router; một dòng stderr (nếu có stderr). Lỗi sau khi cửa sổ đã hiện không lùi (tránh hai giao diện). `gui='edgechromium'` bị ép, nếu không pywebview tự lùi sang mshtml (IE) và giao diện không chạy.
- **Cầu nối (`cross_cutting/native_dialogs/`):** `NativeDialogsBridge` là `js_api`, công khai đúng ba phương thức `pick_pack_archive`, `pick_save_path(suggested_name)`, `open_system_settings(target)`; mọi thứ khác gạch dưới đầu (pywebview phơi MỌI thuộc tính công khai, kể cả đối tượng lồng nhau). Trả `{path}` (hủy: `path: null`), `null` cho `open_system_settings`; lỗi là `error_body` (đầu vào sai `ERR_VALIDATION`, bất ngờ `ERR_INTERNAL` chỉ kèm tên lớp). Hộp thoại thật đứng sau `DialogBackend` (test thay bằng giả).
- **Dữ liệu WebView2:** `storage_path = <data_root>/webview2` (pywebview dùng đúng thư mục này làm UserDataFolder). Sau chạy thật không có gì mới ở `%LOCALAPPDATA%`.
- **Không có stdout/stderr (đóng băng không cmd):** mọi ghi chữ qua `cross_cutting/safe_io.py`; uvicorn đặt `use_colors=False` (nếu không nó gọi `sys.stdout.isatty()` trên `None`).
- **CHƯA khóa điều hướng (Việc 4.3, dừng báo Orchestrator):** pywebview 6.2.1 không có móc hủy `NavigationStarting` và nạp `js_api` vào mọi trang trong cửa sổ, không tách theo nguồn. Đã làm phần pywebview cho phép: `debug=False` (tắt công cụ nhà phát triển, menu chuột phải, phím tắt trình duyệt), `OPEN_EXTERNAL_LINKS_IN_BROWSER=True` (cửa sổ mới → trình duyệt mặc định). Điều hướng cùng cửa sổ (liên kết không `target`, `location=`) tới nguồn khác vẫn tải trong cửa sổ và nhận cầu nối.
- **Kiểm thử:** `tests/native_dialogs`, `tests/desktop` (cửa sổ/máy chủ/mutex giả; mutex thật và Registry thật chỉ trên Windows); chạy thật: `$env:LT_DESKTOP_E2E='1'; engine\.venv\Scripts\python -m pytest engine\tests\e2e\test_e2e_desktop.py -m e2e -s -q` (mở một cửa sổ thật ~15 s).

### Cho P-002 (đóng gói cửa sổ)

- Thêm `pywebview` (và `webview.platforms.edgechromium`, `webview.platforms.winforms`, `clr_loader`, `pythonnet`) vào `engine.spec` ẩn import; kèm DLL của `webview\lib` (`Microsoft.Web.WebView2.*.dll`) và của pythonnet (`Python.Runtime.dll`); PyInstaller có hook `webview/__pyinstaller`. Kiểm bằng bản đóng băng thật.
- Tệp thực thi cửa sổ: `console=False` (stdout/stderr là `None`; đã an toàn). Cần `--mode desktop` làm mặc định của tệp này (hiện mặc định là `web`).
- Giấy phép gói mới: `results/engine/e010_licenses.md`.

## Bộ nhớ (E-009g)

**Kết luận (đo trên máy 32 GB, CPU i5-12450HX, 12 luồng logic):** working set của engine ≈ 1,3 GB (đỉnh ≈ 1,92 GB), nhưng private/commit ≈ 3,55 GB (đỉnh 4,13 GB). Phần chênh ≈ 2,2 GB là commit **chưa vào working set**. ≈ 2,1 GB trong đó do **CTranslate2 nạp mô hình dịch** (≈ 132 khối ~12 MB, chỉ ~10 % vào working set; không đổi theo số luồng hay compute type) và ≈ 350 MB là đệm 32 MB mỗi luồng của OpenBLAS (numpy). Thay đổi duy nhất đã áp dụng: `main.py` đặt `OPENBLAS_NUM_THREADS=1` trước khi import numpy (`setdefault`, ghi đè được): −350 MB private/commit, working set không đổi, độ trễ dịch và bản dịch không đổi. Chi tiết, số đo và các phương án đã loại: `results/engine/e009g_attribution.md`.

**Chạy bộ đo** (công cụ phát triển, không vào bộ cài; thư mục dữ liệu tạo riêng trong `--work-dir`, không chạm `data_root` thật):

```
engine\.venv\Scripts\python engine\tests\memprobe\memprobe_run.py --work-dir <D> --packs-dir <thư mục .zip gói> --models-dir <thư mục test_wavs> --label <tên> --out results\engine\e009g_<tên>.jsonl --runs 3 [--no-assess] [--cache-max 1] [--env KEY=VAL] [--asr-threads N --mt-threads N --partials 0|1 --tier T]
engine\.venv\Scripts\python engine\tests\memprobe\memprobe_report.py results\engine\e009g_<tên>.jsonl     # cần PYTHONUTF8=1 trên console cp1258
```

Mốc m0-m7 (listening, nạp nhận dạng vi + dịch, giữa phiên vi→en, nạp nhận dạng en, giữa phiên en→vi, nghỉ 30 s, sau đo máy). JSONL: `sample` mỗi giây (tổng cây tiến trình), `milestone` (kèm quét vùng nhớ bằng `VirtualQueryEx`/`QueryWorkingSetEx`), `peaks`. Hồ sơ máy được ghim lại trước mỗi lượt (m7 hiệu chuẩn lại và ghi đè). "Ngoài working set" = chưa chạm HOẶC đã bị cắt; API không phân biệt.

## Ghép câu theo nghĩa (E-027, hợp đồng 2.6.0, cờ `sentence_assembly`)

Chỉ chạy khi `recognition_begin.punct_pack` khác null (tức cờ `sentence_assembly` bật và có gói `punct` cho ngôn ngữ của làn). Cờ tắt: đường cũ, y hệt 4.0.x (`tests/recognize_speech/test_flag_off_equivalence.py`, golden sinh trên cây 4.0.x).

- Logic thuần ở `recognize_speech/entities.py`: `SentenceAssembler` (sổ từ + bốn quy tắc nghĩa / lặng có mô hình xác nhận / độ dài / xả của S-024b), `ledger_words` (bỏ dấu, chữ hoa), `render_sentence`, `interpolate_position`. Mô hình dấu câu ONNX ở `adapters.OnnxPunctuator.predict`.
- Điều phối ở `services._Run`: chữ tạm ổn định + câu ASR đã chốt vào sổ; mỗi **câu** nhận một `segment_id` (bộ đếm sẵn có của phiên) ở lần chữ tạm đầu tiên và giữ qua nhiều đoạn ASR; khung ra vẫn là `partial_segment`/`final_segment`.
- Tham số (`recognize_speech/configs.toml`): K = 2, θ = 0,7, `Y_max` = 3000 ms, N = 60, W = 64. Sự kiện mới: `commit.sentence_committed`, `commit.punct_applied`.
- Mặc định BẬT từ E-030 (`environment_config.sentence_assembly = true` trong `engine.toml`); tắt bằng `LT_SENTENCE_ASSEMBLY=0`. Thiếu gói punct thì engine vẫn chạy không có dấu câu. Đối chiếu với mô phỏng: `tests/recognize_speech/test_assembler_vs_simulation.py` (`-m models`); `engine replay` thật: `tests/e2e/test_replay_sentence_assembly.py` (`-m e2e`). Chi tiết ở `results/engine/e027_report.md`.
