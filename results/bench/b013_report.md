# B-013 — đo cuối S5-A trên bộ kiểm tra t7 (L2-ARCTIC), v3 so với v4

Soạn: coding agent bench, 16-17/11/2026 · hợp đồng 2.2.0 · **Chỉ là số đo; không xếp hạng, không kết luận đạt/trượt (Orchestrator tính A1-A6).** Không in/trích chữ tham chiếu, chữ nhận dạng hay bản dịch của T-read, T-suit.

**Kết luận một dòng:** đã đo đủ 6 lần chạy theo plan (T-read, T-suit, D-vi × v3, v4; 16 thư mục lần chạy: 4 T-read, 4 T-suit, 8 D-vi), không chạy lại do sự cố; điểm chưa đạt plan: nền CPU trước T-read v3 trượt 5 lần (`noisy_baseline`).

## Cấu hình
- HEAD `376acb472c3c434c0fdc1abfdf6697a1d85d5288`, cây sạch ở đầu (`git status` trống trước khi chạy). Chạy `bench` từ cây chính, `LT_MODELS_DIR=E:\LiveTranslate_models`, không đặt `LT_PACKS_DIR`.
- Máy: i5-12450HX (8 nhân / 12 luồng), RAM 32 GB, Windows 11, chỉ CPU, `cpu_core_limit` null. Python 3.11.9; engine venv: sherpa-onnx 1.13.8, ctranslate2 4.8.3, soxr 1.1.0; jiwer ở bench (số phiên bản không đọc được qua `__version__`; B-011 ghi 4.0.0). AVGSvc/AVGUI vẫn chạy nền dù chủ dự án báo đã tắt; không can thiệp.
- `tuning`: `asr_threads 1`, `mt_threads 2`, partial bật 500-1500 ms; `vad_min_silence_ms` 450 (không sửa); `engine_data_root` mới mỗi nhãn (kho thuật ngữ trống).
- SHA-256 gói (tự tính 16/11): `asr-en-parakeet-1.0.0` 4EB1210EAFF53F7F649D31C1B45791F9CD500B25D4B30BE42DE0A80FE5C16C8E; `asr-en-parakeet-2.0.0` 3CA83895311D99D71B651DFC52043B480B48EBDE68BC3431EA05FEFF869FFBE3 (khớp `b012_report.md`); `asr-vi-zipformer-1.0.0` 67EC3717E17AE7C44FF50D6E2A765E7D6EC7E0A5686C57AACACD223DD41DD245; `mt-envit5-1.1.0` 12016A8324D5CF992C2C2F8743C40DE5E512CA95A6144B8A38CE2101CCFB7CE2; `vad-silero-1.0.0` 7CE8F6F8314F903D9E72073C405F3DCA9EF76566124F3A4095BC4934D3307E82 (ba gói sau giống nhau ở `packs_v3` và `packs_v4`). Không đối chiếu với biên bản audit B-010 (thư mục audit không được đọc); đối chiếu với `b012_report.md`.
- Đơn: `b013_orders/` (T-read 400 đoạn, T-suit 4 đoạn, en→vi, 2 lần lặp; D-vi 38 đoạn vi→en `selection` của `v3dev-t1..t4`, 1 lần lặp). Thứ tự chạy: T-read v3, T-read v4, T-suit v3, T-suit v4, D-vi v3, D-vi v4.

## CPU nền 60 s trước mỗi lần chạy (`b013_cpu_baseline.jsonl`)
| Lần chạy | Trung bình (%) / p95 | Số lần đo | Ghi chú |
|---|---|---|---|
| T-read v3 | 23,4 / 42,8 (lần 5) | 5 (24,9; 18,1; 34,6; 15,2; 23,4) | **`noisy_baseline`** (hết 5 lần, chạy) |
| T-read v4 | 13,7 / 22,2 | 2 (15,8; 13,7) | đạt |
| T-suit v3 | 10,6 / 20,1 | 2 (23,3; 10,6) | đạt (chạy sau nghỉ qua đêm) |
| T-suit v4 | 11,5 / 20,0 | 1 | đạt |
| D-vi v3 | 14,3 / 30,1 | 1 | đạt |
| D-vi v4 | 10,5 / 20,5 | 1 | đạt |

