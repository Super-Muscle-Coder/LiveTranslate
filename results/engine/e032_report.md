# E-032 — dọn dẹp engine (đợt 94, 27/11/2026)

Plan `.plans/engine/session042_plan.md`, quy tắc `.plans/v5/cleanup_policy_v5.md`. Hợp đồng 2.8.0. Không đổi hành vi.

## 1. Kiểm kê

| Đường dẫn | Loại | Bằng chứng | Đề xuất / kết quả |
|---|---|---|---|
| `cross_cutting/web_server/launcher.py` `import sys` | import thừa | quét AST import không dùng (script ở scratchpad); `grep \bsys\b` trong tệp: 1 chỗ (chính dòng import); test không tham chiếu `launcher.sys` | **Xóa** (đã làm) |
| `launcher.py` `LISTEN_BACKLOG` | hằng chết | tìm `\bLISTEN_BACKLOG\b` trong engine, bench, packaging, scripts, ui/src: 1 chỗ (định nghĩa); `bind/listen` không dùng | **Xóa** (đã làm) |
| `workflows/capture_audio/services.py` `import math` | import thừa | quét AST; `grep math` trong tệp: 1 chỗ | **Xóa** (đã làm) |
| `workflows/translate_live/services.py` `import copy` | import thừa | quét AST; `grep copy` : 1 chỗ | **Xóa** (đã làm) |
| `translate_live/services.py` `PackRoute` (import) | import thừa | chỉ 1 chỗ trong tệp; test không import `PackRoute` từ `services`; lớp vẫn dùng ở `entities.py` | **Xóa import** (đã làm) |
| `translate_live/services.py` dòng 155, 158 (checkpoint) | chú thích sai | "mặc định false" đã đổi thành true ở engine.toml từ E-030; đường dẫn test bị mất `\t` thành "ranslate_live est_" | **Sửa** (đã làm) |
| `cross_cutting/web_server/routes.py` `FORM_WEBSOCKET`, `FORM_WS_MESSAGE` | hằng không tham chiếu | 1 chỗ mỗi hằng; là từ vựng dạng route (test dùng chuỗi `"websocket"`/`"ws_message"` theo hợp đồng) | **Giữ, nghi ngờ** |
| `manage_settings/entities.py` `SETTINGS_KEYS_ADDED_IN_V2` | hằng không tham chiếu | 1 chỗ; anh em `..._V2_7` có dùng | **Giữ, nghi ngờ** (thông tin tương thích tệp cũ) |
| `recognize_speech/entities.py` `MODE_STREAMING` | hằng không tham chiếu | 1 chỗ; hai hằng cùng nhóm có dùng | **Giữ, nghi ngờ** (từ vựng của `commit_mode`) |
| `print(` gỡ lỗi | log gỡ lỗi | `grep \bprint\(` trong `main.py`, `workflows/`, `cross_cutting/`: 0 chỗ. Các `print` đều nằm ở `engine/tests` (e2e, spike, g0/g1, assess_machine) là đầu ra chủ ý của công cụ đo | Không có gì để xóa; công cụ đo giữ (mục 3 của quy tắc) |
| Tệp `*.bak`/`*.orig`/thư mục rỗng | tệp thừa | chưa quét riêng ngoài `git ls-files` (không thấy tên như vậy khi quét BOM) | Không thấy |
| Phụ thuộc thừa | báo | xem mục 2b | Chỉ báo |

Mã bị chú thích bỏ: chưa quét toàn bộ có hệ thống (xem "chưa kiểm").

## 2. Rà khung K1–K12

