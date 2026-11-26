# S-029: chấm khóa tiếng Đức (D1-D5) từ nhật ký B-022 và B-022b

26/11/2026 · scripts · hợp đồng 2.8.0 · bộ `v5chk-de-longform-v3` (40 clip, chỉ giọng nam) · mỗi bên 1 lượt, **chấm một lần**. Ngưỡng nguyên văn từ `.plans/v5/lock_de_v5.md` (kèm phần bổ sung 26/11), không đổi, không làm tròn có lợi. Mã chấm là mã S-025/S-025b (`s025_data.py`, `s024_metrics.py`, `s025b_extra.py`) không sửa; mã mới: tiền tố `v5chk-` trong `data_prep.py`, `s029_run.py`, `s029_tables.py`, `tests/test_s029.py`. Số thô: `s029_raw_20261126T044302Z.json`. Không đề xuất chỉnh tham số.

## 1. Bảng cổng

| # | Ngưỡng (khóa) | Số đo | Kết luận |
|---|---|---|---|
| D1 | F1 ranh giới mức chữ: bật ≥ tắt + 0,10 (de→vi, B-022) | bật 0.6843 (P 0.53 / R 0.96); tắt 0.4525 (P 0.35 / R 0.64); chênh +0.2318 | **đạt** |
| D2 | cắt vụn (định nghĩa B-015, `fragmented_ratio` của bench): bật ≤ tắt (B-022) | bật 0.0350; tắt 0.0484 | **đạt** |
| D3 | chrF++ mức clip so FLORES: bật ≥ tắt − 1,0, mỗi chiều | de→vi (B-022): bật 49.90, tắt 47.92 (+1.98); de→en (B-022b): bật 60.01, tắt 58.73 (+1.27) | **đạt** (vi đạt, en đạt) |
| D4a | nói liền (lặng < 450 ms), bật: p50 ≤ 2,6 s, p95 ≤ 6,5 s (B-022) | 2.120 / 5.012 s (n=123) | **đạt** |
| D4b | có lặng (≥ 450 ms), bật: p50 ≤ 1,2 s, p95 ≤ 4,5 s (B-022) | 0.714 / 3.393 s (n=84) | **đạt** |
| D5 | kỹ thuật, cả 4 lượt: không crash, `source_ended`, `chunks_dropped` 0; lượt bật có `pack_loaded` gói `punct` và `punct_applied` | de_vi|off: đạt; de_vi|on: đạt; de_en|off: đạt; de_en|on: đạt | **đạt** |

Cổng: **5/5 đạt** (D1 đạt, D2 đạt, D3 đạt, D4 đạt, D5 đạt); D4 đạt khi cả D4a và D4b đạt. Theo khóa: đạt cả 5, giữ `de` trong gói `punct`.

Chi tiết D5:

| lượt | ended_reason | error_code | chunks_dropped | source_ended | pack punct | punct_applied |
|---|---|---|---|---|---|---|
| de_vi|off | source_ended | None | 0 | True | - | 0 |
| de_vi|on | source_ended | None | 0 | True | punct-horizon-small@1.0.0 | 2585 |
| de_en|off | source_ended | None | 0 | True | - | 0 |
| de_en|on | source_ended | None | 0 | True | punct-horizon-small@1.0.0 | 2607 |

Cách đọc D5 cho lượt tắt: lượt tắt không nạp gói `punct` theo thiết kế, nên điều kiện gói và `punct_applied` chỉ áp cho hai lượt bật; các điều kiện còn lại áp cho cả bốn lượt.

## 2. Số tham khảo (không dùng để kết luận)

De (B-022 de→vi; B-022b de→en, chỉ tham khảo) cạnh số dev cờ bật của vi, en, ru (S-025b). F1 là mức chữ ±1 từ.

