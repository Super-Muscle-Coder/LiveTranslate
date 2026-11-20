# C-004 — Báo cáo Phase 2 (bench/)

20/11/2026. Chỉ làm đúng các hàng và mục Orchestrator duyệt. Không `git add/commit/...`; không đụng tệp ngoài `bench/` và `results/cleanup/c004_*`.

## 1. Xóa

**D1 — `CONVERT_NONE` (`bench/workflows/build_pack/services.py:126`): đã xóa một dòng.**
- Kiểm đổi tên trước: đổi tạm thành `CONVERT_NONE_RENAMED_TMP`, chạy `pytest bench\tests\contract bench\tests\build_pack -q` → **228 passed**; khôi phục ngay (diff nội dung rỗng).
- Sau khi xóa: `git grep CONVERT_NONE` toàn kho = 0 kết quả; diff của tệp chỉ có `-CONVERT_NONE = "none"`.
- Không tệp nào khác bị xóa.

## 2. Hỏi trước khi sửa `shared_values.toml`: chỉ là chữ, không phải khóa

So từng khóa của `bench/configs/shared_values.toml` với `clause_a_common.shared_values` của `data_schema.yaml` 2.3.0 (nạp bằng `tomllib` và `contract_types`): **7/7 khóa bằng nhau** (`audio_pcm_format`, `log_schema_version`, `pack_file_layouts`, `max_lanes` = 3, `subtitle_font_scale_range`, `subtitle_stream_close_codes`, `log_event_names`), không có khóa thừa. "2.0.0" và "max_lanes = 2" chỉ nằm trong chữ chú thích (dòng 14 của khối checkpoint và dòng 18). Không có lệch mức 3. Đã sửa chữ, giữ khối thứ hai tại chỗ (ngoại lệ được chấp nhận):
- dòng 18: "(2.0.0)" → "(2.3.0)";
- dòng 14: giữ câu lịch sử B-007, thêm "từ 2.3.0 max_lanes = 3 ... test đối chiếu vẫn xanh (20/11/2026)";
- đầu khối: `last_updated_by/at`.
Không đổi dạng chuỗi của EXPERIENCES/EVIDENCE trong khối này (không nằm trong danh sách duyệt, F2-2 còn mở).

## 3. Sửa checkpoint mức 2 (chỉ văn bản)

| Việc | Tệp | Cách làm |
|---|---|---|
| EVIDENCE thật cho 3 workflow rỗng | `validate_dataset/services.py`, `run_text_eval/services.py`, `score_text_eval/services.py` | Chạy test hiện có của từng workflow, dán số thật: `tests\validate_dataset` **60 passed** (1,58 s); `tests\run_text_eval` **98 passed** (23,95 s); `tests\score_text_eval` **104 passed** (10,74 s). Ghi rõ không gồm cờ tắt (e2e, comet). |
| Đánh dấu NOTES bị B-004 thay thế (không xóa) | `score_run/services.py`, `summarize_runs/services.py` | Thêm một note cuối khối "ĐÃ BỊ THAY THẾ" nêu đúng mục (b), (g) của score_run và (g) của summarize_runs, trỏ tới note thay thế; note cũ giữ nguyên chữ. |
| Cập nhật số test trong EVIDENCE | `score_run`, `summarize_runs`, `build_pack` | Ghi đè đúng mục cũ cùng khẳng định: score_run 125 passed + 1 skipped; summarize_runs 67 passed; build_pack 142 passed; contract+build_pack 228; cả bộ 861 passed + 11 skipped. Tôi chỉ chạy mỗi lệnh một lần nên đã bỏ chữ "ba lần liên tiếp" khỏi claim. Phần phép cắn M1-M5 của build_pack giữ làm lịch sử, ghi rõ "ghi 23/10, không chạy lại". |
| Header Main | `bench/main.py:5-6` | `last_updated_by/at` đặt 20/11. |
| Header các khối vừa sửa | 7 khối | Cập nhật `last_updated_by/at`. `run_replay` không đổi. |

Kiểm lại bằng `checkpoint_items.py` và `checkpoint_blocks.py`: 9 khối vẫn parse YAML được, mỗi workflow đúng một khối; EVIDENCE/NOTES của workflow đủ trường. Khối `shared_values.toml` vẫn báo hai mục dạng chuỗi (F2-2, chưa duyệt).

## 4. Chỉ báo cáo, không sửa

- Kiến trúc F1-1..F1-6 (isdir trong Routers; hai hàm parse trùng ở Main; `ZipEntrySpec` ở Adapters; `engine_command`; trùng lặp `error_body`; `convert_ct2.py`).
- `tests/models/test_installed_packs.py:20` cứng 4 gói v1 (`PACK_IDS`), không bao phủ 7 gói đang giao.
- Còn mở theo findings và chưa duyệt: F2-1/F2-2 (khối `bench_configs`, chuỗi thuần), F3-1..F3-4, chữ phiên bản cũ ở `README_dev.md` và `configs.toml`.

## 5. Số test và phép tính

| Bộ | Trước (baseline) | Test đã xóa | Sau | Lệch |
|---|---|---|---|---|
| contract + build_pack | 228 passed | 0 | **228 passed** | 0 |
| toàn bộ bench | 861 passed, 11 skipped | 0 | **861 passed, 11 skipped** (108,58 s) | 0, không test lỗi mới |

D1 là hằng số, không có test bị xóa nên 228 − 0 = 228 và 861 − 0 = 861. Tệp thô: `c004_baseline_*.txt`, `c004_after_deletion_full.txt`, `c004_final_full.txt`.

## 6. Tệp đã đổi (8, đều trong `bench/`)

`configs/shared_values.toml`, `main.py`, `workflows/build_pack/services.py`, `workflows/run_text_eval/services.py`, `workflows/score_run/services.py`, `workflows/score_text_eval/services.py`, `workflows/summarize_runs/services.py`, `workflows/validate_dataset/services.py`. Tổng 67 dòng thêm, 35 bớt (`git diff --stat -- bench`).