T-read v3 chạy khi nền ~23 %, v4 khi nền ~14 %: độ trễ và CPU của cặp T-read không cùng điều kiện nền.

## Bảng theo cấu hình × đơn
Nguồn: `b013_aggregate.py` → `b013_aggregate.json`, dùng `ScoreRunService` của bench (cùng định nghĩa WER/CER; WER gộp = tổng lỗi / tổng từ của các lần lặp; độ trễ = trung vị theo lần chạy của trung vị / p95 mỗi lần). Mốc là mốc **engine**, không phải tới màn hình. `finalize_decode` = giải mã chốt câu.

| Đơn | Cấu hình | Số lần chạy | WER (%) | CER (%) | `finalize_ms` trung vị / p95 | tới khi bản dịch hiện trung vị / p95 | giải mã chốt trung vị | CPU p95 (% , lớn nhất) | RAM đỉnh (MB) | `final_emitted` mỗi lần chạy | `unassigned_segments` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T-read | v3 | 2 | 22,53 | 12,74 | 882,5 / 1461,5 | 969,0 / 1570,5 | 351,5 | 7,96 | 1674,9 | 517 | 0 |
| T-read | v4 | 2 | 23,38 | 13,52 | 906,0 / 1452,5 | 984,5 / 1585,5 | 367,0 | 8,08 | 1681,7 | 517 | 0 |
| T-suit | v3 | 2 | 17,91 | 10,98 | 852,0 / 1586,5 | 930,0 / 1711,0 | 352,0 | 8,72 | 1673,2 | 57 | 0 |
| T-suit | v4 | 2 | 19,56 | 12,58 | 859,5 / 1539,5 | 953,0 / 1679,5 | 328,5 | 8,59 | 1684,4 | 57 | 0 |
| D-vi (vi→en) | v3 | 4 bộ × 1 | 4,81 | 3,44 | 539,0 / 804,5 | 663,8 / 1038,5 | 101,2 | 6,77 | 686,1 | 31,5 (mỗi bộ) | 0 |
| D-vi (vi→en) | v4 | 4 bộ × 1 | 4,81 | 3,44 | 539,5 / 812,5 | 667,8 / 1062,0 | 105,2 | 7,83 | 683,5 | 31,5 (mỗi bộ) | 0 |

Tổng từ đáp án: T-read 7322, T-suit 726, D-vi 2183. Hai lần lặp của mỗi cấu hình T cho **cùng một WER** (22,53/22,53; 23,38/23,38; 17,91/17,91; 19,56/19,56): chạy xác định, hai lần lặp không thêm độ biến thiên về WER (độ trễ vẫn đo riêng từng lần).

## WER theo người nói (%, gộp 2 lần lặp)
| Người nói | Số từ đáp án (T-read / T-suit) | T-read v3 | T-read v4 | T-suit v3 | T-suit v4 |
|---|---|---|---|---|---|
| hqtv | 1830 / 100 | 25,90 | 28,96 | 14,00 | 12,00 |
| pnv | 1830 / 236 | 9,95 | 8,85 | 5,93 | 10,17 |
| thv | 1830 / 144 | 21,97 | 23,83 | 23,61 | 29,17 |
| tlv | 1832 / 246 | 32,31 | 31,88 | 27,64 | 26,02 |

(T-suit chỉ 4 đoạn, mỗi người một đoạn; số từ nhỏ.)

## D-vi: số câu chữ chốt trùng v3/v4 (số đếm; so bằng băm, lần lặp 0, 4 bộ)
- Số câu chốt: v3 **126**, v4 **126**.
- Trùng hoàn toàn cùng thứ tự và cùng `stream_ms`: **126/126**; trùng chữ không tính thứ tự: **126/126**.
- Lưu ý: số "câu chốt" là số `final_emitted` (đoạn VAD) của 38 clip, không phải 38. D-vi chạy nhánh nhận dạng tiếng Việt (zipformer), cùng gói ở hai cấu hình.

