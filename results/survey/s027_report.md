# S-027: chấm cổng A2 trên bộ test (một lần), từ sáu lượt B-020

24/11/2026 · scripts · hợp đồng 2.7.0 · bộ test vi, en, ru (longform-v3), mỗi bộ 40 clip, cờ tắt và bật, mỗi lượt một lần. Ngưỡng nguyên văn từ `.plans/v5/lock_a2_v5.md` (mục bộ test), không đổi. Mã chấm là mã S-025/S-025b (`s025_data.py`, `s025_run.py`, `s024_metrics.py`, `punct_core.py`) không sửa; mã mới: cờ mở bộ test trong `data_prep.py` (`LT_S025_ALLOW_TEST=1`), `s027_run.py`, `s027_tables.py`, `tests/test_s027.py`. Số thô: `s027_raw_20261124T085821Z.json`; kiểm sạch: `s027_check_20261124T084745Z.json`. **Chỉ có số tổng hợp; không có chữ nào của bộ test trong báo cáo hay tệp thô.** Chấm **đúng một lần** (không chạy lại).

## 0. Kiểm sạch sáu lượt B-020 (trước khi chấm)

| lượt | ended_reason | error_code | chunks_dropped | clip | source_ended (nhật ký) | forced_cut | V2: `reason=pause` ≤ 200 ms `stream_ms` sau forced_cut |
|---|---|---|---|---|---|---|---|
| vi_off | source_ended | None | 0 | 40 | True | 17 | 0 |
| vi_on | source_ended | None | 0 | 40 | True | 17 | 6 |
| en_off | source_ended | None | 0 | 40 | True | 146 | 0 |
| en_on | source_ended | None | 0 | 40 | True | 146 | 59 |
| ru_off | source_ended | None | 0 | 40 | True | 162 | 0 |
| ru_on | source_ended | None | 0 | 40 | True | 162 | 73 |

Cả sáu lượt sạch: **True**; lượt en cờ bật có ít nhất một lần chốt theo V2: **True** (en bật: 59). Cách đếm V2 là `s025b_extra.v2_count` (như B-019b).

## 1. Bảng cổng của bộ test (kết luận)

| # | Ngưỡng bộ test (khóa) | Số đo (bật; tắt) | Kết luận |
|---|---|---|---|
| G1 | F1 chữ gộp vi+en+ru ≥ 0,58 | 0.6300 (P 0.50 / R 0.84); tắt 0.4106 | **đạt** |
| G2 | F1 chữ vi ≥ 0,45 | 0.5216; tắt 0.3204 | **đạt** |
| G4 | lặng < 450 ms: p50 ≤ 2,6 s; p95 ≤ 6,5 s (như dev, gộp vi+en+ru) | 1.96 / 5.86 s (n=335) | **đạt** |
| G5 | lặng ≥ 450 ms: p50 ≤ 1,2 s; p95 ≤ 4,5 s (như dev, gộp vi+en+ru) | 0.96 / 3.69 s (n=243) | **đạt** |
| G7 | chrF++ clip vs FLORES: gộp không giảm; mỗi chiều giảm ≤ 1 | gộp 120 clip 55.01 so 52.81 (+2.20); vi->en 50.35 so 47.28 (+3.06); en->vi 56.59 so 55.88 (+0.71); ru->en 58.11 so 55.27 (+2.83) | **đạt** |

Số từng bộ cho G4/G5 (để đối chiếu, như báo cáo dev; không dùng để kết luận), cờ bật:

| bộ | lặng<450 p50/p95 s (n) | lặng≥450 p50/p95 s (n) |
|---|---|---|
| vi | 1.44 / 4.28 (78) | 0.57 / 3.22 (61) |
| en | 3.39 / 6.73 (132) | 1.50 / 3.69 (107) |
| ru | 1.89 / 4.37 (125) | 0.66 / 3.03 (75) |

Theo `lock_a2_v5.md`, bộ test đạt khi cả G1, G2, G4, G5 và G7 đạt: **5/5 đạt** (G1 đạt, G2 đạt, G4 đạt, G5 đạt, G7 đạt). Báo cáo này không đề xuất đổi tham số và không đổi ngưỡng; kết luận bật mặc định hay giữ tắt là của Orchestrator và chủ dự án.

## 2. Chỉ số tham khảo (G3, G8, G9; không kết luận)

| # | Số đo trên bộ test |
|---|---|
| G3 | F1 bật so (tắt + 0,10): vi 0.5216 so 0.4204; en 0.7050 so 0.6372; ru 0.6410 so 0.4860; en-l2vi: không có bộ test |
| G8 | `flicker_ratio` bật so tắt (định nghĩa bench nguyên văn): vi 0.804 so 0.408; en 1.153 so 1.144; ru 1.427 so 1.440; gộp 3 bộ 1.106 so 0.965 (+0.141) |
| G9 | `punct_applied` p95 32 ms (p50 16, max 78, n=8491); từng bộ vi 32, en 32, ru 46 ms; tải nền ghi ở B-020, không phải đo máy yên |
| G6, G10, G11 | **chưa kiểm** (xem mục 5) |

## 3. Chỉ số theo từng bộ (cờ tắt, cờ bật)