| # | Áp cho | Cách rà | Kết quả | Xử lý |
|---|---|---|---|---|
| K1 | có | `grep` import `from ..`/`workflows.` giữa các workflow | Không có import chéo | Không |
| K2 | không (ui) | — | — | — |
| K3 | có | `grep CHECKPOINT-` mỗi `services.py` | 13/13 workflow có khối (`===WCA-CHECKPOINT-START===` … `-END===`; 14 thư mục con kể cả `__pycache__`). Đã sửa 2 dòng lỗi thời ở translate_live. Chưa đọc từng khối đối chiếu 2.8.0/E-031 | Sửa nhỏ; phần còn lại ghi "chưa kiểm" |
| K4 | có | chạy bộ `tests/contract` và `tests/web/test_contract_coverage.py` trong ba lần chạy đầy đủ | Xanh | Không tìm thêm chỗ chưa phủ |
| K5 | có | đối chiếu từng khóa `engine.toml` với chỗ đọc trong `main.py`, `workflows`, `cross_cutting` | Không thấy khóa `engine.toml` nào không được đọc. Chưa đối chiếu `configs.toml` của từng workflow | Không |
| K6 | có | `grep ["'](vi\|en\|ru\|de)["']` trong mã sản phẩm | 1 chỗ: `cross_cutting/web_server/static.py:20` `lang="vi"` trong trang HTML dự phòng (nội dung trang, không phải nhánh xử lý) | Ghi nhận, không sửa |
| K7 | có | liệt kê mọi `open(...w)`, `fdopen`, `write_text/bytes`, `.write(` | Chỉ ghi: cài đặt, glossary, gói, event_log, gói chẩn đoán, `translate-text output_path` (ngoại lệ quy ước 6), main.py:844 (tệp tạm). Không thấy ghi âm thanh/chữ ngoài các đường đó; quy tắc `text` của event_log do test hợp đồng giữ | Không có vi phạm |
| K8 | có | `grep 0.0.0.0\|host=\|bind(` | Chỉ `sock.bind((LOOPBACK, port))` với `LOOPBACK="127.0.0.1"`; `0.0.0.0` chỉ là chuỗi phiên bản `EMPTY_VERSION`. Chưa liệt kê từng route kèm chỗ kiểm token/Host/Origin (test `tests/web` phủ, xanh) | Không có vi phạm |
| K9 | không (ui) | — | — | — |
| K10 | có | `grep skip` trong `engine/tests`; `-rs` của ba lần chạy | Mọi skip có lý do còn đúng: 3 skip cố định (cần micro thật `LT_HARDWARE_TESTS`, cửa sổ thật `LT_DESKTOP_E2E`); còn lại là skipif Windows hoặc thiếu `LT_PACKS_DIR`/`LT_MODELS_DIR`. Chưa dò test trùng lặp và chú thích test nhắc phiên bản cũ ngoài danh sách I-001 | Không xóa; phần I-001 xem mục 4 |
| K11 | có | đọc `README_dev.md` mục chạy test | Thiếu hướng dẫn chạy toàn bộ với thư mục gói gộp và cảnh báo không chạy song song/đóng app đã cài | **Đã thêm** 1 đoạn (sau khối e2e). Chưa làm theo README trên máy một lần từ đầu (venv) |
| K12 | có | đọc 3 byte đầu mọi tệp `.toml/.json/.yaml/.yml/.py/.md/.txt` do git theo dõi dưới `engine/` | Không có BOM | Không |

### 2b. Phụ thuộc (chỉ báo, không sửa)

Import trực tiếp trong mã sản phẩm: `sounddevice, soxr, numpy, sherpa_onnx, ctranslate2, sentencepiece, fastapi, uvicorn, python_multipart, starlette, onnxruntime, tokenizers, webview, wsproto` (qua test/ws). Các gói còn lại trong `requirements*.txt` là phụ thuộc bắc cầu đã ghim (pydantic, anyio, click, h11, cffi, pythonnet, bottle, flatbuffers, protobuf, packaging…; `opentelemetry-api` do fastapi 0.143 bắt buộc, ghi ở `web_server/app.py:55`). **`PyYAML==6.0.3`**: không có `import yaml` trong mã sản phẩm; README_dev ghi là do `ctranslate2` kéo theo. Không phát hiện gói thừa chắc chắn; không đổi.

