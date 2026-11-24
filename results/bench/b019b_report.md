# B-019b: đo lại cổng A2 sau E-029, bộ dev, cờ `sentence_assembly` bật (wave 78)

Ngày 23/11/2026 · bench · Hợp đồng 2.7.0 · máy chủ dự án (CPU, không giới hạn nhân, không ghim lõi). **Không kết luận đạt/trượt cổng.** Chạy y hệt B-019 (order B-019 đổi tiền tố `b019` -> `b019b` trong `results/bench/b019b_orders/`, `LT_SENTENCE_ASSEMBLY=1`, gói `punct-horizon-small-1.0.0` trong `pack_archives`, 1 lượt mỗi bộ). Không chạy `v5test-*`, không chạy lại cờ tắt.

## 1. Bảng ba cột (F1 là mức thời gian ±500 ms, chỉ tham khảo; chấm `bench longform-score`, tham số như B-019)
| set | cột | số đoạn | F1 | P/R | chốt p50/p95 ms | cắt vụn | >30 từ |
|---|---|---|---|---|---|---|---|
| vi | tắt B-015v3 | 716 | 0,245 | 0,16/0,51 | 515/625 | 0,292 | 0,028 |
| vi | bật B-019 | 410 | 0,421 | 0,33/0,57 | 594/4407 | 0,163 | 0,117 |
| vi | **bật B-019b** | 405 | 0,424 | 0,34/0,57 | 594/3969 | 0,156 | 0,119 |
| en | tắt B-015v3 | 424 | 0,435 | 0,37/0,52 | 1375/2547 | 0,045 | 0,019 |
| en | bật B-019 | 441 | 0,611 | 0,51/0,75 | 2391/5578 | 0,054 | 0,018 |
| en | **bật B-019b** | 443 | 0,609 | 0,51/0,75 | 2125/5375 | 0,036 | 0,016 |
| ru | tắt B-015v3 | 401 | 0,357 | 0,30/0,45 | 562/1406 | 0,045 | 0,000 |
| ru | bật B-019 | 420 | 0,591 | 0,48/0,77 | 1492/5140 | 0,040 | 0,005 |
| ru | **bật B-019b** | 434 | 0,562 | 0,45/0,74 | 1102/4703 | 0,021 | 0,000 |
| en-l2vi | tắt B-015v3 | 544 | 0,501 | 0,54/0,47 | 1063/2391 | 0,096 | 0,000 |
| en-l2vi | bật B-019 | 636 | 0,707 | 0,70/0,71 | 2633/6531 | 0,079 | 0,000 |
| en-l2vi | **bật B-019b** | 613 | 0,689 | 0,70/0,68 | 2422/6266 | 0,067 | 0,000 |

"Chốt p50/p95" là `finalize_ms` của `longform-score`. Bảng gốc: `b019b_tables.md` (sinh bởi `b019b_make_tables.py`).

## 2. Kiểm V2 (chốt `reason=pause` sau `forced_cut`, không có `speech_end` xen giữa, <=200 ms)
Plan không nói loại đồng hồ; hỏi chủ dự án, chốt dùng **`stream_ms`** (thời gian dòng âm thanh). Đồng hồ tường (`mono_ms`) cho en = 0 vì engine xử lý chậm hơn thời gian thực: lần chốt có cùng `stream_ms` với `forced_cut` nhưng cách khoảng 1 s theo đồng hồ tường. Cả hai cách đo ở bảng:

| bộ | `stream_ms` <=200 (b019b_tables_stream.md) | đồng hồ tường <=200 (b019b_tables.md) | B-019 (cả hai) |
|---|---|---|---|
| vi | 5 | 0 | 0 |
| en | **55** | 0 | 0 |
| ru | 70 | 27 | 0 |
| en-l2vi | 33 | 0 | 0 |

Số `forced_cut`: vi 23, en 137, ru 164, en-l2vi 79. Lượt en có lần chốt theo V2 (>0) theo `stream_ms`.

## 3. Lý do chốt, `punct_applied`, RAM, ưu tiên, kết thúc
| set | thời lượng phút | lý do chốt (model/pause/flush) | `punct_applied` n, p50/p95 ms | working set đỉnh MB | commit đỉnh MB | ưu tiên | kết thúc |
|---|---|---|---|---|---|---|---|
| vi | 44,6 | 124/280/1 | 3364, 16/46 | 1044,7 | 2897,4 | Normal | source_ended, không lỗi, `chunks_dropped` 0 |
| en | 44,6 | 173/270/0 | 2012, 16/32 | 1669,7 | 3493,7 | Normal | như trên |
| ru | 42,8 | 192/242/0 | 3157, 16/32 | 1029,7 | 1865,8 | Normal | như trên |
| en-l2vi | 43,8 | 280/333/0 | 1902, 16/31 | 1674,1 | 3498,2 | Normal | như trên |

