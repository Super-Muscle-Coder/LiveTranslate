# Plan B-006 — bench: chấp nhận `decode_ms=<x.y>;lane=<n>` (CLOUD)

Mã: B-006 · Soạn: Orchestrator, 05/11/2026 · Bản 1.0 · Hợp đồng 2.0.0 · Quy tắc cloud: `.plans/cloud_run.md` · Ước 1 giờ. Nguồn: audit E-014a-code, điều kiện C3.

## Việc

Hợp đồng 2.0.0 quy định `final_emitted.detail = 'decode_ms=<x.y>;lane=<lane_id>'` (data_schema, mục log_event). Bench và công cụ nhật ký còn khớp chặt dạng cũ nên sẽ từ chối nhật ký mới (422).

1. `bench/workflows/score_run/configs.toml` dòng `decode_ms_pattern`: đổi thành khớp **cả hai** dạng: `^decode_ms=(\d+\.\d)(?:;lane=(\d+))?$` (hoặc tương đương), nhóm 1 vẫn là số mili-giây. Dạng cũ (không có `;lane=`) vẫn hợp lệ (bench đọc nhật ký của bản 1.0.0). `score_run/services.py`, `entities.py`, `summarize_runs/adapters.py`: đọc nơi dùng mẫu này; sửa nếu chúng giả định đúng một nhóm; không đổi hình dạng đầu ra của bench.
2. `scripts/log_tools/configs.toml` và `latency_from_log.py`: cùng biểu thức (ngoại lệ có chủ đích của plan này: hai chỗ phải đổi cùng nhau).
3. Test mới (cả bench và log_tools): nhật ký dạng cũ → như cũ; dạng mới `;lane=1` → cùng giá trị ms; `;lane=2` → cùng; `;lane=` rỗng, `;lane=x`, `;lane=1;x=2`, `decode_ms=12;lane=1` (thiếu một chữ số lẻ) → vẫn bị từ chối (422 / lỗi cũ). Không thêm trường vào đầu ra.
4. Grep toàn `bench/` và `scripts/` tìm mọi chỗ khác đọc `detail` của `final_emitted` hoặc các sự kiện có đuôi mới; liệt kê trong báo cáo (kể cả chỗ không sửa).

## Kiểm

pytest của `bench/` và `scripts/log_tools/` (không chạy suite khác); **phép cắn**: (a) bỏ phần `(?:;lane=...)?` → test dạng mới đỏ; (b) nới thành `.*` → test từ chối đỏ; (c) đổi nhóm 1 sang nhóm lane → giá trị ms sai, đỏ. Mốc đầu: các test hiện có xanh trên bản gốc (bench có thể cần thư viện dev: cài vào venv của bench theo `requirements` của nó; không có thì ghi "chưa kiểm" cho phần phụ thuộc).

## Giao

`results/bench/b006_report.md`: một dòng; danh sách tệp; pytest mốc/cuối; bảng phép cắn; danh sách grep (mục 4); chưa kiểm. Nhánh `cloud/b006`. Không sửa gì ngoài `bench/**`, `scripts/log_tools/**`, `results/bench/b006_*`.
