# Audit E-014a-G0 (trên máy) — Orchestrator, 06/11/2026

Kết luận: **Cổng G0 ĐẠT. Phiên Đạt có điều kiện.** `translate_model_lock` giữ `"per_model"`. Chưa có số nào về `translate_live`/HTTP: G1 còn mở.

## Tôi đã tự đối chiếu (không chạy lại được phép đo vì cần gói thật và máy yên; đọc từ tệp thô)
- `e014a_g0.jsonl` (9 dòng): `g0_ct2_threads` full/sim4 n=2000, mismatch A/B = 0, hung = [], lỗi = [], complete, pass; dòng n=300 có `peak_inflight_translate_calls = 2`. Thời gian tuần tự/đồng thời 474,7/471,6 s và 505,7/504,8 s: hai luồng vào cùng lúc thật nhưng không nhanh hơn (CT2 xếp hàng) — kết luận "không có lợi tốc độ" đúng với số.
- `g0_switch50` full/sim4: 50 lần đổi, 66 câu chốt = 66 `final_emitted` = 66 ok, mất/giảm/sai ngôn ngữ/lẫn = 0, `set_lane_gate` 0 ms, làn cũ chốt nốt p95 1695,8 ms (full) và 1970,6 ms (sim4). Khớp báo cáo.
- `g0_giam` ×2: 16/16 ok. `g0_one_lane` 368 s: 90 = 90 = 90. Dòng đầu (12 câu, nghỉ 300 ms) là lỗi đặt phép đo, được giữ lại và nêu rõ — tốt.
- pytest Windows gói thật: mốc 7 đỏ, rồi 6, 5, 5 (log thô có đủ, hai tệp run2/run3 khác md5 — chạy thật hai lần). Năm đỏ ổn định đúng như báo cáo.
- Phạm vi: chỉ `engine/tests/g0/` (công cụ, tên `g0_*.py`, pytest không nhặt) và `results/engine/e014a_*`; không đổi mã sản phẩm. Tệp `e014a_pytest_baseline.txt` agent xóa là tệp của chính phiên này, chưa vào git (tự thú trong báo cáo): chấp nhận, không phải xóa số đo cũ.

## Quyết định cho các mục agent hỏi
1. **Chỉ số "chuyển làn ≤ 300 ms (p95, phía engine)" của G1:** là thời gian từ lúc engine nhận `POST /session/lane` tới lúc cổng làn mới mở và `lane_switched` được phát (đo qua `translate_live`, không qua Router). Số ở Router là 0 ms nên **chưa đủ**: G1 phải đo lại qua `translate_live`. Thời gian làn CŨ chốt nốt câu (p95 1,7-2,0 s) là hành vi do thiết kế (hợp đồng: làn tạm dừng phải chốt nốt câu), **báo như chỉ số thông tin, không phải ngưỡng**; ghi vào doc 03 khi làm bản v2.
2. **Câu "giảm" ở im 1500 ms:** ghi là **chưa rõ nguyên nhân**; không tái hiện trên cổng sản phẩm (2×16/16). Chấp nhận như rủi ro R5 còn mở; theo dõi ở G1 và D-2, không dựng lại công cụ E-013.
3. **Năm đỏ thường trực khi có gói thật** là test cũ chưa theo 2.0.0 (3 e2e `replay-web` gửi `session_request` kiểu 1.3.0 thiếu `lanes`; 2 test `recognize_speech/test_real_models.py` đọc `detail` không có `;lane=`). Đây là khoảng hở của audit 25c: các test này tự bỏ qua trên cloud nên "0 đỏ" không bao gồm chúng. **Sửa test (chỉ đổi hình dạng theo hợp đồng, không nới) ở E-015**, cùng: test chập chờn `test_browser_open_failure_is_only_a_warning` (đỏ 1/3 lần), và hai test dịch thật in tiếng Việt ra console cp1258 (`UnicodeEncodeError` ở `print` của test; làm test không phụ thuộc mã hóa console, vì máy mục tiêu là Windows tiếng Việt).
4. **RAM tuyệt đối** không dùng được (harness giữ 12-19 GB). Ngưỡng "đỉnh commit ≤ ~4,1 GB" của G1 chưa kiểm; đo lại ở tiến trình sạch trong G1. Xu hướng +45-50 MB sau 50 lần đổi chấp nhận làm bằng chứng "không rò" ở mức Router.

## Điều kiện đóng G1 (chưa làm)
(a) 50 lần đổi và phiên 2 làn qua `translate_live`/`POST /session/lane` với gói thật; (b) p95 chuyển làn theo định nghĩa mục 1; (c) đỉnh commit tiến trình sạch; (d) e2e số câu chốt = số `final_emitted` qua `replay`; (e) micro thật.

## Chưa kiểm (từ báo cáo, giữ nguyên)
Micro thật; máy yếu thật (chỉ giả lập 4 nhân trên i5-12450HX); một giọng, 200 câu lặp vòng; nguyên nhân câu "giảm"; bench trên nhật ký `lane=` thật.