## 3. Đã làm

| # | Việc | Tệp |
|---|---|---|
| 1 | Xóa 4 import thừa + hằng `LISTEN_BACKLOG` | `launcher.py`, `capture_audio/services.py`, `translate_live/services.py` |
| 2 | Sửa 2 dòng checkpoint sai (mặc định cờ, đường dẫn test) | `translate_live/services.py` |
| 3 | Thêm hướng dẫn chạy toàn bộ test (K11) | `engine/README_dev.md` |

## 4. Test bị xóa

Không có.

Chú thích phiên bản cũ trong test mà I-001 liệt kê (`results/integration/i001_report.md`): **không xử lý**: sửa test sau các lần chạy cuối sẽ buộc chạy lại ×3 (~100 phút); để Orchestrator quyết, ghi vào "chưa kiểm".

## 5. Mốc test và số test cuối

Lệnh: `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all`, `LT_MODELS_DIR=E:\LiveTranslate_models`, `engine\.venv\Scripts\python -m pytest engine\tests -q -rs`.

| Lần | Kết quả | Log |
|---|---|---|
| Mốc (trước khi sửa) | 2770 passed, 3 skipped, 2 failed, 1 error (26 phút 32 giây) | `e032_baseline_20261127_095224.log` |
| Chạy lại 2 test lỗi riêng | 7 passed | `e032_baseline_rerun_*.log` |
| Cuối 1 | 2772 passed, 3 skipped, 0 failed (33:04) | `e032_final_run1_20261127_105705.log` |
| Cuối 2 | 2772 passed, 3 skipped, 0 failed (33:01) | `e032_final_run2_20261127_113011.log` |
| Cuối 3 | 2772 passed, 3 skipped, 0 failed (33:05) | `e032_final_run3_20261127_120313.log` |

Mốc: 2 failed là hết bộ nhớ khi nạp mô hình (`mkl_malloc`/`RuntimeError`) do bốn làn khác chạy cùng lúc; 1 error teardown do app Live Translate đã cài ghi vào `%LOCALAPPDATA%\LiveTranslate` (theo Orchestrator, đã kiểm log). Cả ba là môi trường; hai test chạy lại riêng qua. 2772 = 2770 + 2 test lỗi nay qua; số test không giảm.

## 6. mtime

Tệp sửa mã: `launcher.py` 10:55:53, `capture_audio/services.py` 10:55:53, `translate_live/services.py` 10:56:54 (27/11). `README_dev.md` sửa lúc ~12:10, sau khi lần chạy cuối 3 đã bắt đầu (tệp tài liệu, không phải đầu vào của test); log cuối 3 kết thúc 12:36, sau mốc đó. Logs cuối 1 (10:57 bắt đầu) và 2 (11:30) đều bắt đầu sau mọi sửa mã.

## 7. Chưa kiểm

- Đối chiếu từng khối checkpoint với hợp đồng 2.8.0 và phiên E-031 (chỉ xác nhận có khối và sửa 2 dòng).
- Chú thích phiên bản cũ trong test mà I-001 liệt kê; quét mã bị chú thích bỏ; test trùng lặp.
- K5 phần `configs.toml` từng workflow; K4 ngoài test hợp đồng sẵn có; K8 liệt kê từng route.
- Làm theo README trên máy thật từ venv mới.
- Bộ test `bench`/`ui`/`packaging` không chạy (ngoài làn).

## 8. Khối checkpoint

```
===E-032 CHECKPOINT===
status: partial (code cleanup + test runs done; some K items not fully reviewed, see section 7)
what: removed 4 unused imports + LISTEN_BACKLOG; fixed 2 stale checkpoint lines in translate_live; README_dev full-run note
tests: baseline 2770p/3s/2f/1e (environmental); final x3 2772p/3s/0f (run 3 also 2772p/3s/0f)
no behaviour change; no results/ files touched beyond e032_* ; no git add/commit/push
written_at: 2026-11-27
===END===
```
