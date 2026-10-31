# Plan phiên 008 — scripts (S-005: tính độ trễ tới lúc giao diện vẽ từ nhật ký engine)

Mã trong roadmap: S-005 · Soạn: Orchestrator, 31/10/2026 · Bản 1.0 · Trạng thái: chính thức

**Căn cứ:** Cổng chặng 2 (roadmap): ba đại lượng độ trễ tới lúc giao diện vẽ trên máy mức tối thiểu; phiếu `.plans/owner/gate2_checklist.md` mục 7; hợp đồng 1.2.0 `log_event_names` và chú thích ý nghĩa `value_ms`/`count`/`detail` (đọc, **không đổi**); bench `score_run` (thuật toán tham chiếu, chỉ đọc).

## Bối cảnh và phạm vi

Máy thử là máy công ty, không cài được Python, nên `bench run-ui` không chạy ở đó. Chủ dự án sẽ chạy bản `.exe` với giao diện thật và mang thư mục `data\logs` về. Engine ghi đủ sự kiện (`asr.final_emitted`, `asr.partial_emitted`, `publish.message_sent`, `ui.ui_rendered`, `session.clock_offset_estimated`, `mt.translate_done`). Phiên này viết **một công cụ dòng lệnh, chỉ thư viện chuẩn**, đọc nhật ký đó và in ba đại lượng (chữ tạm đầu tiên, chốt câu, bản dịch, tính tới lúc giao diện vẽ) theo **đúng định nghĩa của bench**.

Công cụ nằm ở `scripts/` (ngoài ba layer) nên **không** là điểm giao tiếp của hợp đồng. Đây là quyết định của Orchestrator: không thêm lệnh vào bench (thêm lệnh phải đổi hợp đồng). Đổi lại, công cụ phải cho **số khớp với bench** trên dữ liệu có sẵn (Việc 3), giống phép đối chiếu chuẩn hóa của S-002.

Song song: **E-009f** (`engine/**`) và **S-006** (`scripts/survey/s006_*`). Không đọc hay sửa tệp của hai làn đó.

## Làn và phạm vi ghi

