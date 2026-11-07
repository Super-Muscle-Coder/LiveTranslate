# Báo cáo E-016 (trên máy) — đóng cổng sát cuối tiếng nói; chạy lại G1

Ngày 06/11/2026 · Plan `.plans/engine/session026_plan.md` · Hợp đồng 2.0.0 · Máy: i5-12450HX, 32 GB, Windows 11, Python 3.11.9 · Không ghi chữ ra đĩa.

## Kết luận
**Giả thuyết của plan SAI: engine không làm mất câu. Cái "mất" ở G1 là câu đã được chốt nhưng `end_stream_ms` nằm sau âm thanh thật ~0,75 s (quãng im lặng nội bộ của `_settle`), nên harness gán nhầm sang lượt kế. Đã sửa vị trí báo ra; G1 chạy lại (`full` và `sim4`, 132 lần đổi) đạt: 0 mất, 0 lẫn làn.**

## Cửa sổ mất trước / sau
- **Quét d = 0..300 ms (bước 10) + đối chứng 1500 ms**, VAD và nhận dạng THẬT, qua đường `set_lane_gate` (hoạt động đóng mọi cổng), 5 tệp en (parakeet 0; moonshine-base 0, 1; moonshine-tiny 0, 1) và 3 tệp vi. Trước sửa (các biến thể: dẫn đầu 0/100/300/600 ms, chữ tạm bật/tắt, lệnh đến sớm/muộn): **số câu chốt luôn bằng đối chứng ở mọi d, không câu nào mất, không nhân đôi** (en: 2,1,2,1,2 câu mỗi tệp; vi: 1,1,1). Cửa sổ mất [d1, d2] = **rỗng**.
- Sau sửa (bản cuối): cùng kết quả (WRONG COUNT = []).
- Cái sai trước sửa là **vị trí cuối câu**: với tệp en 2 và en 4, `end_stream_ms` vượt âm thanh thật 708-714 ms ở d = 0-100 và 54 ms ở d = 300; vi 2: 46-50 ms ở d = 0-50 (phép cắn, `/tmp`-log đã tóm trong mục dưới). Sau sửa: 0 trường hợp vượt.

## Nguyên nhân (bằng chứng)
`results/engine/e016_diag.jsonl` (G1 `full` trên mã chưa sửa, chỉ số và mốc, không chữ): cả bốn lượt "mất" (9, 15, 39, 45; lệnh đến 50 ms sau cuối tiếng nói) có `final_emitted ... lane=2` 1,1-2,5 s sau lệnh, với `stream_ms` = cuối lượt + 791..799 ms. Đánh giá G1: `wrong_lane = 4`, `stray_finals = 0`: bốn câu được gán sang lượt vi kế (cách cuối lượt 800 ms, cách đầu lượt kế ~200 ms). "Mất" và "lẫn làn" là CÙNG bốn mục (báo cáo G1 ghi 3/3; lần chạy này 4/4). Với VAD thật đoạn hoàn tất gồm cả im lặng cuối và `_settle` nạp im lặng nội bộ, nên cuối đoạn ≈ cuối âm thanh thật + 0,45-0,75 s. Trường hợp nhóm ≥ 100 ms không gặp vì cuối đoạn vẫn trong SLACK của harness.

## Sửa
`engine/workflows/recognize_speech/services.py`: `_Run._real_end` (mẫu cục bộ cuối của âm thanh thật, đặt đầu `_settle`, xóa cuối). `_commit` giải mã đúng đoạn VAD như cũ, nhưng vị trí báo ra (`end_stream_ms`, log) bị kẹp vào `_real_end` (≥ đầu đoạn). Không đổi hợp đồng, không hằng mới, không đổi đường chốt thường. Lần thử đầu kẹp cả vùng giải mã làm 1 câu giảm (0,857, `results/engine/e016_g1_rerun_v1_clamp_decode.jsonl`); bản cuối chỉ kẹp vị trí báo.
Test khóa: `engine/tests/recognize_speech/test_gate_close_end.py` (VAD giả có im lặng cuối như sherpa, 6 giá trị d, chạy mọi nơi) và `test_gate_close_real.py` (quét d thật, `-m models`, bỏ qua khi thiếu `LT_MODELS_DIR`; biến môi trường `E016_*` chỉ để thu hẹp khi chẩn đoán).

