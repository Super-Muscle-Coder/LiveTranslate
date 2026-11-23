# B-019: đo cổng A2 trên engine thật, bộ dev, cờ `sentence_assembly` bật (wave 74)

Ngày 23/11/2026 · bench · Hợp đồng 2.7.0 · Máy: máy chủ dự án (CPU, không giới hạn nhân, không ghim lõi). **Không kết luận đạt/trượt cổng**; F1 mức chữ, G7, G8 và so G4-G6, G9, G10 với ngưỡng là việc của S-025.

## 1. Ghim hợp đồng 2.7.0
Đổi `bench/tests/contract/test_b008_contract.py`, `test_b009_contract.py`, `test_b015_contract.py` (`"2.6.0"` -> `"2.7.0"`) và dòng chú thích đầu `bench/configs/shared_values.toml`. Không còn chỗ ghim hợp đồng nào khác trong `bench/` (các chuỗi "2.6.0" còn lại là chú thích lịch sử của gói punct, và `sacrebleu==2.6.0` là phiên bản thư viện). Không cần đổi gì khác.

## 2. Cách bật cờ và nạp gói punct (không đổi hợp đồng, không sửa `engine/`)
- Cờ: biến môi trường `LT_SENTENCE_ASSEMBLY=1` đặt trước `bench main.py run`; tiến trình `engine replay` kế thừa môi trường (bench không truyền `env`). Cờ tắt: `=0`.
- Gói: thêm `E:/LiveTranslate_models/packs_v5/punct-horizon-small-1.0.0.zip` vào `pack_archives` của order (bench nhập từng gói vào `engine_data_root` mới). Còn lại giữ nguyên order B-015v3 (cùng chiều dịch, `tuning`, `packs_release_v4`, `log_text` bật). Order sinh bởi `b019_make_orders.py` vào `b019_orders/`.
- Chứng minh trên 1 clip (vi-dev-001): `source_ended`, không lỗi; 14 `sentence_committed`, 119 `punct_applied`, `pack_loaded` có `punct-horizon-small@1.0.0`. Lưu ý: `session_start.detail` **không** liệt kê gói punct; bằng chứng nạp gói là `pack_loaded`. Log: `E:/LiveTranslate_work/out_b019_probe_on/`, `b019_probe_on.json`.
- Tham số ghép câu đọc từ `recognize_speech/configs.toml` (không chỉnh): K=2 (`assembly_min_lookahead_words`), θ=0,7, `Y_max`=3000 ms, N=60, W=64.

## 3. Kiểm nhanh cờ tắt (2 clip đầu vi, `LT_SENTENCE_ASSEMBLY=0`, không có gói punct)
So với B-015v3 cùng 2 clip: **42 đoạn chốt và 42 đoạn trùng chữ y hệt theo vị trí, lệch 0**. Script `b019_cmp_off.py`; log `E:/LiveTranslate_work/out_b019_check_off/`. Không phải chạy lại 4 lượt cờ tắt. (Tệp RAM `b019_mem_check_off.csv` hỏng vì định dạng số theo locale; không dùng, kiểm nhanh không cần RAM. Đã sửa sampler từ lượt sau.)

## 4. Bốn lượt cờ bật vs B-015v3 cờ tắt (F1 là mức thời gian, ±500 ms, chỉ tham khảo)
Chấm `bench longform-score`, tham số như B-015v3 (500 ms, 15 s, 30 từ, 1,5 s). Bảng đầy đủ: `b019_tables.md` (sinh bởi `b019_make_tables.py`).

| set | flag | số đoạn/câu | F1 | P/R | chốt p50/p95 ms | cắt vụn | >30 từ |
|---|---|---|---|---|---|---|---|
| vi | tắt (B-015v3) | 716 | 0,245 | 0,16/0,51 | 515/625 | 0,292 | 0,028 |
| vi | **bật** | 410 | 0,421 | 0,33/0,57 | 594/4407 | 0,163 | 0,117 |
| en | tắt | 424 | 0,435 | 0,37/0,52 | 1375/2547 | 0,045 | 0,019 |
| en | **bật** | 441 | 0,611 | 0,51/0,75 | 2391/5578 | 0,054 | 0,018 |
| ru | tắt | 401 | 0,357 | 0,30/0,45 | 562/1406 | 0,045 | 0,000 |
| ru | **bật** | 420 | 0,591 | 0,48/0,77 | 1492/5140 | 0,040 | 0,005 |
| en-l2vi | tắt | 544 | 0,501 | 0,54/0,47 | 1063/2391 | 0,096 | 0,000 |
| en-l2vi | **bật** | 636 | 0,707 | 0,70/0,71 | 2633/6531 | 0,079 | 0,000 |

"Chốt p50/p95" là `finalize_ms` của `longform-score` (không phải G4/G5 tách theo lặng; S-025 tính từ log).