## Chấm `bench summarize` (v4 = `run_dirs`, v3 = `baseline_run_dirs`, 2000 vòng bootstrap)
`b013_summary/{T-read,T-suit,D-vi-t1..t4}/findings_*.md`; stdout `b013_summary_out_*.json` (D-vi tách 4 đơn vì mỗi đơn một `dataset_dir`). Cả sáu lệnh mã thoát 0, mỗi đơn `comparison_count` 1. Tôi **không mở phần ví dụ câu** của báo cáo; trường `suggestions` do `summarize` tự sinh, không dùng làm kết luận. COMET có trong báo cáo (không phân tích ở đây).

## Sự cố, chạy lại
- Số lần chạy lại do sự cố: **0**. Không có tiến trình chết hay treo.
- Lần khởi chạy đầu T-read v3 (18:20) chết ngay do `ERR_VALIDATION label has wrong format` (nhãn đơn có chữ hoa: lỗi của `b013_make_orders.py`, không phải của máy hay mã). Không có dữ liệu nào được ghi; sửa nhãn thành chữ thường, tạo lại đơn, chạy lại. Nhật ký lỗi: `b013_log_Tread-v3_labelerror.txt`. Không tính vào "chạy lại" của plan.
- Nghỉ giữa chừng theo yêu cầu chủ dự án sau T-read v4 (21:15 16/11), chạy tiếp 08:12 17/11 từ T-suit v3; không có lần lặp dở.
- Dòng stderr của `bench run` luôn trống, nên "dòng nhật ký mới" lấy từ nhật ký phiên của engine (số dòng và tuổi tệp; không đọc nội dung); ngưỡng 30 phút không bị chạm lần nào.

## Trích progress log
`b013_progress.log`: 43 dòng, từ 16/11 18:20 đến 17/11 09:11; khoảng 10 phút một dòng khi chạy T-read; dòng sự cố duy nhất là nhãn đơn sai nêu trên.

## Chưa kiểm
- Nền CPU trước T-read v3 không đạt (≤ 15 %), p95 nền 33-49 %; độ trễ/CPU của cặp T-read v3/v4 có thể bị ảnh hưởng khác nhau.
- A1-A6 và khoảng tin cậy theo hạt khóa do Orchestrator tính; số `summarize` dùng hạt `20261023`.
- Độ trễ là mốc engine; trung vị-của-trung vị theo lần chạy (không phải gộp mẫu thô). CER trong bảng là gộp tổng lỗi ký tự / tổng ký tự.
- `bench\.venv` test của `b013_make_orders.py` chưa viết (plan không yêu cầu); không chạy lại toàn bộ test repo.
- Không đọc biên bản audit B-010/B-012 (cấm đọc); SHA-256 chỉ đối chiếu với `b012_report.md`.
- Ổ E còn ≥ 557 GB suốt phiên.

## Tệp
`results/bench/b013_*`: `make_orders.py`, `orders/`, `orders_log.txt`, `cpu_baseline.py/.jsonl`, `tick.ps1`, `run_dvi.ps1`, `schema_probe.py`, `aggregate.py/.json`, `make_summary_orders.py`, `summary_orders/`, `run_summaries.sh`, `summaries_log.txt`, `summary_out_*.json`, `summary_err_*.txt`, `summary/`, `log_*.txt`, `runs_*.json`, `progress.log`. Ngoài kho: `E:\LiveTranslate_work\out_b013\` (16 thư mục lần chạy), `engine_data_b013_*`.

## Checkpoint (giao thức 07)
B-013 | bench | trạng thái: đo xong 6 lần chạy theo plan, tổng hợp và `summarize` xong; không sửa mã/hợp đồng/gói/dữ liệu; không commit | còn: Orchestrator tự chạy lại, tính A1-A6 và audit; chủ dự án dọn `engine_data_b013_*` nếu muốn.