## G1 chạy lại (`results/engine/e016_g1_rerun.jsonl`, 132 lần đổi, 44 mỗi nhóm)
| Tiêu chí | Ngưỡng | full | sim4 (giả lập 4 luồng) |
|---|---|---|---|
| (a) client gửi → 200, p95 | ≤ 300 ms | 32,0 (max 109) | 47,0 (max 94) |
| (b) `lane_switched.value_ms` p95 (thông tin) | — | 0,0 | 0,0 |
| Mất câu nhóm ≥ 300 / 100-300 / 0-100 | 0 / tổng 0-300 ≤ 1 | 0 / 0 / 0 | 0 / 0 / 0 |
| Câu ok / giảm / mất | — | 173 / 0 / 0 | 173 / 0 / 0 |
| Lẫn làn (`wrong_lane`) | 0 | 0 | 0 |
| Sai ngôn ngữ, stray | 0 | 0, 0 | 0, 0 |
| Final WS = `final_emitted` = dịch, làn 1 / 2 | bằng nhau | 67=67=67 / 106=106=106 | như full |
| Làn cũ chốt nốt (thông tin) p50/p95/max | — | 1430 / 2430 / 3114 ms (n=66) | 1068 / 2083 / 2302 (n=73) |
| Đỉnh commit | ≤ ~4,1 GB | 3772,2 MB | 3737,5 MB |
| Xu hướng commit (đầu → cuối) | không tăng đáng kể | +19,0 MB | +12,0 MB |
| `POST /session/stop` 5 lần (max) | ≤ 60 s | 375 ms, 5 × `user_stop` | 344 ms, 5 × `user_stop` |

Lần chạy 66 lần đổi trước (mã kẹp cả vùng giải mã) cũng 0 mất / 0 lẫn làn nhưng 1 câu giảm (ratio 0,857); đã thay.

## "Lẫn làn" = 3 (G1) có trùng ba câu mất không?
Có: ở lần chẩn đoán trên mã chưa sửa, `wrong_lane` = 4 = số "mất" = 4, cùng lượt 9/15/39/45 và đều là câu có final ở lượt kế; sau sửa cả hai về 0. Không có lỗi lẫn làn riêng. (Đếm theo chỉ số lượt, không ghi chữ.)

## pytest toàn bộ ×3 (Windows, gói thật, tuần tự)
`LT_PACKS_DIR=E:\LiveTranslate_models\packs`, `LT_MODELS_DIR=E:\LiveTranslate_models`: **2431 passed, 3 skipped** ở cả ba lần (33:03, 32:11, 31:31). (+7 so với 2424: 6 test VAD giả + 1 quét thật; 3 skip như E-015.)

## Phép cắn
Bỏ dòng kẹp (`end = max(min(end, self._real_end), ...)`): `test_gate_close_end.py` đỏ 6/6 (end = cuối tiếng + im lặng, vượt âm thanh thật); quét thật đỏ (END PAST REAL AUDIO: en 2 và en 4 vượt 708-714 ms ở d 0-100, 54 ms ở d 300; vi 2 vượt 46-50 ms ở d 0-50). Tổng 7 failed. Đã trả bản sửa; grep xác nhận dòng kẹp có mặt.

## Khác
Harness `engine/tests/g1/g1_lanes_http.py`: thêm `--out` (không ghi đè `g1.jsonl`) và `diag_bad_turns` (chỉ số/mốc, không chữ). Khối checkpoint của `services.py` có EXP-E016. `check_scope check`: ok = true, 7 tệp trong `allow`, 0 ngoài làn. Đã xóa thư mục tạm `engine/tests/g1/_g1_work` (gồm bản chép gói).

## Chưa kiểm
Micro thật; người thật; máy yếu thật (sim4 chỉ giả lập); chỉ một giọng, tám tệp thật; mẫu đổi làn đang giữa lúc nói (lệnh trước cuối câu); `end_stream_ms` của câu chốt khi tắt phiên (`end`) hay xả (không đổi); ngưỡng Bảng 7.2 trên máy tối thiểu; câu "giảm" ở im 1500 ms (không xuất hiện: 0 giảm). Lần chẩn đoán `e016_diag.jsonl` chỉ chạy `main`, không có refs mới ngoài phiên đó.