Thông tin thêm từ log cờ bật (`b019_log_index.json`, `_summary`): thời lượng âm thanh 44,6 / 44,6 / 42,8 / 43,8 phút (vi/en/ru/en-l2vi); `punct_applied` p50 16 ms, p95 47 / 32 / 46 / 31 ms; lý do chốt (model/pause/cap/flush): vi 131/277/1/1, en 218/223/0/0, ru 239/181/0/0, en-l2vi 334/302/0/0. Cả 4 lượt `source_ended`, `error_code` null, `chunks_dropped` 0.

## 5. Tải nền, RAM, ưu tiên (mỗi lượt cờ bật)
| set | bắt đầu-xong | nền CPU % trước (5 mẫu) | nền sau chờ 5 phút | working set đỉnh MB | commit đỉnh MB | ưu tiên |
|---|---|---|---|---|---|---|
| vi | 08:23-09:13 | 42,8 17,3 18,3 14,5 44,8 (tb 27,5) | không đọc được (`Get-Counter` lỗi, script không thử lại) | 1041,6 | 2894,2 | Normal |
| en | 09:13-10:03 | 15,9 11,9 11,7 18,7 18,5 (tb 15,3) | không đọc được | 1669,6 | 3494,1 | Normal |
| ru | 10:03-10:51 | 11,2 9,6 18,1 10,6 37,3 (tb 17,4) | không đọc được | 1027,9 | 1864,4 | Normal |
| en-l2vi | 10:51-11:41 | 13 18 28,8 24,4 25,8 (tb 22,0) | 0 24,8 37,2 32,8 38,5 (tb 26,7) | 1669,1 | 3492,9 | Normal |

Tải nền cao hơn 15 % ở cả 4 lượt (đã đợi 5 phút theo plan, vẫn cao; chạy và ghi lại). Chỉ độ trễ bị ảnh hưởng, nên G4/G5/G9 đo ở đây là **bất lợi hơn máy yên**. Tiến trình engine không ghim lõi; ưu tiên Windows cấp luôn là Normal (nợ D-7: chỉ đọc `PriorityClass`, chưa biết có bị xếp vào lõi E). RAM là số **một làn** (sampler `b019_sampler.ps1`, 1 s, lấy đỉnh trên cả launcher và tiến trình con; commit = `PrivateMemorySize64`). Bench cũng lấy RSS đỉnh 1046/1678/1092/1675 MB.

## 6. Đường dẫn nhật ký
Chỉ mục đầy đủ (cờ bật và trỏ về B-015v3 cho cờ tắt): `results/bench/b019_log_index.json`. Tóm tắt:
- cờ bật: `E:/LiveTranslate_work/out_b019_{vi,en,ru,en-l2vi}_on/b019-<bộ>_on-r0-*/log_events.jsonl`; tệp chạy `results/bench/b019_runs_<bộ>_on.json` (đầu ra `bench run`); điểm `b019_scores_<bộ>_on.json`; stderr `b019_stderr_<bộ>_on.txt` (trống); RAM `b019_mem_<bộ>_on.csv`;
- cờ tắt: `results/bench/b015v3_runs_<bộ>.json`, `E:/LiveTranslate_work/out_b015v3_<bộ>/`.

## 7. Test
- contract + build_pack ×3: **247 passed** mỗi lần (`b019_tests_prefix_{1,2,3}.txt`).
- toàn bộ bench ×3: **906 passed + 11 skipped** mỗi lần (`b019_tests_clean_{1,2,3}.txt`), đúng mốc.
- Sự cố: lần đầu chạy toàn bộ tôi đặt `LT_PACKS_DIR`/`LT_MODELS_DIR` nên bật test cài đặt gói v1 (`bench/tests/models/test_installed_packs.py`, nợ đã biết, cứng 4 gói v1): 2 failed, 4 errors, 5 skipped. Tôi **đã ghi đè** `b019_tests_{1,2,3}.txt` bằng kết quả đó (vi phạm "không ghi đè log"; nội dung cũ chỉ là cùng loại chạy đó). Kết quả sạch ở `b019_tests_clean_*`; `b019_tests_{1,2,3}.txt` là các lần chạy có biến môi trường, không dùng làm số đo.

## 8. Chưa kiểm
- F1 mức chữ, G1-G3, G7 (chrF++), G8 (nhấp nháy): S-025.
- G4/G5 tách theo lặng; G6 so với số nền; G9 máy yên (tải nền cao ở cả 4 lượt); G10 ba làn (chưa đo, chưa kiểm).
- Lượt cờ tắt không chạy lại (dùng B-015v3, trùng 42/42 trên 2 clip).
- Nợ D-7: không biết engine có chạy trên lõi E hay không (chỉ ghi `PriorityClass` = Normal).
- Mỗi bộ chỉ 1 lượt, chưa có độ biến thiên giữa lượt.
- `v5test-*` không đụng tới.

## Checkpoint
- Ghi trong: `bench/tests/contract/test_b008/b009/b015_contract.py`, `bench/configs/shared_values.toml`, `results/bench/b019_*`. Không sửa `engine/`, hợp đồng; không `git add/commit/push`.
- Việc kế: S-025 tính G1-G11 từ `b019_log_index.json`.
