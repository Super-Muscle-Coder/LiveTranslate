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

Ở phiên E-001 chỉ chế độ `cli` chạy được và bảng lệnh con rỗng: không có lệnh con thì stdout là một dòng `error_body` (`ERR_VALIDATION`), mã thoát 2. Chế độ `web` (E-007) và `desktop` (E-010) in thông báo ra stderr, mã thoát 1. Ở chế độ `cli`, stdout chỉ có đúng một dòng JSON, mọi thứ khác ra stderr.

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
