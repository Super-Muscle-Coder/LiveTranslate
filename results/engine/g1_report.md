# Báo cáo G1 (trên máy) — hai làn qua HTTP/WebSocket, gói thật

Ngày 06/11/2026 · Plan: `.plans/engine/session025_plan.md` · Hợp đồng 2.0.0 · Harness: `engine/tests/g1/g1_lanes_http.py` (công cụ, không phải test) · Số thô: `results/engine/g1.jsonl` · Không đổi mã sản phẩm.

## Kết luận

**G1 KHÔNG ĐẠT: mất câu ở nhóm đổi sát 0-100 ms (3 câu, ngưỡng ≤ 1 cho nhóm 0-300 ms), tái hiện y hệt ở `full` và `sim4`.** Các tiêu chí còn lại đạt. Theo plan: dừng, báo, không sửa mã sản phẩm; Orchestrator quyết.

Máy: i5-12450HX (12 luồng logic), RAM 32 GB, Windows 11, Python 3.11.9, sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4. CPU rảnh trước phép đo chính: 90,3% (full), 85,3% (sim4). `sim4` là GIẢ LẬP 4 luồng logic (SetProcessAffinityMask lên tiến trình engine). Hồ sơ máy: tier `recommended` (calibration) ở cả hai.

Cách đo: tiến trình `main.py --mode web --no-browser` riêng, nguồn `file` realtime 1, phiên 2 làn (vi=1, en=2), 67 lượt xen kẽ vi/en thật (test_wavs), 66 lần `POST /session/lane`, nghỉ 1000 ms giữa lượt, 10 s im lặng đầu. Câu kỳ vọng: hai phiên một làn (vi, en) cùng tệp, chỉ giữ trong bộ nhớ.

## Bảng tiêu chí

| Tiêu chí | Ngưỡng | full | sim4 (giả lập) | Đạt |
|---|---|---|---|---|
| p95 chuyển làn (b) `lane_switched.value_ms` | ≤ 300 ms | p50 0,0 / p95 0,0 / max 0,0 ms (n=66) | như full | Đạt (xem lưu ý 1) |
| (a) client gửi → 200 (phụ) | thông tin | p50 16,0 / p95 43,3 / max 47,0 ms | p50 16,0 / p95 31,8 / max 47,0 | — |
| Làn cũ chốt nốt câu (thông tin) | không ngưỡng | p50 1427 / p95 2295 / max 2371 ms (n=32, 34 lần không có câu dở trong 6 s) | p50 1386 / p95 2902 / max 4143 (n=33) | — |
| Mất câu, nhóm ≥ 300 ms (22 lần đổi) | 0 | 0 | 0 | Đạt |
| Mất câu, nhóm 100-300 ms (22 lần) | tổng 0-300 ms ≤ 1 | 0 | 0 | Đạt riêng nhóm |
| Mất câu, nhóm 0-100 ms (22 lần) | (cùng ngưỡng ≤ 1 cho cả 0-300 ms) | **3** | **3** | **KHÔNG** |
| Câu ok / degraded / lost / thiếu bản dịch | — | 84 / 0 / 3 / 0 | 84 / 0 / 3 / 0 | — |
| Sai ngôn ngữ (language khác làn) | 0 | 0 | 0 | Đạt |
| "Lẫn làn": mục gán vào lượt nhưng khác `lane_id` của lượt | 0 | **3** | **3** | **KHÔNG** (xem dưới) |
| Câu chốt WS = `final_emitted` = bản dịch, làn 1 | bằng nhau | 34 = 34 = 34 | 34 = 34 = 34 | Đạt |
| Câu chốt WS = `final_emitted` = bản dịch, làn 2 | bằng nhau | 53 = 53 = 53 | 53 = 53 = 53 | Đạt |
| `session_summary` / transcript | bằng WS | 87 = 87 = 87 (final và dịch), `source_ended`, 0 chunk rớt | như full | Đạt |
| `segment_id` duy nhất; dịch đúng `lane_id`; `seq` WS liền; đảo thứ tự trong làn | duy nhất; 0; liền; 0 | đúng; 0; đúng; 0 | như full | Đạt |
| Đỉnh commit tiến trình engine (cả đời tiến trình) | ≤ ~4,1 GB | 3774,3 MB | 3736,4 MB | Đạt |
| Xu hướng commit 10 mẫu đầu → cuối (5 s/mẫu, 106 mẫu, phiên 8,5 phút) | không tăng đáng kể | +9,9 MB | +13,3 MB | Đạt |
| Phiên liên tục ≥ 5 phút ở `full` | ≥ 5 phút | 526 s thời gian thực, 8,5 phút tiếng | — | Đạt |
| Nạp mô hình | ASR 2, dịch 1 | full: mt-envit5 1, asr-vi 1, asr-en 1 (trong các phiên tham chiếu, phiên chính 0 vì đã nạp) | sim4: không thấy `pack_loaded` trong phiên (đã nạp lúc hiệu chuẩn lại, trước phiên) | Đạt ở full; sim4 không kiểm được số lần |
| `POST /session/stop` khi đang nói, 5 lần | ≤ 60 s (hạn ui 75 s) | p50 188 / max 343 ms; cả 5 lần 200 `user_stop`, thông báo `session_stopped` 1 lần | p50 219 / max 375 ms | Đạt |

