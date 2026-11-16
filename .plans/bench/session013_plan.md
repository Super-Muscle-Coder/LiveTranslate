# Plan phiên 013 — bench, TRÊN MÁY (B-013: đo cuối S5-A một lần trên bộ kiểm tra t7, v3 so với v4)

Mã: B-013 (v4, nhóm A, thực hiện S5-A) · Soạn: Orchestrator, 16/11/2026 · Bản 1.0 · Hợp đồng **2.2.0** (không đổi) · Làn B-013 (`.plans/lanes/wave48.toml`) · Ước **3-4 giờ** · Trên máy (Windows), **máy yên, cắm điện**, không cần mạng.
**Điều kiện mở:** `git status --short` trống; snapshot wave48. `LT_MODELS_DIR=E:\LiveTranslate_models`, không đặt `LT_PACKS_DIR`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 8, 11), skill `wca-implementation` (`SKILL.md`, `07`, `08`), `bench/README_dev.md` (`run`, `summarize`), **`.plans/v4/lock_a_v4.md`** (ngưỡng đã khóa; bạn không kết luận), `results/bench/b011_report.md` (cách chạy và đo nền CPU đã dùng), `results/bench/b011_make_orders.py` (mẫu đơn).

## Nguồn gốc
Khóa A-v4 so cấu hình v3 (gói `asr-en-parakeet` 1.0.0) với v4 (2.0.0, Parakeet Unified) trên bộ kiểm tra t7 (L2-ARCTIC, 4 người nói tiếng Việt, S-019). **Bộ kiểm tra dùng một lần:** bạn chạy và ghi số, không xếp hạng, không kết luận đạt/trượt; Orchestrator tính A1-A6.

