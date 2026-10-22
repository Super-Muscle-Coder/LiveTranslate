# Audit — phiên engine 001 (E-001: khung engine)

Ngày: 22/10/2026 · Người kiểm: Orchestrator · Căn cứ: `.plans/engine/session001_plan.md` bản 1.0; báo cáo agent (lời khai); mã trong `engine/` (mtime 22/10, 15:5x-16:1x).

## 1. Phán quyết

**Đạt.** Mã đúng plan và hợp đồng; test tự chạy lại qua 3/3; mọi phép cắn quan trọng bị test bắt (trừ một, mục 3). Ba việc nhỏ chuyển sang phiên engine kế (mục 5), không chặn.

## 2. Tự chạy lại (không tin báo cáo)

| Hạng mục | Cách kiểm | Kết quả |
|---|---|---|
| Toàn bộ test | Bản sao `engine/` + `.contracts/`, Python 3.11 sạch (Linux, venv mới, `pytest==9.1.1`, `PyYAML==6.0.3` như `requirements-dev.txt`), `LOCALAPPDATA` trỏ thư mục mồi; 3 lần | `69 passed` × 3 (2,90-3,06 s); thư mục mồi không được tạo. Agent báo 69 qua × 6 trên Windows: khớp số test |
| Bộ kiểm hợp đồng | `check_contract.py .contracts` | `OK — không có lỗi` (18 workflow, 52 điểm, 95 kiểu); `.contracts/` mtime 20/10, không đổi |
| Main `cli` | Chạy tay | Không lệnh con → `{"code":"ERR_VALIDATION","message":"missing subcommand","details":null}`, mã 2; mặc định `web` → stderr, mã 1, stdout rỗng; `logs/` được tạo, không tệp nhật ký rỗng |
| Phép cắn torch | `PYTHONPATH` chứa `torch/__init__.py` giả | `ERR_INTERNAL` "forbidden module importable: torch", mã 1 |
| Phân tích tham số | `parse_args` với thứ tự khác nhau | `--data-root`, `--mode` đặt trước hay sau lệnh con đều đúng; cờ của lệnh con đi vào `rest` |
| Ranh giới thư mục | Liệt kê `engine/` | 22 tệp mới; `engine.py` (2 byte), `engine.pyproj` không đổi; không ghi ngoài `engine/` |
| Thư viện chạy | `requirements.txt`, test `sys.modules` | Không thư viện ngoài; chỉ thư viện chuẩn và module engine |

## 3. Phép cắn bằng sửa mã (mỗi lần một sửa, chạy lại test)

| Sửa cố ý | Test bắt? |
|---|---|
| Bỏ luật `text` chỉ khi phiên `log_text=True` | Có |
| Bỏ bảo vệ tệp đang ghi khi dọn nhật ký | Có (agent ghi "chưa có test riêng" — thực tế đã có test bắt) |
| In thêm một dòng ra stdout ở chế độ `cli` | Có |
| Sửa một tên sự kiện trong `shared_values.toml` | Có |
| Bỏ giới hạn dung lượng tệp đang ghi | Có |
| **Bỏ khóa luồng trong `emit`** | **Không** — test 8 luồng × 1000 vẫn qua (GIL và bộ đệm tệp của Python khiến dòng không lẫn). Khóa vẫn cần cho bộ đếm kích thước và chuyển tệp phiên; test hiện không chứng minh điều đó. Xem mục 5, F2 |

## 4. Đánh giá thiết kế

- Đúng năm lớp (không Routers cho nền tảng); Main chỉ đọc cấu hình, ráp nối, chọn chế độ; `event_log` trao qua `EngineContext`, workflow không import `prepare_runtime`.
- Quyết định nội bộ của agent (mục 2 báo cáo) đều chấp nhận: đọc `engine.toml` trước khi phân tích tham số; `end_session` không phiên là no-op; `value_ms` hữu hạn; stdout JSON ASCII; `pythonpath = . tests/contract`.
- `client_id`: chỉ kiểm kiểu chuỗi ở `event_log` là đúng chỗ; ràng buộc 1-64 ký tự `a-z0-9-` (chú thích `subscribe_request`) kiểm ở Routers của `publish_subtitles` (E-007), nơi giá trị đi vào engine.

## 5. Việc chuyển cho phiên engine kế (không chặn)

| # | Việc | Quyết định của Orchestrator |
|---|---|---|
| F1 | Lỗi ghi đĩa (`OSError`) trong `emit` đang truyền lên bên gọi | **Nhật ký không bao giờ làm sập chuỗi xử lý.** `_write` bắt `OSError`: bỏ sự kiện, tăng `dropped_count`, ghi một dòng cảnh báo ra stderr cho mỗi loại lỗi (không lặp mỗi sự kiện). Test bằng adapter giả ném `OSError` |
| F2 | Test đa luồng không chứng minh được khóa | Thêm test: sau 8 luồng ghi, kích thước tệp thật bằng bộ đếm nội bộ, và `begin_session`/`end_session` xen giữa các luồng `emit` không làm mất hay lạc dòng |
| F3 | Bench phải gọi engine với `--mode cli` (mặc định là `web` theo hợp đồng) | Ghi vào plan B-001 |

F1, F2 giao cho làn engine sở hữu `prepare_runtime` trong khung O-6 (E-002); E-003 không được sửa `prepare_runtime`.

## 6. Ghi nhận môi trường

Cài thư viện vào venv bị `CERTIFICATE_VERIFY_FAILED` (AVG chặn HTTPS bằng chứng chỉ riêng; pip 24.0 trong venv không đọc kho chứng chỉ Windows). Agent tải wheel bằng pip toàn cục vào thư mục tạm rồi cài vào venv bằng `--no-index`; không cài gì vào Python toàn cục. Chuẩn hóa từ nay (CLAUDE.md quy ước 16): `py -3.11 -m pip --python <venv>\Scripts\python.exe install -r <requirements>`.

## 7. Bước kế

Chủ dự án commit `CAC:` cho `engine/`, rồi `OAC:`. Orchestrator soạn O-6 và plan E-002 ∥ E-003.
