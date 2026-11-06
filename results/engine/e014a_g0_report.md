# Báo cáo E-014a-G0 (trên máy) — Cổng G0 và các phép đo nền nhiều làn

Ngày 06/11/2026 · Plan: `.plans/engine/session021g_plan.md` · Hợp đồng 2.0.0 · Ghi: `engine/tests/g0/` (2 công cụ, không phải test), `results/engine/e014a_*`. Không đổi mã sản phẩm.

## Kết luận

**G0 mục 1 ĐẠT** (bản dịch đồng thời y hệt tuần tự, 0 lệch/treo/lỗi), nhưng **hai luồng không chạy nhanh hơn tuần tự** (CT2 xếp hàng trong mô hình): `translate_model_lock` **giữ `"per_model"`**, không đổi Config. 50 lần đổi cổng: 66/66 câu đúng, 0 mất, không thêm bản sao mô hình. Chưa làm được: tái hiện câu "giảm" bằng đúng công cụ E-013 (công cụ cũ không chạy được với 2.0.0). pytest trên Windows vẫn có 5 test đỏ thường trực (xem dưới).

Máy: Intel i5-12450HX, RAM 32 GB, Windows 11, Python 3.11, CPU rảnh 78-85% lúc đo. `full` = toàn bộ nhân; `sim4` = GIẢ LẬP 4 luồng logic (SetProcessAffinityMask). Phiên bản thư viện nằm trong `machine` của từng dòng `e014a_g0.jsonl`.

## G0 mục 1 — an toàn luồng CT2 (`e014a_g0.jsonl`, kind `g0_ct2_threads`)

Cách đo: một phiên hai làn (vi→en, en→vi) trên MỘT mô hình envit5 (nạp 1 lần), qua `TranslateTextRouter` thật với `translate_model_lock = "none"` (đặt trong công cụ). Hai luồng, mỗi luồng 2000 câu, xen kẽ hai chiều; so băm bản dịch từng câu với chạy tuần tự cùng danh sách.

| Cấu hình | n/luồng | lệch | treo | lỗi | tuần tự | đồng thời |
|---|---|---|---|---|---|---|
| full | 2000 | 0 | 0 | 0 | 474,7 s | 471,6 s |
| sim4 (giả lập) | 2000 | 0 | 0 | 0 | 505,7 s | 504,8 s |
| full (dò chồng lấn) | 300 | 0 | 0 | 0 | 74,9 s | 72,5 s |

- Đỉnh số lệnh `translate_tokens` cùng lúc ở ranh giới Python = **2** (hai luồng thật sự vào cùng lúc), nhưng thời gian đồng thời bằng thời gian tuần tự: CT2 (`inter_threads=1`) xếp hàng bên trong. Đây là phép cắn (l): kết quả y hệt nhưng **không có lợi tốc độ**.
- **Hạn chế:** nguồn chỉ 200 câu thật (`.plans/owner/d001_script.jsonl`, 100 vi + 100 en), lặp vòng tới 2000 mỗi luồng. Lặp câu vẫn kiểm đúng đua luồng, nhưng đa dạng đầu vào thấp. Bản dịch chỉ ghi băm.

## Giá trị `translate_model_lock`

Giữ **`"per_model"`**. Lý do: `"none"` không nhanh hơn (số liệu trên) nên không có gì để đánh đổi; `per_model` đã cho hai làn KHÁC mô hình dịch song song. Không sửa Config nào.

## Câu "giảm" ở im 1500 ms (G0 mục 2)

**Chưa tái hiện bằng công cụ E-013.** `lane_spike.py` gọi API 1.3.0 (`begin_translation` không có `lane_id`/`targets`), `ValueError` ở Router 2.0.0; không được sửa `spikes/`. Thay bằng harness mới `engine/tests/g0/g0_lanes.py` chạy trên cổng làn THẬT của sản phẩm: 12 lượt luân phiên vi/en, im 1500 ms, 2 lần lặp (`full`): **16/16 câu `ok`, 0 giảm, 0 mất** mỗi lần. Tức câu "giảm" của P1b/P2 **không xuất hiện trên cổng sản phẩm** trong 2 lần chạy; nguyên nhân ở nguyên mẫu E-013 vẫn **chưa rõ** (không có bằng chứng thêm). Hai lần chưa đủ để nói nó biến mất hẳn.

## 50 lần đổi cổng (kind `g0_switch50`)

Phiên một chiều, hai làn (nạp trước), 51 lượt vi/en thật, nghỉ 300 ms, đổi cổng đúng lúc câu dứt, phát thời gian thực (357 s).