## Cấu hình (chỉ khác gói tiếng Anh)
| Nhãn | Gói (thư mục `E:\LiveTranslate_models\…`) |
|---|---|
| `v3` | `packs_v3\`: vad-silero-1.0.0, asr-vi-zipformer-1.0.0, **asr-en-parakeet-1.0.0**, mt-envit5-1.1.0 |
| `v4` | `packs_v4\`: vad-silero-1.0.0, asr-vi-zipformer-1.0.0, **asr-en-parakeet-2.0.0**, mt-envit5-1.1.0 |

Chung: mã engine hiện tại (HEAD), `vad_min_silence_ms` 450 (không sửa gì), `tuning` như B-011 (`asr_threads 1`, `mt_threads 2`, partial bật 500-1500 ms), `cpu_core_limit` null, `engine_data_root` mới cho từng lần chạy (kho thuật ngữ người dùng trống).

## Việc
1. **Chuẩn bị.** Ghi HEAD, máy, phiên bản thư viện, SHA-256 của 4 zip mỗi cấu hình (trùng các số trong audit B-010/B-012). Viết `results/bench/b013_make_orders.py` (chép từ mẫu B-011, **cho phép** `split = test` chỉ với hai bộ `v4test-l2vi-*`; vẫn từ chối `v3test-*`). Đơn:
   - **T-read:** `E:\LiveTranslateData\datasets\v4test-l2vi-read`, 400 đoạn, en→vi, `repeat_count` 2.
   - **T-suit:** `E:\LiveTranslateData\datasets\v4test-l2vi-suitcase`, 4 đoạn, en→vi, `repeat_count` 2.
   - **D-vi (cho A5):** clip tiếng Việt `split = selection` của `v3dev-t1`..`t4` (38 đoạn), vi→en, `repeat_count` 1.
   - Mỗi đơn × hai cấu hình; nhãn `b013-<đơn>-<v3|v4>`; `out_dir` `E:\LiveTranslate_work\out_b013\`.
2. **Thứ tự chạy xen kẽ** để máy trôi không thiên về một cấu hình: T-read v3, T-read v4, T-suit v3, T-suit v4, D-vi v3, D-vi v4. Trước mỗi lần chạy đo CPU nền 60 s như B-011 (trung bình ≤ 15 %, ghi giá trị; trượt thì đợi 2 phút đo lại, tối đa 5 lần rồi chạy và ghi `noisy_baseline`).
3. **Theo dõi tiến độ mỗi 10 phút (bắt buộc).** Chạy mỗi `bench run` ở **nền**, chuyển stdout/stderr vào `results/bench/b013_log_<nhãn>.txt`, ghi PID. Sau đó lặp: chờ **10 phút** (`sleep` ≤ 600 s trong một lệnh), rồi ghi **một dòng** vào `results/bench/b013_progress.log`: giờ hệ thống, nhãn, PID còn sống hay không, số thư mục lần chạy đã có `run_manifest.json`, dòng cuối của nhật ký (không chứa chữ nhận dạng), dung lượng trống ổ E. Không có dòng nhật ký mới trong **30 phút** liên tiếp mà PID vẫn sống → coi là treo.
   - **Tiến trình chết hoặc treo:** dừng **đúng PID mình đã ghi** (không giết theo tên), chuyển thư mục lần lặp dở sang `E:\LiveTranslate_work\out_b013_failed\`, ghi lý do vào progress log, chạy lại **lần lặp đó** (các lần lặp đã có `run_manifest.json` giữ nguyên). Tối đa **2 lần chạy lại** cho mỗi nhãn; quá thì dừng toàn phiên và báo.
   - Lần chạy lại trên bộ kiểm tra không vi phạm quy tắc "dùng một lần" (không ai xem kết quả lần hỏng); ghi rõ trong báo cáo.
4. **Chấm.** Sau mỗi cặp v3/v4 xong: `bench summarize` với `run_dirs` = các lần của v4, `baseline_run_dirs` = các lần của v3, `bootstrap_rounds` 2000, `output_dir` `results/bench/b013_summary/<đơn>/`. (Hạt bootstrap của bench là `20261023`, khác hạt khóa; Orchestrator tự tính A1 theo hạt khóa, bạn không cần.)
5. **Tổng hợp số (không kết luận):** `results/bench/b013_aggregate.py` gộp mẫu thô từ nhật ký engine (cách của B-011): theo cấu hình × đơn: WER, CER (từ `summarize`), WER theo người nói (T-read), `finalize_ms` trung vị/p95, thời gian tới khi bản dịch hiện trung vị/p95 (mốc engine: dứt câu → `translate_done`, nếu `summarize` đã có thì lấy từ đó), RAM đỉnh, CPU p95, số `final_emitted`, `unassigned_segments`. Với D-vi: số câu chốt và **số câu chữ chốt trùng hoàn toàn giữa v3 và v4** (so bằng mã, theo `segment_id`/thứ tự; in **số đếm**, không in chữ).

## Bảo mật bộ kiểm tra
**Không in, không trích, không dán** chữ tham chiếu hay chữ nhận dạng/bản dịch của T-read, T-suit (kể cả trong progress log, báo cáo, tin nhắn). Chỉ số và số đếm. Nếu `summarize` sinh báo cáo có câu ví dụ, không mở phần đó và không chép vào báo cáo của bạn.

## Giao
`results/bench/b013_report.md`: kết luận một dòng (chỉ "đã đo đủ / thiếu gì"); bảng cấu hình (HEAD, SHA-256 gói); CPU nền từng lần; bảng số theo cấu hình × đơn; WER theo người nói; số trùng D-vi; số lần chạy lại và lý do; trích progress log (số dòng, khoảng thời gian, sự cố); **chưa kiểm**. Tệp `b013_*` khác: đơn, nhật ký, progress log, `aggregate.json`, `summary/`. Khối checkpoint giao thức 07.

## Không làm
Chỉ ghi `results/bench/b013_*` và ngoài kho `E:\LiveTranslate_work\out_b013*`, `E:\LiveTranslate_work\engine_data_b013*`. Không sửa mã, cấu hình, hợp đồng, gói, bộ dữ liệu. Không chạy thêm cấu hình nào ngoài bảng trên, không chạy lại khi không có sự cố. Không kết luận đạt/trượt. Không `git add/commit/push`; không tải gì; không giết tiến trình theo tên.

## Dừng và báo khi
SHA-256 gói khác số đã audit; `import-pack` lỗi; một nhãn hỏng quá 2 lần; ổ E còn dưới 10 GB; cần sửa mã hay cấu hình.
