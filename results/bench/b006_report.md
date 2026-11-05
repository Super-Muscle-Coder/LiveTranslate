# B-006 — báo cáo

**Một dòng:** `decode_ms_pattern` (bench `score_run` và `scripts/log_tools`) nay khớp `decode_ms=<x.y>` và `decode_ms=<x.y>;lane=<n>`; nhóm 1 vẫn là ms; dạng sai vẫn bị từ chối.

Môi trường: cloud Linux, Python 3.13.18 (không phải 3.11), venv ngoài kho (`/tmp/.../b6venv`) chỉ cài `bench/requirements-dev.txt` + numpy, psutil, soxr, jiwer, sacrebleu. Không đo hiệu năng.

## Tệp sửa
- `bench/workflows/score_run/configs.toml` (mẫu mới: `^decode_ms=(\d+\.\d)(?:;lane=(\d+))?$`)
- `scripts/log_tools/configs.toml` (cùng mẫu)
- `scripts/log_tools/latency_from_log.py` (chỉ khối checkpoint; code không đổi vì chỉ dùng `group(1)`)
- `bench/README_dev.md` (mô tả dạng detail)
- Test mới: `bench/tests/contract/test_b004_contract.py`, `bench/tests/score_run/test_sr_ui.py`, `scripts/log_tools/tests/test_latency_from_log.py`
- `results/bench/b006_report.md`
- `entities.py`, `services.py`, `summarize_runs/adapters.py` đã đọc: chỉ dùng `group(1)`, không giả định một nhóm; không sửa.

## pytest
| | bench | log_tools |
|---|---|---|
| Mốc (bản gốc) | 588 passed, 11 skipped, 9-10 failed, 10 error | 18 passed |
| Cuối | 595 passed, 11 skipped, cùng tập failed/error | 20 passed |

Failed/error mốc là do nền tảng/thiếu thư viện, **không sửa**: `playwright` chưa cài (10 error ở `test_rr_browser.py`), không có `engine/.venv` Windows (`test_engine_cross.py`, `test_main_b002 ::test_the_default_engine_command_points_at_real_files`), `test_build_pack_contract::test_shared_values_toml_matches_contract_verbatim`, `test_rr_flow::test_resource_samples_...`. Danh sách lỗi trước/sau giống hệt (diff trống). Số failed 9 so với 10 giữa hai lần chạy mốc: một test lấy mẫu tài nguyên không ổn định; chưa điều tra.

## Phép cắn (cả hai bản cấu hình cùng đổi, rồi khôi phục)
| Phép | Kết quả |
|---|---|
| (a) bỏ `(?:;lane=...)?` | đỏ: bench 3 (contract + `;lane=1`,`;lane=2`), log_tools 1 |
| (b) nới thành `.*` | đỏ: bench 6 (gồm test hình dạng cũ `decode_ms=12`, `12.34`), log_tools 1 |
| (c) nhóm 1 → nhóm lane | đỏ: bench 19, log_tools 13 |
| Khôi phục | bench 44 passed (2 tệp chạm), log_tools 20 passed |

Lưu ý: dưới (b), các test "lane sai" không tự đỏ vì `float("100.0;lane=")` ném `ValueError` nên vẫn bị từ chối; (b) được bắt bởi test hình dạng/hợp đồng. Mẫu hiện hành chặt nhờ `$`/neo.

## Grep nơi đọc `detail` của `final_emitted`
- `score_run/entities.py:522 parse_decode_ms` — dùng mẫu, `group(1)` (OK, không sửa)
- `score_run/services.py:250,265-270 _decode_ms` — gọi trên; thông điệp lỗi "decode_ms=<x.y>" (docstring Q10 nói "khớp chặt", không sửa)
- `scripts/log_tools/latency_from_log.py:258-264,286` — bản chép; `group(1)`
- `bench/tests/run_replay/fakes/fake_engine.py:225`, `score_run/ui_support.py:47`, `sr_support.py:138` — sinh `detail="decode_ms=<x.y>"` dạng cũ (không sửa; vẫn hợp lệ)
- `summarize_runs/adapters.py:46` — chỉ đọc `finalize_decode_ms` đã tính, không đọc `detail`
- `scripts/log_tools/README.md:25` — nhắc `decode_ms`, không nêu mẫu
- Không có chỗ nào khác đọc `detail` của `final_emitted`/sự kiện có đuôi mới trong `bench/` và `scripts/`.

## Chưa kiểm
- Python 3.11 và venv bench Windows thật; test chéo với engine thật; test trình duyệt (playwright).
- Nhật ký thật do engine 2.0.0 sinh (E-014b chưa có); chỉ kiểm bằng chuỗi giả theo hợp đồng.
- `check_scope.py` (chỉ chạy với cây cục bộ); thay bằng danh sách `git diff --name-only` ở tin cuối.