| bộ | cờ | số câu chốt | F1 (P/R) | lặng<450 p50/p95 ms (n) | lặng≥450 p50/p95 ms (n) | câu gốc bị cắt vụn | chrF++ clip | khớp FLORES (câu) |
|---|---|---|---|---|---|---|---|---|
| vi | tắt | 659 | 0.3204 (0.21/0.71) | 119/1376 (52) | 483/641 (76) | 190/220 | 47.28 | 220/220 |
| vi | bật | 393 | 0.5216 (0.39/0.77) | 1436/4275 (78) | 569/3222 (61) | 141/220 | 50.35 | 220/220 |
| en | tắt | 455 | 0.5372 (0.45/0.68) | 1335/3090 (69) | 1206/1992 (115) | 160/312 | 55.88 | 312/312 |
| en | bật | 446 | 0.7050 (0.59/0.88) | 3391/6726 (132) | 1502/3691 (107) | 133/312 | 56.59 | 312/312 |
| ru | tắt | 410 | 0.3860 (0.31/0.50) | 310/1787 (48) | 608/832 (68) | 196/272 | 55.27 | 272/272 |
| ru | bật | 432 | 0.6410 (0.51/0.86) | 1885/4367 (125) | 662/3028 (75) | 148/272 | 58.11 | 272/272 |

## 4. Đặt cạnh số dev (S-025b), cờ bật; không giải thích bằng cách chỉnh gì

| chỉ số | dev (S-025b) | test (S-027) | chênh test − dev |
|---|---|---|---|
| F1 gộp vi+en+ru (bật) | 0.6536 | 0.6300 | -0.0236 |
| F1 gộp vi+en+ru (tắt) | 0.4134 | 0.4106 | -0.0028 |
| F1 vi (bật) | 0.5828 | 0.5216 | -0.0612 |
| F1 en (bật) | 0.7170 | 0.7050 | -0.0120 |
| F1 ru (bật) | 0.6509 | 0.6410 | -0.0099 |
| F1 vi (tắt) | 0.3389 | 0.3204 | -0.0185 |
| F1 en (tắt) | 0.5327 | 0.5372 | +0.0045 |
| F1 ru (tắt) | 0.3933 | 0.3860 | -0.0073 |
| G4 p50 gộp (s) | 2.04 | 1.96 | -0.08 |
| G4 p95 gộp (s) | 5.59 | 5.86 | +0.27 |
| G5 p50 gộp (s) | 0.82 | 0.96 | +0.15 |
| G5 p95 gộp (s) | 3.68 | 3.69 | +0.01 |
| chrF++ trung bình clip, 3 bộ (bật) | 55.85 | 55.01 | -0.83 |
| chrF++ trung bình clip, 3 bộ (tắt) | 53.31 | 52.81 | -0.50 |
| chrF++ bật trừ tắt, 3 bộ | +2.54 | +2.20 | -0.33 |
| chrF++ bật trừ tắt vi->en | +3.71 | +3.06 | -0.65 |
| chrF++ bật trừ tắt en->vi | +0.65 | +0.71 | +0.07 |
| chrF++ bật trừ tắt ru->en | +3.25 | +2.83 | -0.42 |

Số dev lấy từ `s025b_raw_20261124T025509Z.json` (B-019b cờ bật, B-015v3 cờ tắt); bộ dev có thêm en-l2vi, không có ở bộ test và không vào các số gộp ở trên. Test dùng cờ tắt/bật từ B-020 (cùng cấu hình, bộ test thay bộ dev).

## 5. Chưa kiểm

- G6 (tỉ lệ cắt vụn của bench): `bench longform-score` từ chối bộ test (B-020), nên không có số `fragmented_ratio`; không tính lại ở đây. Cột 'câu gốc bị cắt vụn' ở mục 3 là số mức chữ của S-024, không phải G6.
- G10 (RAM ba làn) và G11 (test engine/ui/bench): không thuộc phiên này.
- G9 trên máy yên: B-020 có tải nền trung bình tới 18,7 % (lượt vi tắt phải đợi), không ghim lõi; nợ D-7.
- Mỗi bộ một lượt, chưa có độ biến thiên giữa lượt; không có en-l2vi (không có bộ test).
- Cách gộp G4/G5 là gộp vi+en+ru như audit S-025 (cùng cách dev); số từng bộ ghi ở mục 1, không dùng để kết luận.
- Độ trễ chỉ tính trên ranh giới khớp ranh giới gốc ±1 từ; G7 gán câu vào clip theo thời điểm kết thúc.

## Checkpoint

- Cờ: `data_prep.assert_dev_only` mở bộ test chỉ khi `LT_S025_ALLOW_TEST=1` và id khớp mẫu bộ test v3; không có cờ thì chặn như cũ. Test bảo vệ cũ giữ nguyên và xanh khi không đặt cờ; `tests/test_s027.py` dùng id và dữ liệu giả.
- Test `scripts/punct_survey/tests` ×3 chạy **sau** lần sửa mã cuối và **trước** lượt chấm thật, không đặt cờ: `s027_pytest_1.log`: 125 passed, 2 warnings in 152.22s (0:02:32); `s027_pytest_2.log`: 125 passed, 2 warnings in 145.46s (0:02:25); `s027_pytest_3.log`: 125 passed, 2 warnings in 98.12s (0:01:38).
- Lượt chấm thật: một lần, `s027_run.py score` với cờ → `s027_raw_20261124T085821Z.json`; không chạy lại. Kiểm sạch (0b) chạy trước đó, chỉ đọc nhật ký và siêu dữ liệu lượt chạy.
- Ghi trong: `scripts/punct_survey/{data_prep,s027_run,s027_tables}.py`, `scripts/punct_survey/tests/test_s027.py`, `results/survey/s027_*`. Không sửa `engine/`, `bench/`, hợp đồng; không `git add/commit/push`, không `git worktree`, không `pip install`; không ghi đè tệp nào.
