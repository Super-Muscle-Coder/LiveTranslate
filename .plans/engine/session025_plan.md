# Plan phiên 025 — engine, TRÊN MÁY (E-014b-G1: Cổng G1, đo hai làn qua `translate_live`/HTTP)

Soạn: Orchestrator, 06/11/2026 · Bản 1.0 · Hợp đồng 2.0.0 (làm rõ 05/11, 06/11) · Làn G1 (`.plans/lanes/wave28.toml`) · Ước 3-4 giờ. **Chạy trên máy** (gói thật, `LT_PACKS_DIR`, `LT_MODELS_DIR`), máy yên, một phiên. **Điều kiện mở:** `git status --short` trống; chụp `snapshot` bằng `check_scope` (lệnh trong tệp làn) rồi mới mở phiên. Không cần cloud.
Nguồn: roadmap v2 mục 4 (G1); `audit_engine_session021g.md` (định nghĩa chỉ số); `results/engine/e014a_g0_report.md`; code `engine/tests/g0/` (tái dùng được ý tưởng, không bắt buộc).

## Mục tiêu
Kiểm các tiêu chí G1 **qua đường thật của sản phẩm**: engine chạy ở chế độ `web` (tiến trình riêng, sạch), nguồn `file` (`audio_source.kind='file'`, `realtime_factor = 1`), phiên **hai làn** (vi→en, en→vi) với gói thật, điều khiển bằng HTTP/WebSocket đúng hợp đồng: `POST /session` (lanes), `POST /session/lane`, nhận `session_notice` (`lane_ready`, `lane_switched`), `GET /session/current`, `POST /session/stop`. Chữ nhận dạng/bản dịch không ghi đĩa (quy ước 6); chỉ ghi băm/đếm/thời gian.

## Việc
1. **Harness** `engine/tests/g1/g1_lanes_http.py` (không phải test; tên không bắt đầu bằng `test_`): ghép âm thanh từ các tệp thật của kịch bản D-1a (nguồn như G0: `.plans/owner/d001_script.jsonl` và tệp âm thanh thu thật; nếu không có đủ thì dùng `test_wavs` thật, nêu rõ), vi và en xen kẽ, thành một tệp theo lịch biết trước (offset từng câu). Điều khiển đổi làn bằng đồng hồ tường đối chiếu với offset.
2. **Đo chuyển làn (chuẩn chốt):** 50 lần `POST /session/lane`; ghi (a) thời gian client từ gửi tới nhận 200 (đồng hồ đơn điệu), (b) `lane_switched.value_ms` trong nhật ký sự kiện của phiên (đồng hồ engine). Chỉ số G1 = p95 của (b); (a) là chỉ số phụ. Báo p50/p95/max. Làn cũ chốt nốt câu: báo thời gian từ lệnh tới `final_emitted` của làn cũ, **chỉ để thông tin**.
3. **Mất câu:** ba nhóm khoảng im lặng quanh lệnh đổi: ≥ 300 ms, 100-300 ms, 0-100 ms (đổi sát lúc đang nói). Mỗi nhóm ≥ 20 lần đổi. Tiêu chí: 0 mất ở nhóm ≥ 300 ms; ≤ 1 mất ở nhóm 0-300 ms **trong cả nhóm**. "Mất" = câu có trong lịch nhưng không có `final_emitted`/bản dịch; "sai ngôn ngữ", "lẫn làn" cũng đếm.
4. **Đếm e2e:** số câu chốt = số `final_emitted` = số `translated_segment` đã phát (qua WebSocket) cho từng làn; mọi `display_item` mang `lane_id` đúng làn; `segment_id` duy nhất toàn phiên, và dòng thời gian sắp theo thời điểm câu bắt đầu không đảo thứ tự các câu liền nhau của một làn.
5. **Bộ nhớ trong tiến trình sạch:** lấy mẫu private bytes/commit và working set của **tiến trình engine** (không phải harness) mỗi 5 s suốt 50 lần đổi; báo đỉnh commit (ngưỡng G1 ≤ ~4,1 GB), xu hướng đầu→cuối (trung vị 10 mẫu), và số lần nạp mô hình (kỳ vọng ASR 2, dịch 1).
6. **Dừng phiên:** 5 lần `POST /session/stop` khi cả hai làn đang có câu dở/hàng dịch; báo thời gian từ lệnh tới 200 (p50/max). So với `ENGINE_STOP_FLUSH_MS = 60 s` và hạn 75 s của ui; nếu max > 60 s thì **báo ngay** (ui đang giả định số này).
7. **Cấu hình:** chạy `full` rồi `sim4` (giả lập 4 nhân, `SetProcessAffinityMask`, ghi rõ "giả lập"). Phiên ≥ 5 phút liên tục ở `full`. Ghi máy, số nhân, phiên bản thư viện, % CPU rảnh trước khi đo (quy ước 8).

## Cổng
G1 đạt khi: mục 3 và 4 đạt; p95 (b) ≤ 300 ms; đỉnh commit ≤ ~4,1 GB và không có xu hướng tăng đáng kể; mục 6 không vượt 60 s. Một tiêu chí hỏng → **dừng, báo, không sửa mã sản phẩm**; Orchestrator quyết.

## Giao
`results/engine/g1_report.md` (kết luận một dòng; bảng từng tiêu chí: số đo, ngưỡng, đạt/không; hạn chế; chưa kiểm), `results/engine/g1.jsonl` (số thô), khối checkpoint ở tệp harness. `check_scope ... check` (đã có snapshot). Không `git add/commit/push`.

## Không làm
Không sửa mã sản phẩm, `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md ui/ bench/ packaging/ scripts/`, tệp `results/` cũ. Không `taskkill /IM`; không tiến trình nền ngoài repo (tiến trình engine do harness khởi động phải do harness dừng); không chạy hai phép đo cùng lúc; không ghi chữ nhận dạng/bản dịch ra đĩa.

## Dừng và báo khi
Tiêu chí G1 hỏng; engine web không nhận phiên hai làn với gói thật; hợp đồng không đủ để điều khiển đo (nêu điểm nào); cần ghi chữ ra đĩa để đối chiếu (không được: dùng băm).
## Chưa thuộc phiên này
Micro thật, người thật, máy ITM (D-2); chất lượng (O-4); đóng gói (P-003).
