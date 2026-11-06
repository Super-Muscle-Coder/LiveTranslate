# E-015 report (engine, on machine, 06/11/2026)

**Kết luận:** Việc 1-6 xong; pytest toàn bộ ×3 trên Windows với gói thật: 0 đỏ cả ba lần (2424 passed, 3 skipped). Test chập chờn do cách đọc `capfd` trong test, không phải lỗi mã `web`.

## Việc 1-6 (cũ → mới)
| # | Cũ | Mới |
|---|---|---|
| 1 | `/session/start` gửi `direction` (1.3.0) ở `test_e2e_replay_web.py` | `lanes: [{source_lang, target_langs}]` (2.0.0); khẳng định không đổi |
| 2 | `detail.split("=")[1]` | regex `^decode_ms=<x.y>;lane=<n>$`, khẳng định mọi dòng khớp |
| 3 | `print` chữ có dấu thẳng ra stdout (UnicodeEncodeError ở cp1258) | in qua `ascii()`; không đặt `PYTHONUTF8` |
| 4 | `test_browser_open_failure_is_only_a_warning` đỏ ~12% (5/40 tái hiện) | chờ `Event` của opener + chờ luồng `web-announce` kết thúc, đọc stderr một lần; 100/100 xanh |
| 5 | `GetUserDefaultLocaleName` (locale định dạng vùng) | `GetUserDefaultUILanguage` + `LCIDToLocaleName`; thêm test tiêm `vi-VN, en-US, vi, fr-FR, rỗng, lỗi` |
| 6 | `_remeasure` chỉ bắt `PortFailure`; kết quả hỏng/lỗi lạ → 500 | bắt mọi `Exception`, giữ hồ sơ cũ, không đánh dấu; 5 test khóa |

Tệp sửa: `engine/main.py`, `engine/workflows/assess_machine/services.py`, và các test ở `engine/tests/{e2e,recognize_speech,translate_text,web,main,assess_machine}`.

## pytest ×3 (`LT_MODELS_DIR=E:\LiveTranslate_models`, `LT_PACKS_DIR=E:\LiveTranslate_models\packs`, không `PYTHONUTF8`, `-m ""`)
- Lần 1: 2424 passed, 3 skipped (964 s). Lần 2: 2424 passed, 3 skipped (959 s). Lần 3: 2424 passed, 3 skipped (952 s). Danh sách đỏ: không.
- Tệp thô: `e015_pytest_run1..3.txt`, `e015_pytest_status.txt`.

## Nguyên nhân test chập chờn
Test gọi `capfd.readouterr()` liên tục trong lúc luồng `web-announce` ghi stderr; đọc cắt tệp tạm dưới chân bên ghi nên dòng cảnh báo mất (chuỗi cụt, chờ hết 10 s). Mã sản phẩm không sai.

## Phép cắn (làm hỏng, thấy đỏ, khôi phục)
- Việc 1 (đổi lại `direction`): đỏ. Việc 2 (regex sai): đỏ. Việc 3 (bỏ `ascii()`): đỏ. Việc 5 (UI language ×0): đỏ. Việc 6 (bắt `KeyboardInterrupt` thay `Exception`): đỏ. Mã/dữ liệu đã khôi phục (git diff chỉ còn thay đổi đúng ý).
- Việc 4: không cắn riêng; bằng chứng là tái hiện 5/40 trước, 0/100 sau.

## check_scope (`wave27.toml`)
`ok: false`: báo vi phạm các tệp `results/engine/e014a_*` (của phiên G0, không phải của phiên này) và vùng Orchestrator đổi. Tôi không chụp `snapshot` (plan nói không cần khi cây sạch); cần Orchestrator xem lại baseline. Tệp `e015_*` không bị báo.

## Lý do 3 test skip (`pytest -rs`; chỉ chạy các tệp có điều kiện skip môi trường, không chạy lại toàn bộ; tổng đúng 3 = số skip của ×3)
- `engine/tests/e2e/test_e2e_desktop.py::test_real_desktop_window_serves_ui_and_closes_cleanly`: cần `LT_DESKTOP_E2E=1` để mở cửa sổ thật.
- `engine/tests/capture_audio/test_capture_audio_hardware.py::test_default_microphone_for_a_few_seconds`: cần micro thật (`LT_HARDWARE_TESTS=1`).
- `engine/tests/inspect_audio_input/test_inspect_audio_input_hardware.py::test_real_devices_and_probe`: cần micro thật (`LT_HARDWARE_TESTS=1`).

## Ghi chú thiết kế (audit E-015)
N-2 dùng `except Exception` rộng trong `_remeasure` là **chủ ý**: đo lại là việc phụ của `assess()`; mọi hỏng hóc của nó (nhãn cổng bất kỳ, kết quả sai hình dạng, lỗi lạ) phải giữ hồ sơ cũ, không đánh dấu, `assess` vẫn 200. Lần hiệu chuẩn đầu không đổi. Đã ghi vào EXPERIENCES (`assess_machine-EXP-005`). Khối checkpoint đã ghi ở `engine/main.py` và `engine/workflows/assess_machine/services.py`.

## Chưa kiểm
- Việc 5 chưa thử trên máy có ngôn ngữ giao diện khác ngôn ngữ vùng.
- Việc 4 không có phép cắn riêng.
- Còn lại (Việc 7, để G1/E-016): chia luồng hai ASR chồng nhau; bộ nhớ commit đỉnh vs working set; test "chồng nhau" mới.
- Các test micro thật và cửa sổ desktop thật không chạy (đúng thiết kế, cần cờ môi trường).
