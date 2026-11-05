# Báo cáo B-007 — đồng bộ `bench/configs/shared_values.toml` với hợp đồng 2.0.0

Ngày 05/11/2026 · phiên cloud (Linux, Python 3.13.18, pytest 9.1.1) · nhánh `cloud/b007`. Không có số đo hiệu năng.

## 1. Khóa lệch (so sánh đệ quy toàn bộ `shared_values`, không chỉ hai khóa nêu trong plan)
Đúng **hai** khóa lệch, không có khóa nào khác:

| Khóa | Tệp (trước) | Hợp đồng 2.0.0 |
|---|---|---|
| `max_lanes` | thiếu | `2` (số nguyên) |
| `log_event_names.session` | `[session_start, session_end, session_error, clock_offset_estimated]` | thêm `lane_switched` ở cuối |

Các khóa còn lại (`log_schema_version`, `audio_pcm_format`, `pack_file_layouts`, `subtitle_font_scale_range`, `subtitle_stream_close_codes`, các nhóm khác của `log_event_names`) khớp. Thứ tự khóa cấp ngoài của tệp vốn khác hợp đồng từ trước (test so sánh dict, không so thứ tự khóa); không đổi. Thứ tự các danh sách khớp hợp đồng.

## 2. Diff (`bench/configs/shared_values.toml`)
- Dòng chú thích đầu: `(1.2.0)` → `(2.0.0)`.
- Thêm `max_lanes = 2` ngay sau `log_schema_version` (khóa vô hướng phải đứng trước các bảng TOML).
- `session = [..., "clock_offset_estimated", "lane_switched"]`.
- Thêm khối WCA-CHECKPOINT (chỉ là comment, `last_updated_by: coding-agent@2026-11-05#B007`; parse YAML hợp lệ).
Không sửa test, không sửa hợp đồng.

## 3. Bản sao khác của `shared_values` / `log_event_names`
Grep `session_start`, `clock_offset_estimated`, `max_lanes`, `session_end`, `session_error`, `source_ended`, `pack_loaded` trong `bench/` và `scripts/`: **không có bản sao đầy đủ nào khác** của `log_event_names` hay `shared_values`. Các nơi khác (`bench/workflows/*/configs.toml`, `scripts/log_tools/configs.toml`, `scripts/soak/configs.toml`) chỉ giữ tên từng sự kiện riêng lẻ mà workflow đó đọc; không lệch so với 2.0.0 (không cần thêm `lane_switched`). Không có gì nằm ngoài làn cần liệt kê.

## 4. Kết quả trước / sau (`bench/` pytest; `scripts/log_tools/tests`)
| | Trước | Sau |
|---|---|---|
| `bench` | 9 failed, 596 passed, 11 skipped, 10 errors | 8 failed, 597 passed, 11 skipped, 10 errors |
| `scripts/log_tools/tests` | 20 passed | 20 passed |

Chênh lệch danh sách lỗi: chỉ `tests/contract/test_build_pack_contract.py::test_shared_values_toml_matches_contract_verbatim` chuyển từ FAILED sang passed; không test nào khác đổi trạng thái.

Còn đỏ, **hỏng do nền tảng/môi trường cloud, không liên quan B-007, không sửa**:
- 7 test `tests/engine/test_engine_cross.py` + `tests/main/test_main_b002.py::test_the_default_engine_command_points_at_real_files`: cần `engine/.venv/Scripts/python.exe` (Windows, không có trên cloud).
- 10 ERROR `tests/run_replay/test_rr_browser.py`: thiếu thư viện `playwright` trong venv cloud (không cài). Đã chạy cả hai nhóm này, không bỏ qua cả thư mục.

## 5. Phép cắn
| Phép | Kết quả test đối chiếu |
|---|---|
| Bỏ `lane_switched` khỏi tệp | FAILED (đỏ) |
| Bỏ `max_lanes` khỏi tệp | FAILED (đỏ) |
| Khôi phục | passed (xanh) |

## 6. Chưa kiểm
- Chưa chạy trên Windows/Python 3.11 (venv cloud dùng Python 3.13).
- Chưa chạy các test `engine` chéo, `browser`, `models`, `e2e`, `comet` (cần Windows, gói thật, Edge).
- `check_scope.py` không chạy (cần Python ≥ 3.11); đối chiếu bằng `git diff --name-only origin/master...HEAD` (xem tin cuối).