| | full | sim4 (giả lập) |
|---|---|---|
| lần đổi | 50 | 50 |
| câu chốt / `final_emitted` / đúng (ok) | 66 / 66 / 66 | 66 / 66 / 66 |
| mất / giảm / sai ngôn ngữ / lẫn | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| lỗi dịch | 0 | 0 |
| lần nạp mô hình trong phiên | ASR 2 (vi, en), dịch **1** | như full |
| `set_lane_gate` (gọi đến khi trả) | p50 = p95 = max = 0,0 ms (làm tròn 0,1 ms) | như full |
| từ lệnh đổi tới câu chốt của làn cũ | p50 195,5; p95 1695,8; max 1735 ms | p50 195,5; p95 1970,6; max 2391 ms |
| RAM private, 10 lần đầu → 10 lần cuối (trung vị) | +45,3 MB | +50,1 MB |
| RAM working set, như trên | +66,0 MB | +72,8 MB |

- **Không thể so với "≈ 31 ms" của E-013:** số đó là chỉ số khác của nguyên mẫu. Ở sản phẩm, `set_lane_gate` chỉ đặt mục điều khiển vào hàng đợi nên trả ngay; độ trễ có ý nghĩa là thời gian làn cũ chốt nốt câu (cột "từ lệnh đổi"), p95 ≈ 1,7-2,0 s vì làn cũ chờ im lặng nội bộ để chốt câu dở. **Orchestrator cần quyết** chỉ số nào là "p95 chuyển cổng" của Bảng 7.2/roadmap.
- **RAM tuyệt đối không dùng được:** harness tạo thêm phiên "chạy một mình" để lấy câu kỳ vọng nên tiến trình giữ ~12-19 GB commit. Chỉ có xu hướng (+45-50 MB private qua 50 lần đổi) và việc nạp trong phiên (ASR 2, dịch 1) là đáng tin; lúc nạp phiên, commit tăng 15,9 → 18,8 GB (+2,9 GB cho 3 mô hình). Chưa đo RAM tiến trình sạch (nên chạy lại với tiến trình riêng nếu cần số tuyệt đối).

## e2e một làn ≥ 5 phút (kind `g0_one_lane`)

Ở mức Router (không qua `replay`/translate_live): 30 vòng 3 tệp vi thật, nghỉ 1500 ms, 368 s thời gian thực (3,85 phút tiếng nói). **90 câu chốt = 90 sự kiện `final_emitted` = 90 bản dịch; 90/90 ok**, 0 lỗi. Lần đầu (nghỉ 300 ms) cho kết quả kém vì VAD gộp lượt liền nhau; đó là lỗi đặt phép đo, dòng đó còn trong `e014a_g0.jsonl`. Lỗi đã nêu: e2e qua `engine replay-web` đỏ (xem dưới), nên **chưa kiểm** đường đi qua `translate_live`.

## pytest toàn bộ trên Windows (gói thật, `PYTHONUTF8=1`)

| Lần | Kết quả |
|---|---|
| mốc đầu (không UTF-8) | 7 failed, 2405 passed, 3 skipped (933,7 s) — 2 test dịch thật đỏ chỉ vì console cp1258 |
| 1 | 6 failed, 2406 passed, 3 skipped |
| 2 | 5 failed, 2407 passed, 3 skipped |
| 3 | 5 failed, 2407 passed, 3 skipped |

Đỏ ổn định (5, mọi lần): `e2e/test_e2e_replay_web.py` ×3 (gửi `session_request` kiểu 1.3.0, Router đòi `lanes`), `recognize_speech/test_real_models.py` ×2 (`decode_ms` đọc `detail` cũ; nay `decode_ms=<x.y>;lane=1`). **Chỉ lần 1 đỏ thêm** `web/test_web_server_real.py::test_browser_open_failure_is_only_a_warning` (không đỏ ở lần 2, 3: chập chờn, chưa tìm nguyên nhân). Tôi không sửa test nào (điều cấm 11); cần Orchestrator xếp việc sửa. So với báo cáo cloud (17 đỏ, tất cả đối chiếu hợp đồng, 48 skip): trên Windows với gói thật chỉ còn 3 test skip (cloud: 48), các test đối chiếu hợp đồng đã xanh (E-014b/c đã vào), và 13 test Windows-only cloud khai skip không còn nằm trong danh sách đỏ (không kiểm riêng từng test). Cloud không khai test nào "hỏng do nền tảng Linux" (0 hỏng), nên không có mục nào để chuyển đỏ → xanh.

## Kiểm phạm vi và thư mục tạm

`check_scope.py --lanes-file .plans\lanes\wave24.toml check`: `ok: true`, làn E-014a 7 tệp, ngoài làn 0, cấm 0. Đã xóa `engine/tests/g0/_g0_work`. Không `git add/commit`.

## Chưa kiểm

Micro thật; máy yếu thật (chỉ giả lập 4 nhân trên CPU mạnh); một giọng, nguồn dịch chỉ 200 câu; RAM tuyệt đối sạch; đường e2e qua `translate_live`/`replay`; nguyên nhân câu "giảm"; test chập chờn `test_browser_open_failure_is_only_a_warning`; bench trên nhật ký `lane=` mới.