## Chỗ hỏng: mất câu ở lần đổi sát 0-100 ms

- 3 câu mất, đều là **câu cuối của lượt en (làn 2)**, lượt 15, 39, 45; tức đúng ba trong 11 lần đổi có mẫu "lệnh đến 50 ms sau khi người nói en dứt tiếng" (lệnh k = 15, 39, 45). 8 lần đổi cùng mẫu còn lại, 11 lần mẫu "50 ms trước người nói kế tiếp" và mọi lần đổi vi → en ở mẫu này, đều không mất câu.
- Số `final_emitted` bằng số câu chốt phát ra: câu **không bao giờ được engine chốt** (không phải mất ở đường phát/WS).
- Cùng ba lượt ở `full` và `sim4`, nên có tính xác định, không phải ngẫu nhiên do tải.
- Số mục "lẫn làn" = 3, bằng số câu mất; tôi **không** kiểm riêng xem hai tập này trùng nhau từng mục (không lưu chữ ra đĩa). Nếu trùng, nghĩa là phần cuối của câu en bị làn vi nhận sau khi cổng đổi. Chưa kết luận nguyên nhân.
- Hợp đồng nói làn bị tạm dừng PHẢI chốt nốt câu dở; trường hợp này (cổng đóng 50 ms sau cuối tiếng nói, trước khi VAD hết thời gian im lặng) không được thỏa ở làn 2.

## Hạn chế

1. **(b) = 0,0 ms ở mọi lần:** theo định nghĩa của hợp đồng/audit (từ lúc nhận lệnh tới lúc cổng đổi), `set_lane_gate` chỉ đặt mục điều khiển vào hàng đợi nên trả ngay. Đạt ngưỡng một cách tầm thường; (a) 16 ms p50 phản ánh độ trễ HTTP thực.
2. Mốc audio của lệnh đổi ước lượng từ lúc nhận `session_ready` (`lane_switched` không mang `stream_ms`). Độ lệch giữa lệnh và mốc mục tiêu: p50 14-16 ms, p95 30-38 ms, max 39 ms. Nhóm 0-100 ms mục tiêu 50 ms nên sai số này không nhỏ so với nhóm.
3. Phân nhóm mất câu theo mẫu mục tiêu (min của im lặng trước/sau lệnh); câu mất gán cho lệnh gần cạnh lượt nhất.
4. Chỉ một giọng, kịch bản 5 tệp en + 3 tệp vi lặp vòng, câu kỳ vọng lấy từ chính engine (phiên một làn), không phải bản gốc người; so khớp bằng độ giống từ (≥ 0,9 ok, ≥ 0,5 tìm thấy).
5. `sim4` hiệu chuẩn lại (`force_recalibration`) trong tiến trình đã ghim 4 luồng; nạp mô hình xảy ra lúc hiệu chuẩn nên không đếm được trong phiên.
6. Hai lần đo, không lặp thêm ngoài smoke harness (6 lần đổi, không tính vào số trên).
7. Nhắc lại: plan ghi `POST /session`; hợp đồng là `POST /session/start` (đã dùng theo hợp đồng).

## Chưa kiểm

Micro thật; người thật; máy yếu thật (chỉ giả lập 4 luồng trên CPU mạnh); nguyên nhân mất câu ở lần đổi 50 ms sau cuối tiếng nói; mẫu đổi trong khi đang nói (lệnh trước cuối câu); câu "giảm" ở im 1500 ms (không xuất hiện: 0 degraded ở 87 câu); ngưỡng Bảng 7.2 trên máy tối thiểu.