- Cấu hình: `.plans/lanes/wave13.toml`, làn `S-005`. **Được ghi:** `scripts/log_tools/**` (thư mục mới) và tệp **mới** `results/log_tools/s005_*`.
- **Chỉ đọc:** `bench/workflows/score_run/` (thuật toán tham chiếu), `.contracts/data_schema.yaml`, `E:\LiveTranslateData\b004_functional\` (dữ liệu đối chiếu).
- Luật L1-L9 của `.plans/lanes.md` mục 2. Không `pip`, không venv: công cụ và test chạy bằng `py -3.11`, chỉ thư viện chuẩn (`unittest`, `json`, `statistics`...).

## Ràng buộc

- **Điều kiện chặn (chủ dự án yêu cầu 31/10):** công cụ **không** tính hay kết luận về bộ nhớ (engine không ghi RSS vào nhật ký; bộ nhớ đo bằng tay theo phiếu). Không mở rộng sang việc khác ngoài plan.
- Không đổi hợp đồng, không sửa bench, không import mã bench (hai venv khác nhau; chép thuật toán, ghi nguồn từng hàm).
- Nhật ký không chứa chữ nhận dạng hay bản dịch (quy ước 6); công cụ không in hay ghi chữ nào ngoài số đo, mã phiên, tên gói.
- Không `git add/commit/push/stash/checkout/reset/clean`. Không mở phiên đám mây.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4, 5, 6) và plan này; `.plans/lanes.md` mục 2; `.plans/ownership.md` mục 2l.
2. `.contracts/data_schema.yaml`: `log_event_names` và đoạn chú thích ngay trên nó; kiểu `latency_stats`, `percentile_pair`.
3. `bench/workflows/score_run/services.py` (`_latency`, `_latency_ui`, `_moment`, `_first_partial_start`) và các hàm nó dùng (`ui_render_points`, `RenderIndex`, `ordered_events`, `percentile_pair`, cách ghép bản ghi câu `SegmentRecord`, `configs.toml` của `score_run`: `first_partial_update_index`, `p95_percent`, `clock_tolerance_ms`, `max_unacked_ratio`).
4. `.plans/owner/gate2_checklist.md` (cách chủ dự án sẽ thu nhật ký).

## Việc 1 — Công cụ `scripts/log_tools/latency_from_log.py`

`py -3.11 scripts\log_tools\latency_from_log.py <tệp.jsonl | thư_mục_logs> [--client-id ID] [--json OUT]`

- Đọc mọi `engine-*.jsonl` (một thư mục hoặc nhiều tệp); gom theo `session_id`; bỏ qua dòng hỏng với một cảnh báo đếm số dòng (không dừng).
- Mỗi phiên in: thời điểm bắt đầu; chiều dịch, mức máy, số luồng, các gói (từ `detail` của `session_start`); số câu chốt; số bản dịch; và **ba đại lượng tới lúc giao diện vẽ** (median, p95, số mẫu) cho từng `client_id` có `ui_rendered`; kèm ba số trong engine (`finalize_ms` theo `value_ms`, `translate_only_ms`, `finalize_decode_ms`); số bản tin không có xác nhận vẽ. Phiên không có giao diện (chỉ phát lại): in số trong engine, ghi rõ "không có mốc giao diện".
- So sánh với ngưỡng Bảng 7.2 (đọc từ `scripts/log_tools/thresholds.toml`, chép nguyên giá trị Bảng 7.2 kèm dòng nguồn; **không** tự đặt số): in "đạt / không đạt / không đủ mẫu" cho mức tối thiểu và khuyến nghị.
- Thuật toán **chép từ bench**, mỗi hàm có chú thích "nguồn: bench/workflows/score_run/<tệp>:<hàm>". Mọi hằng số (`p95_percent`, `first_partial_update_index`, `clock_tolerance_ms`, `max_unacked_ratio`) đọc từ `scripts/log_tools/configs.toml`, giá trị chép từ `configs.toml` của `score_run` kèm nguồn.
- `--json`: ghi kết quả máy đọc được (chỉ số đo, không chữ).

## Việc 2 — Test (`scripts/log_tools/tests/`, `unittest`)

Mỗi test khóa một ý, dùng nhật ký tổng hợp nhỏ viết tay (không phải dữ liệu thật):
1. Một câu có `partial_emitted` → `message_sent` → `ui_rendered`: ba đại lượng đúng bằng phép tính tay.
2. Xác nhận dồn (`render_ack` với `seq` lớn nhất): bản tin có `seq` nhỏ hơn được tính theo lần vẽ đầu tiên phủ nó (đúng `RenderIndex` của bench).
3. Hai `client_id`: số tách riêng từng giao diện.
4. Bản tin không có xác nhận: bị loại khỏi mẫu, đếm đúng; vượt `max_unacked_ratio` → cảnh báo rõ (cùng ngưỡng bench).
5. Vẽ trước bản tin quá `clock_tolerance_ms` → báo lỗi đồng hồ cho phiên đó (như bench), không in số sai.
6. Phân vị: cùng định nghĩa `percentile_pair` của bench (kiểm vài mảng nhỏ có đáp án tay).
7. Dòng JSON hỏng: bỏ qua, đếm, không dừng.

Phép cắn (mỗi phép một test đỏ): (1) dùng mốc engine (`message_sent.wall_ms`) thay mốc vẽ; (2) bỏ xác nhận dồn (chỉ khớp `seq` đúng bằng); (3) đổi định nghĩa phân vị; (4) tính bản tin không xác nhận là 0 ms.

## Việc 3 — Đối chiếu với bench (bắt buộc)

Chạy công cụ trên nhật ký các lượt có giao diện của B-004 trong `E:\LiveTranslateData\b004_functional\runs\` (`ui-vi-en-r0-*`, `ui-vi-en-4core-r0-*`; nhật ký engine nằm trong thư mục lượt và `engine_data\<lượt>\logs`). So với `latency_stats` mà bench đã tính cho cùng lượt (lấy từ `report\findings_*.md` hoặc chạy lại `bench summarize`/`score` **chỉ đọc** nếu có sẵn lệnh và không ghi gì vào kho). **Phải khớp**: median và p95 lệch ≤ 1 ms, số mẫu bằng nhau, cho cả ba đại lượng giao diện và ba đại lượng trong engine. Lệch → tìm nguyên nhân; không khớp được → **dừng và báo** (không chỉnh công cụ cho vừa số).

Ghi `results/log_tools/s005_crosscheck.md` (tệp mới): lượt nào, số của công cụ, số của bench, hiệu, kết luận.

## Việc 4 — Hướng dẫn

`scripts/log_tools/README.md`: cách chạy trên thư mục `data\logs` mang về từ máy thử; cách đọc kết quả; giới hạn (đồng hồ giao diện và engine cùng máy; bộ nhớ không có trong nhật ký).

## Điểm dễ sai

1. `ui_rendered.peer_wall_ms` là đồng hồ của giao diện; mốc dứt câu là `wall_ms − value_ms` của engine. Làm **đúng như bench** (kể cả cách dùng `clock_offset_estimated` nếu bench dùng); đừng tự nghĩ cách khác.
2. Xác nhận vẽ là **dồn** (seq lớn nhất đã vẽ).
3. Nhật ký phiên web có nhiều tệp `engine-*.jsonl` (mỗi lần khởi động một tệp) và có thể có nhiều phiên; phiên đo máy (`run_calibration`) cũng ghi `final_emitted`: tách đúng theo `session_id`, và ghi rõ phiên nào là phiên đo máy nếu nhận ra được từ nhật ký (không đoán).
4. Không có giao diện thì không in ba đại lượng giao diện (không thay bằng số trong engine).

## Dừng và báo khi

- Việc 3 không khớp với bench và không tìm ra nguyên nhân.
- Nhật ký thiếu sự kiện mà hợp đồng hứa (báo kèm tên sự kiện, lượt).
- Cần sửa bench, hợp đồng, hay ghi ngoài vùng cho phép.

## Tiêu chí hoàn tất

1. `py -3.11 -m unittest discover -s scripts\log_tools\tests` xanh 3 lần; dán số. Bốn phép cắn đều làm test đỏ.
2. `s005_crosscheck.md`: khớp bench (≤ 1 ms, cùng số mẫu) trên cả hai lượt.
3. `py -3.11 .reviews\tools\check_scope.py --lanes-file .plans\lanes\wave13.toml check`: phần của làn chỉ trong `scripts/log_tools/**`, `results/log_tools/s005_*`.

## Ghi chú bàn giao

Khối checkpoint ở đầu `latency_from_log.py` (skill `07`), `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#008`.

## Báo cáo

Kết luận một dòng; tệp tạo/sửa; lệnh và kết quả thật; phép cắn; bảng đối chiếu; "Cần Orchestrator biết"; điều chưa kiểm (nhật ký từ máy công ty chưa có).
