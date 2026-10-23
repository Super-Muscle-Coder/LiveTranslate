# Plan phiên 003b — bench (B-003b: sửa sau audit B-003)

Mã trong roadmap: B-003b · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: sẵn sàng · Căn cứ: hợp đồng 1.1.0 (`run_manifest`), `audit_bench_session003.md` F1-F3, `audit_engine_session006.md` mục 4.

## Bối cảnh và phạm vi
B-003 đạt audit. Nối với engine thật (E-006) lộ một lỗi ranh giới: `run_manifest.engine_version` chứa cả chuỗi `session_start.detail` thay vì chỉ phiên bản engine. Nguồn là plan B-002 (R8) không nêu định dạng `detail`. Phiên ngắn này sửa ba điểm **trước khi** đo bench thật trên `ds-clean` (số đo thật không được mang trường sai). Chạy một mình; khoảng 1 giờ.

## Làn và phạm vi ghi
- **Làn:** B-003b (một mình). Kiểm bằng `check_scope.py --lanes-file .plans\lanes\wave3b.toml`.
- **Được ghi:** `bench/workflows/run_replay/**`, `bench/workflows/summarize_runs/**`, `bench/tests/**`, `bench/README_dev.md`. Không thêm thư viện.

## Ràng buộc
Điều cấm của `CLAUDE.md` mục 6 nguyên văn; đặc biệt: không sửa `engine/`, `.contracts/`; không sửa test hay ngưỡng để test qua (ngoại lệ duy nhất: test của F1 đang khóa hành vi sai thì đổi đúng test đó, ghi vào NOTES); không fabricate số đo.

## Việc 0 — Đọc tài liệu
`CLAUDE.md` mục 5-6 → plan này → `.contracts/data_schema.yaml` kiểu `run_manifest` → `engine/main.py` và `engine/workflows/translate_live/services.py` (chỉ đọc: hàm dựng `session_start.detail`) → `bench/workflows/run_replay/services.py` (`_engine_version`) và `configs.toml` → `bench/comet/score_comet.py` → `bench/workflows/summarize_runs/services.py` (`_warnings`).

## Việc cần làm

**Việc 1 — `engine_version` (F1).** Định dạng thật của `session_start.detail` do E-006 ghi: `engine_version=<x>;app_version=<y>;tier=<t>;vad=…;asr=…;mt=…;asr_threads=<n>;mt_threads=<n>;partials=<0|1>`. Ví dụ thật: `engine_version=0.1.0;app_version=0.1.0;tier=none;vad=vad-silero@1.0.0;asr=asr-vi-zipformer@1.0.0;mt=mt-envit5@1.0.0;asr_threads=1;mt_threads=2;partials=1`.
`_engine_version` tách theo `;`, lấy phần tử đầu có tiền tố `engine_version=`, bỏ khoảng trắng. Giá trị rỗng hoặc không có tiền tố → `unknown_engine_version` và cảnh báo như hiện nay. Dấu phân cách `;` là con số có tên trong `configs.toml` (quy ước 2).
Test: (a) chuỗi ví dụ thật ở trên → `"0.1.0"`; (b) chỉ `engine_version=0.2.0` (không có `;`) → `"0.2.0"`; (c) `engine_version=` rỗng → `unknown`; (d) test e2e bench (`LT_E2E=1`) kiểm `run_manifest.engine_version` không chứa `;`.
Xong khi: bốn test xanh; đột biến "bỏ cắt ở `;`" làm (a) đỏ.

**Việc 2 — khóa COMET chỉ CPU (F2).** Thêm test không cần mô hình: thay `comet.load_from_checkpoint` bằng đối tượng giả ghi lại tham số của `predict`, kiểm `gpus == 0`. Nếu `score_comet.py` không tách được để thử như vậy, tách hàm nhỏ (ví dụ `predict_kwargs(job)`) và test hàm đó. Xong khi: đổi `gpus=0` thành `gpus=1` làm test đỏ.

**Việc 3 — cảnh báo người nói (F3).** Khi mọi đoạn có `speaker_id` thuộc `ignored_speaker_ids` (tập rỗng sau lọc), dòng cảnh báo in "không rõ người nói (bộ dữ liệu không ghi người nói)" thay cho "0 người nói". Câu chữ trong `configs.toml`. Test cho cả ba trường hợp 0, 1, 2 người nói.

## Điểm dễ sai
1. Không đổi kiểu `run_manifest` (vẫn `engine_version: string`); không thêm trường để giữ phần còn lại của `detail` (đó là việc của hợp đồng 1.2.0, backlog).
2. `summarize_runs` xác định khâu khác biệt từ `session_start.detail` trong nhật ký, **không** từ `run_manifest.engine_version`; đừng đổi đường đó.
3. Thư mục lần chạy cũ (nếu có trên máy) giữ nguyên; không viết lại manifest cũ.

## Dừng và báo khi
Cần sửa ngoài phạm vi ghi; định dạng `detail` trong mã engine khác ví dụ trên; test cũ khác (ngoài test khóa hành vi sai của F1) phải đổi.

## Tiêu chí hoàn tất
- `bench\.venv\Scripts\python -m pytest bench\tests -q` xanh 3 lần liên tiếp (dán số).
- Ba phép đột biến của Việc 1-3 làm test đỏ (dán kết quả), khôi phục mã sau đó.
- `check_scope.py --lanes-file .plans\lanes\wave3b.toml check` không báo tệp ngoài `allow`.

## Ghi chú bàn giao
Cập nhật khối checkpoint ở đầu `services.py` của `run_replay` và `summarize_runs`; `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#003b`.

## Báo cáo
Khuôn như B-003: việc đã làm, số test 3 lần, kết quả đột biến, danh sách tệp tạo/sửa/xóa, NOTES, điều chưa kiểm.