RAM là số một làn (sampler `b019b_sampler.ps1`, 1 s). Nợ D-7: chỉ đọc `PriorityClass`, không biết có chạy lõi E.

## 4. Tải nền CPU (5 mẫu x 1 s; `Get-Counter` không lỗi ở lần nào, nên không phải thử lại)
| set | bắt đầu-xong | trước | sau chờ 5 phút |
|---|---|---|---|
| vi | 18:51-19:41 | 41,6 37 28,2 14,2 28 (tb 29,8) | 10,8 9,7 35,2 9,6 35,8 (tb 20,2) |
| en | 19:41-20:31 | 17,9 12,5 19,4 34,7 46,9 (tb 26,3) | 36 34,9 23,8 30,7 13,8 (tb 27,8) |
| ru | 20:31-21:19 | 37,7 36,9 54,4 38,9 27,4 (tb 39,1) | 17,5 15,9 32,1 18,6 32,5 (tb 23,3) |
| en-l2vi | 21:19-22:03 | 7,4 10,4 16,9 19,7 19,9 (tb 14,9) | không cần |

Ba lượt đầu vẫn trên 15 % sau khi chờ, chạy và ghi lại: máy **chưa yên**. Độ trễ ở đây bất lợi hơn máy yên, nhất là vi/en/ru. Chủ dự án báo có thể dùng máy từ 21:30; lượt en-l2vi chạy 21:19-22:03 nên có thể bị ảnh hưởng, và không có số đo tải trong lúc chạy.

## 5. Đường dẫn nhật ký
Chỉ mục: `results/bench/b019b_log_index.json` (đồng hồ tường) và `b019b_log_index_stream.json` (V2 theo `stream_ms`; dùng bản này). Nhật ký cờ bật: `E:/LiveTranslate_work/out_b019b_{vi,en,ru,en-l2vi}_on/b019b-<bộ>_on-r0-*/log_events.jsonl`; đầu ra `bench run`: `b019b_runs_<bộ>_on.json`; điểm: `b019b_scores_<bộ>_on.json`; stderr: `b019b_stderr_<bộ>_on.txt`; RAM: `b019b_mem_<bộ>_on.csv`; log chạy: `b019b_run_all.log`. Cờ tắt trỏ về B-015v3; B-019 trỏ về `b019_log_index.json`.

## 6. Test (không đặt `LT_PACKS_DIR`/`LT_MODELS_DIR`)
- contract + build_pack x3: **247 passed** mỗi lần (`b019b_tests_prefix_{1,2,3}.txt`).
- toàn bộ x3: **906 passed + 11 skipped** mỗi lần (`b019b_tests_clean_{1,2,3}.txt`), đúng mốc.

## 7. Ghi chú trung thực
- Lần chạy thử đầu của script V2 dùng `mono_ms`, cho en = 0; đó là lý do có hai tệp bảng (`b019b_tables.md` và `b019b_tables_stream.md`). Tôi không ghi đè tệp nào, kể cả của chính phiên này.
- Tệp `b019b_log_index.json` chỉ có V2 theo đồng hồ tường; tệp `_stream` là bản chuẩn cho V2.
- Lần đếm V2 ở mục 2 (55/70/33) đếm mọi `pause` sau `forced_cut` trong khoảng; ở dòng thảo luận tạm thời tôi từng thấy 50/67/20 (chỉ lần chốt đầu sau `forced_cut`). Dùng số trong bảng.

## 8. Chưa kiểm
F1 mức chữ, G1-G3, G7, G8, G4/G5 tách theo lặng, G6, G9 máy yên, G10 ba làn; mỗi bộ 1 lượt nên chưa có độ biến thiên; ngưỡng cổng không đánh giá ở phiên này.

## Checkpoint
- Ghi trong: `results/bench/b019b_*` và `E:/LiveTranslate_work/*b019b*`. Không sửa `bench/`, `engine/`, hợp đồng; không `git add/commit/push`; không `git worktree`.
- Việc kế: S-025b tính G1-G11 từ `b019b_log_index_stream.json`.