| lượt | F1 (P/R) | câu chốt | câu > 30 từ | nhấp nháy (chữ bỏ/chữ cuối) | cắt vụn bench | V2 / forced_cut | lặng<450 p50/p95 s | lặng≥450 p50/p95 s |
|---|---|---|---|---|---|---|---|---|
| de_vi|off | 0.4525 (0.35/0.64) | 437 | 1 | 2.045 (11157/5457) | 0.0484 | 0 / 139 | 0.63/1.81 (n=51) | 0.65/0.84 (n=87) |
| de_vi|on | 0.6843 (0.53/0.96) | 429 | 6 | 1.510 (8238/5457) | 0.0350 | 62 / 139 | 2.12/5.01 (n=123) | 0.71/3.39 (n=84) |
| de_en|off | 0.4525 (0.35/0.64) | 437 | 1 | 2.065 (11269/5457) | không có | 0 / 139 | 0.62/1.84 (n=51) | 0.62/0.84 (n=87) |
| de_en|on | 0.6843 (0.53/0.96) | 429 | 6 | 1.510 (8240/5457) | không có | 62 / 139 | 2.05/4.74 (n=123) | 0.70/3.40 (n=84) |
| dev vi bật (S-025b) | 0.5828 (0.46/0.79) | 405 | không có | 0.809 (5794/7161) | 0.1556 | 5 / 23 | 1.19/3.96 (n=94) | 0.59/4.80 (n=75) |
| dev en bật (S-025b) | 0.7170 (0.60/0.89) | 443 | không có | 1.136 (7227/6364) | 0.0361 | 55 / 137 | 3.44/6.33 (n=145) | 1.33/2.77 (n=97) |
| dev ru bật (S-025b) | 0.6509 (0.52/0.86) | 434 | không có | 1.285 (6532/5085) | 0.0207 | 70 / 164 | 1.87/4.60 (n=122) | 0.68/3.05 (n=84) |

Dev cờ tắt (F1): vi 0.3389, en 0.5327, ru 0.3933. Số câu > 30 từ của dev không có trong số thô S-025b. Cắt vụn bench của de→en không có vì B-022b không chạy `bench longform-score`.

Số câu gốc bị cắt vụn mức chữ (S-024): de_vi|off 168; de_vi|on 137; de_en|off 168; de_en|on 137. chrF++ là trung bình theo clip (40 clip mỗi lượt); khớp FLORES 256/256 câu.

## 3. Chưa kiểm

- **Chỉ giọng nam, 1 lượt mỗi bên**: không có độ biến thiên giữa lượt, không có giọng nữ hay giọng thứ hai; bộ là 40 clip dựng từ FLEURS-de.
- Tải nền lượt bật B-022 là 20-28 % (B-022 §2), nên độ trễ chốt (D4) có thể bị phóng đại; chưa kiểm lại trên máy yên.
- D2 lấy từ `fragmented_ratio` của bench cho de→vi; de→en không có số vì không chấm bằng bench.
- D3 de→vi đo bản dịch vi qua en (đường bản phát hành); de→en đo ở lượt riêng của B-022b. Hai chiều không đo trong cùng một lượt.
- Không kiểm `PriorityClass` có chạy lõi E hay không (nợ D-7).
- Không mở bộ test A2.

## Mtime

- `s029_pytest_1.log`: 2026-11-26 11:36:46
- `s029_pytest_2.log`: 2026-11-26 11:37:02
- `s029_pytest_final_1.log`: 2026-11-26 11:41:18
- `s029_pytest_final_2.log`: 2026-11-26 11:42:09
- `s029_pytest_final_3.log`: 2026-11-26 11:42:55
- `s029_raw_20261126T044302Z.json`: 2026-11-26 11:43:03
- `data_prep.py`: 2026-11-26 11:35:23
- `s029_run.py`: 2026-11-26 11:38:04
- `s029_tables.py`: 2026-11-26 11:39:15
- `test_s029.py`: 2026-11-26 11:35:23

## Checkpoint

- Bộ bảo vệ: `data_prep.assert_dev_only` nhận thêm mẫu `v5chk-<tên>-longform-v3` (luôn qua); `v5test-` vẫn bị chặn khi không có `LT_S025_ALLOW_TEST=1`. Test `tests/test_s029.py` dùng id giả.
- Test `scripts/punct_survey/tests` ×3 sau lần sửa mã cuối, **trước** lượt chấm thật: `s029_pytest_final_1.log`: 133 passed, 2 warnings in 117.16s (0:01:57); `s029_pytest_final_2.log`: 133 passed, 2 warnings in 49.49s; `s029_pytest_final_3.log`: 133 passed, 2 warnings in 45.09s. (`s029_pytest_1.log`, `s029_pytest_2.log` là lượt thử trước khi có `s029_run.py`; giữ nguyên, không dùng làm bằng chứng.)
- Lượt chấm thật: một lần, `s029_run.py` → `s029_raw_20261126T044302Z.json`; không chạy lại.
- Ghi trong: `scripts/punct_survey/{data_prep,s029_run,s029_tables}.py`, `scripts/punct_survey/tests/test_s029.py`, `results/survey/s029_*`. Không sửa `engine/`, `bench/`, gói, hợp đồng; không mở bộ test A2; không `git add/commit/push`, không `git worktree`, không ghi đè log.
