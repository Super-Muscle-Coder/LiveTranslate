# B-011 — độ trễ chốt câu và WER tiếng Anh qua engine thật theo `vad_min_silence_ms` (dữ liệu phát triển)

Soạn: coding agent bench, 15/11/2026 · hợp đồng 2.2.0 · **Chỉ là số đo, không xếp hạng, không kết luận ngưỡng.** Một giọng người Việt nói tiếng Anh, một micro, bộ phát triển.

**Kết luận một dòng:** qua engine thật, ngưỡng im lặng 350 → 450 → 600 ms làm số câu chốt giảm (72,6 → 56,4 → 44,4 mỗi lượt chạy), WER gộp giảm (≈23,3 → 20,9 → 19,0 %) và chốt câu trung vị tăng (782 → 1078 → 1515 ms), cùng chiều với S-017; CPU p95 và RAM đỉnh gần như không đổi.

## Cấu hình đo
- Cây chính và cây tạm cùng HEAD `02e046d6260bc0fdf914536fed6da0a70f1b0f64`; `git diff --stat` cây tạm trống ở đầu. Chạy `bench` từ cây tạm `E:\LiveTranslate_work\wt_b011`; ra `E:\LiveTranslate_work\out_b011\`, `engine_data_b011_sil<ms>`.
- Máy: i5-12450HX (8 nhân / 12 luồng), RAM 31,7 GB, điện lưới, gói nguồn Balanced, Windows 11. Python 3.11.9; engine venv: sherpa-onnx 1.13.8, ctranslate2 4.8.3, soxr 1.1.0; jiwer 4.0.0 (bench). Chỉ CPU, không giả lập nhân (`cpu_core_limit` null).
- Dữ liệu: clip tiếng Anh `split == selection` của `v3dev-t1..t4` (10/10/10/12) và `ds-clean` (60) = 102 clip; hướng en→vi; `asr_threads 1`, `mt_threads 2`, partial bật 500-1500 ms; `repeat_count` 2; gói `vad-silero 1.0.0`, `asr-en-parakeet 1.0.0`, `mt-envit5 1.1.0` (`packs_v3`); kho thuật ngữ người dùng trống. Không nạp `v3test-*`, không `split = test`.
- **Hạt thứ tự:** 11011 → thứ tự chạy 600, 450, 350. `pause_settle_silence_ms` giữ 700.
- Mốc độ trễ là mốc **engine** (không phải tới màn hình).

## CPU nền 60 s trước mỗi cấu hình (psutil, toàn máy)
Ngưỡng plan ≤ 15 % (so với trung bình). Máy khó yên (MRT.exe, svchost, WmiPrvSE); phải đo lại nhiều lần, các lần trượt đều **không** chạy (`b011_cpu_baseline.jsonl`).

| Cấu hình | Lần được dùng | Trung bình | p95 | Số lần đo trượt trước đó |
|---|---|---|---|---|
| 600 | try5 | 12,9 % | 25,3 % | 4 (23,7; 17,3; 22,3; 30,8) |
| 450 | `pre-sil450` | 12,4 % | 22,6 % | 0 |
| 350 | try6 | 11,3 % | 20,2 % | 5 (24,8; 19,4; 23,8; 15,4; 21,4) |

Lưu ý: bốn lần đo đầu của 600 và năm lần đo của 350 vượt ngưỡng; lần dùng đều đạt trung bình ≤ 15 % nhưng p95 nền 20-25 % cho thấy máy còn nhiễu thoáng qua. Lần đo 3 và 4 của 600 đã vượt "3 lần đợi" của plan; việc chạy tiếp theo lời chủ dự án ("tắt nền, đo lại").

## `git diff` cây tạm từng cấu hình
- 600: `-vad_min_silence_ms = 450` / `+vad_min_silence_ms = 600` (một dòng; `b011_gitdiff_sil600.txt`).
- 450: trống (giá trị đang giao).
- 350: `-450` / `+350` (một dòng). Sau cùng đã trả về 450, `git diff` cây tạm trống.

## Bảng ba cấu hình (gộp 5 bộ, 102 clip, 2 lần lặp = 10 lần chạy/cấu hình)
Độ trễ, giải mã, CPU, RAM, `final_emitted`: gộp mẫu thô từ nhật ký (`b011_aggregate.py` → `b011_aggregate.json`). WER/CER: trung bình các bộ theo trọng số số từ đáp án (466/373/294/732/734; CER cũng trọng số theo từ, **xấp xỉ**) từ 5 báo cáo `summarize`; bảng từng bộ ở dưới.

| `vad_min_silence_ms` | WER | CER | `finalize_ms` trung vị / p95 / p99 (ms) | giải mã chốt trung vị / p95 (ms) | CPU p95 (%) | RAM đỉnh (MB) | `final_emitted` (tổng / mỗi lần chạy) |
|---|---|---|---|---|---|---|---|
| 350 | ≈23,3 % | ≈14,4 % | 782 / 1469 / 2000 | 344 / 859 | 8,5 | 1680,7 | 726 / 72,6 |
| 450 (nền) | ≈20,9 % | ≈13,1 % | 1078 / 2141 / 3078 | 500 / 1078 | 9,0 | 1674,9 | 564 / 56,4 |
| 600 | ≈19,0 % | ≈12,4 % | 1515 / 2953 / 3375 | 656 / 1250 | 9,5 | 1674,2 | 444 / 44,4 |

WER / CER từng bộ (%; trung vị 2 lần lặp; từ `b011_summary/<bộ>/findings_*.md`):

| Bộ | 350 WER/CER | 450 WER/CER | 600 WER/CER |
|---|---|---|---|
| v3dev-t1 | 28,2 / 17,3 | 26,1 / 16,1 | 23,5 / 14,3 |
| v3dev-t2 | 25,3 / 18,3 | 24,3 / 16,6 | 18,2 / 12,9 |
| v3dev-t3 | 32,0 / 19,4 | 27,6 / 17,2 | 24,1 / 15,4 |
| v3dev-t4 | 21,5 / 11,9 | 17,9 / 10,4 | 17,7 / 10,8 |
| ds-clean | 17,4 / 11,2 | 16,2 / 10,6 | 15,9 / 11,2 |

## Kiểm có hiệu lực
`final_emitted`: 726 (350) > 564 (450) > 444 (600), cùng chiều S-017 (2,90 / 2,28 / 1,61 đoạn VAD mỗi lượt; chỉ so chiều). Đạt; engine ở cây tạm có đọc ngưỡng.

## Đối chiếu S-017 (chỉ ghi)
S-017 E0 (không hotwords) lấy từ `s017_summary.csv` (WER trên 189 lượt, 9 bộ gồm cả ds-terms/quiet/loud/fast/slow/disfluent/mispron; "chốt ước" = ngưỡng + giải mã, 1 luồng).

| Ngưỡng | WER S-017 | WER B-011 | chốt trung vị S-017 ước / B-011 (ms) | chốt p95 S-017 ước / B-011 | giải mã trung vị S-017 / B-011 | giải mã p95 S-017 / B-011 | chờ VAD ≈ B-011 (ms) | RAM đỉnh S-017 / B-011 (MB) |
|---|---|---|---|---|---|---|---|---|
| 350 | 27,3 % | ≈23,3 % | 677 / 782 | 1082 / 1469 | 327 / 344 | 732 / 859 | 438 | 1064 / 1681 |
| 450 | 23,7 % | ≈20,9 % | 885 / 1078 | 1321 / 2141 | 435 / 500 | 871 / 1078 | 578 | 1171 / 1675 |
| 600 | 20,4 % | ≈19,0 % | 1279 / 1515 | 2273 / 2953 | 679 / 656 | 1673 / 1250 | 859 | 1365 / 1674 |

(S-017 CPU p95 không so: S-017 đo từng đoạn rời, 1 luồng; CPU nền của nó 10-12 %.)

**Khác biệt phương pháp:** B-011 chạy qua engine thật (có cắt cưỡng bức 9 s, bộ ghép tín hiệu, partial bật tức có thêm giải mã partial dùng chung CPU, `value_ms` đo theo mốc engine), hai lần lặp, các lượt ghép cách nhau 2000 ms im lặng, 102 clip trong 5 bộ (S-017: 189 lượt 9 bộ nên WER không cùng mẫu; 6 bộ `ds-*` khó của S-017 lặp lại 24 câu `ds-clean`). RAM B-011 gồm cả mô hình dịch envit5 và VAD nên cao hơn S-017 (chỉ nhận dạng).

## Chưa kiểm
- CPU nền không thật sự ≤ 15 % ổn định (p95 20-25 %); độ trễ và CPU p95 có thể bị ảnh hưởng.
- WER gộp là trung bình có trọng số từ của các báo cáo từng bộ (trung vị 2 lần lặp), không phải tổng lỗi/tổng từ toàn bộ; CER trọng số theo từ, không theo ký tự.
- Không chấm COMET/dịch trong báo cáo này (có trong `b011_summary`, không phân tích).
- Chỉ một giọng, bộ phát triển, mốc engine; `unassigned_segments` không đọc riêng (báo cáo `summarize` không có cảnh báo riêng).
- Test chạy trong `bench\.venv` (không có test engine); không chạy lại toàn bộ test repo.

## Test `b011_make_orders.py`
`bench\.venv\Scripts\python -m pytest results\bench\b011_test_make_orders.py -q`: 5 passed, 3 lần liên tiếp. Phép cắn: bỏ chặn `split == test` → `test_refuses_test_split` đỏ; bỏ chặn `v3test-*` → `test_refuses_v3test_dataset` đỏ (mỗi phép 1 failed, 4 passed).

## Tệp
`results/bench/b011_*`: `make_orders.py`, `test_make_orders.py`, `orders/`, `orders_log.txt`, `run_config.sh`, `log_sil*.txt`, `runs_sil*_<bộ>.json` (đường dẫn thư mục ra), `stderr_sil*`, `gitdiff_sil*`, `cpu_baseline.py/.jsonl`, `aggregate.py/.json`, `summary/` (5 `order_*.json` + báo cáo `findings_*.md`).

## Checkpoint (giao thức 07)
B-011 | bench | trạng thái: đo xong 3 cấu hình × 5 bộ × 2 lần; không sửa mã/hợp đồng/cây chính; không commit | còn: Orchestrator audit, chủ dự án gỡ cây tạm `wt_b011`.
