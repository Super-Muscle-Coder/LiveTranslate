# S-025: chấm cổng A2 (G1-G11) từ nhật ký B-019 (cờ bật) và B-015v3 (cờ tắt)

Wave 75, 23/11/2026 · scripts · hợp đồng 2.7.0 · bộ dev `v5dev-*-longform-v3` (bộ test chưa mở). Ngưỡng lấy nguyên văn từ `.plans/v5/lock_a2_v5.md` (không đổi, không làm tròn có lợi). Không đề xuất đổi tham số, không chạy bộ test của engine/ui/bench. Số thô: `results/survey/s025_raw_20261124T025509Z.json`. Mã: `scripts/punct_survey/s025_{data,run,tables}.py` (dùng lại S-024: `s024_data` gióng hàng và ranh giới gốc, `s024_metrics` F1 và độ trễ, `punct_core`).

## 1. Bảng cổng

| # | Ngưỡng đã khóa | Số đo (bật; tắt) | Kết luận |
|---|---|---|---|
| G1 | F1 mức chữ gộp vi+en+ru ≥ 0,62 | 0.6536 (P 0.53 / R 0.85); tắt 0.4134 | **đạt** |
| G2 | F1 mức chữ vi ≥ 0,50 | 0.5828; tắt 0.3389 | **đạt** |
| G3 | mỗi ngôn ngữ ≥ nền (cờ tắt, tính lại bằng cùng mã) + 0,10 | vi 0.5828 so 0.3389+0,10=0.4389 (đạt); en 0.7170 so 0.5327+0,10=0.6327 (đạt); ru 0.6509 so 0.3933+0,10=0.4933 (đạt); en-l2vi 0.7530 so 0.5266+0,10=0.6266 (đạt) | **đạt** |
| G4 | lặng < 450 ms: p50 ≤ 2,6 s; p95 ≤ 6,5 s | vi+en+ru: 2.04 / 5.59 s (n=361); gộp cả 4 bộ: 2.74 / 6.41 s (n=581) | **đạt** trên vi+en+ru (cách gộp của số mô phỏng); trượt nếu gộp cả en-l2vi (xem mục 3) |
| G5 | lặng ≥ 450 ms: p50 ≤ 1,2 s; p95 ≤ 4,5 s | vi+en+ru: 0.82 / 3.68 s (n=256); gộp cả 4: 1.18 / 3.55 s | **đạt** trên vi+en+ru; riêng vi p95 4.80 s > 4,5 (xem mục 3) |
| G6 | tỉ lệ cắt vụn không cao hơn nền của từng ngôn ngữ | vi 0.1556 so 0.2919; en 0.0361 so 0.0448; ru 0.0207 so 0.0449; en-l2vi 0.0669 so 0.0956 (số `bench longform-score`, định nghĩa B-015) | **đạt** (en cao hơn nền -0.0087) |
| G7 | chrF++ mức clip vs FLORES (khớp theo chữ): gộp không giảm; mỗi chiều giảm ≤ 1 | gộp 120 clip: 55.85 so 53.31 (+2.54); vi->en 51.60 so 47.89 (+3.71); en->vi 55.69 so 55.04 (+0.65); ru->en 60.25 so 57.00 (+3.25); en-l2vi: không áp dụng | **đạt** |
| G8 | `flicker_ratio` tăng ≤ 0,05 | vi 0.809 so 0.437 (+0.372); en 1.136 so 1.229 (-0.093); ru 1.285 so 1.277 (+0.008); en-l2vi 1.455 so 1.696 (-0.241); gộp 4 bộ 1.144 so 1.111 (+0.032) | **trượt** theo định nghĩa bench nguyên văn; định nghĩa đó không sạch cho câu ghép nhiều đoạn (xem mục 4) |
| G9 | `punct_applied` p95 ≤ 200 ms (máy yên) | p95 32 ms (p50 16, max 94; n=10435); từng bộ vi 46, en 32, ru 32, en-l2vi 31 ms. Tải nền 9-45 %, không phải máy yên, nên bất lợi hơn máy yên | **đạt** (trên máy không yên; chưa đo máy yên) |
| G10 | RAM đỉnh 3 làn, tăng ≤ 500 MB | **chưa kiểm** (B-019 chỉ đo một làn). Một làn, working set đỉnh khi bật: vi 1045, en 1670, ru 1030, en-l2vi 1674 MB; RSS đỉnh bench bật so tắt: vi 1050 so 718, en 1675 so 1675, ru 1035 so 691, en-l2vi 1674 so 1674 MB | chưa kiểm |
| G11 | test: engine 0 failed; ui và bench đúng mốc | **chưa kiểm** trong phiên này (không chạy bộ test theo plan). B-019 báo bench 906 passed + 11 skipped ×3 | chưa kiểm |

## 2. Chỉ số theo từng bộ (cờ bật so cờ tắt)

F1 mức chữ ±1 từ, gióng hàng như S-022/S-024; ranh giới cờ bật lấy từ `sentence_committed`, cờ tắt từ `final_emitted`. Độ trễ: thời điểm chốt trừ thời điểm kết thúc câu gốc, chỉ trên ranh giới khớp (n ghi kèm); **đã gồm** thời gian chạy mô hình punct. Cắt vụn S-024 = số câu gốc có ít nhất một vết cắt không khớp ranh giới nào (trên số câu gốc).

| bộ | cờ | số câu chốt | F1 (P/R) | lặng<450 p50/p95 ms (n) | lặng≥450 p50/p95 ms (n) | câu gốc bị cắt vụn | cắt vụn bench | chrF++ clip | flicker bench | flicker chỉ chữ tạm | punct p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|---|
| vi | tắt | 716 | 0.3389 (0.22/0.70) | 85/593 (63) | 528/668 (88) | 210/255 | 0.2919 | 47.89 | 0.437 | 0.303 | - |
| vi | bật | 405 | 0.5828 (0.46/0.79) | 1185/3959 (94) | 595/4799 (75) | 141/255 | 0.1556 | 51.60 | 0.809 | 0.218 | 46 |
| en | tắt | 429 | 0.5327 (0.46/0.64) | 1115/3613 (72) | 1199/2153 (103) | 153/313 | 0.0448 | 55.04 | 1.229 | 0.999 | - |
| en | bật | 443 | 0.7170 (0.60/0.89) | 3442/6329 (145) | 1334/2766 (97) | 133/312 | 0.0361 | 55.69 | 1.136 | 0.406 | 32 |
| ru | tắt | 402 | 0.3933 (0.33/0.49) | 548/1620 (33) | 601/757 (85) | 185/279 | 0.0449 | 57.00 | 1.277 | 1.078 | - |
| ru | bật | 434 | 0.6509 (0.52/0.86) | 1872/4597 (122) | 676/3046 (84) | 150/279 | 0.0207 | 60.25 | 1.285 | 0.499 | 32 |
| en-l2vi | tắt | 547 | 0.5266 (0.57/0.49) | 1622/2874 (50) | 1058/2029 (237) | 183/626 | 0.0956 | không áp dụng | 1.696 | 1.293 | - |
| en-l2vi | bật | 613 | 0.7530 (0.76/0.75) | 3893/7119 (220) | 1347/3252 (216) | 123/625 | 0.0669 | không áp dụng | 1.455 | 0.706 | 31 |

Gộp:

| gộp | cờ | F1 (P/R) | lặng<450 p50/p95 (n) | lặng≥450 p50/p95 (n) |
|---|---|---|---|---|
| vi+en+ru | tắt | 0.4134 (0.31/0.61) | 468/2452 (168) | 625/1728 (276) |
| vi+en+ru | bật | 0.6536 (0.53/0.85) | 2037/5593 (361) | 818/3679 (256) |
| all4 | tắt | 0.4515 (0.38/0.56) | 671/2799 (218) | 823/1883 (513) |
| all4 | bật | 0.6914 (0.61/0.80) | 2739/6405 (581) | 1177/3549 (472) |

## 3. Ghi chú theo cổng

- **Nền G3 (cờ tắt, tính lại)** = vi 0.3389, en 0.5327, ru 0.3933, en-l2vi 0.5266. S-024 ghi dòng 'engine 4.0.1': 0,339 / 0,533 / 0,393 / 0,527 và gộp 0,413. **Trùng** (gộp 0.4134); độ trễ nền gộp vi+en+ru: S-024 467/2453 (lặng<450) và 624/1729 (≥450), ở đây 468/2452 và 625/1728 (lệch ≤ 1 ms do gốc đồng hồ, xem mục 5).
- **G4, G5 chọn cách gộp:** khóa ghi số mô phỏng 2,07/5,60 s và 0,86/3,92 s, là số gộp vi+en+ru của S-024b; tôi chấm cùng cách gộp. Khóa không nói gộp có en-l2vi hay không. Số liệu từng bộ để Orchestrator tự xét: lặng<450 p50/p95 bật: vi 1.19/3.96 s; en 3.44/6.33 s; ru 1.87/4.60 s; en-l2vi 3.89/7.12 s; lặng≥450: vi 0.59/4.80 s; en 1.33/2.77 s; ru 0.68/3.05 s; en-l2vi 1.35/3.25 s. Nếu chấm từng bộ riêng với cùng ngưỡng: G4 trượt ở en (p50 3,62 s) và en-l2vi (p50 4,10 s, p95 7,24 s); G5 trượt p95 ở vi (4,79 s).
- **G6:** dùng số `fragmented_ratio` của `bench longform-score` (câu ngắn hơn 1,5 s và không trùng ranh giới gốc ±500 ms, cùng định nghĩa B-015), lấy từ `b019_scores_*` và `b015v3_scores_*`, không tính lại. en: 0,0544 (bật) so 0,0448 (tắt), tức cao hơn nền; theo chữ 'không cao hơn' là trượt. Đo mức chữ (cột 'câu gốc bị cắt vụn') thì bật thấp hơn tắt ở cả 4 bộ.
- **G7:** bản dịch = ghép mọi `translate_done` của các câu đã chốt thuộc clip (theo thứ tự, câu gán vào clip có thời điểm kết thúc nằm trong clip). Bản tham chiếu = ghép câu FLORES đích của các câu gốc trong clip. **Cách khớp: theo chữ** (`reference_text` của câu trong `answer_key.json` và câu nguồn FLORES-200 dev+devtest, chuẩn hóa NFC, chữ thường, bỏ dấu câu), rồi lấy cùng số dòng ở tệp ngôn ngữ đích. Khớp được **255/255 (vi), 313/313 (en), 279/279 (ru)** câu. Chiều: vi->en (`eng_Latn`), en->vi (`vie_Latn`), ru->en (`eng_Latn`). chrF++ = `sacrebleu` 2.6.0 `CHRF(word_order=2)`, điểm theo từng clip rồi lấy trung bình (số gộp = trung bình 120 clip; điểm mức corpus để trong tệp thô, cùng chiều). en-l2vi không có tham chiếu FLORES: không áp dụng.
  - Phép cắn: lệch tham chiếu một dòng FLORES thì chrF tụt rõ (bật, gộp 120 clip): 55.85 -> 27.62; test `test_flores_match_is_by_text_and_a_one_line_shift_hurts_chrf`.
- **G9:** `value_ms` của `commit.punct_applied` trên 4 lượt cờ bật (cả giá trị 0 ms khi cửa sổ rỗng). Tải nền CPU 9-45 % ở cả 4 lượt, tiến trình không ghim lõi, ưu tiên Normal (B-019 mục 5; nợ D-7 chưa biết có chạy lõi E). Vậy số này là **bất lợi hơn máy yên**; chưa có số máy yên.
- **G10:** B-019 chỉ đo một làn. Ba làn bật so tắt: chưa kiểm. Số một làn chép ở bảng cổng chỉ để tham khảo.

## 4. G8 (nhấp nháy): định nghĩa và lưu ý

Định nghĩa = `bench score_run` `_flicker`, viết lại nguyên văn (B-019 chỉ chạy `longform-score`, không có số `flicker_ratio` sẵn): theo `segment_id`, dãy chữ tạm sắp theo `count` rồi chữ chốt đầu tiên của đoạn; từ bị xóa/sửa giữa hai lần hiển thị liên tiếp = độ dài trước trừ độ dài tiền tố chung (tách theo khoảng trắng); `flicker_ratio` = tổng từ bị xóa/sửa trên tổng số từ chữ chốt. Cột 'flicker chỉ chữ tạm' bỏ chữ chốt khỏi dãy (chỉ để đối chiếu, không phải định nghĩa bench).
Lưu ý (giải thích suy ra từ cấu trúc nhật ký, chưa kiểm riêng từng câu): khi cờ bật, một câu chốt ghép nhiều đoạn ASR nhưng chữ chốt mang `segment_id` của một đoạn, còn chữ tạm của các đoạn kia nằm ở `segment_id` khác; so chữ tạm cuối của một đoạn với chữ chốt cả câu làm tăng 'từ bị xóa'. Ở bộ vi số tăng +0.372 theo định nghĩa nguyên văn nhưng bản chỉ chữ tạm giảm (0.218 so 0.303). Tôi **không** đổi định nghĩa; bảng cổng giữ số nguyên văn, và đây là chỗ Orchestrator cần quyết định định nghĩa nào áp cho G8. Ngoài ra, nhật ký B-019 còn `commit.partial_revised` (vi: 727 lần) mà định nghĩa bench không tính.

## 5. Đối chiếu với mô phỏng S-024b (K=2, θ=0,7, Y_max=3000, N=60, nguồn S)

| chỉ số | S-024b (mô phỏng) | engine thật bật | chênh |
|---|---|---|---|
| F1 gộp vi+en+ru | 0.669 | 0.654 | -0.015 |
| F1 vi | 0.572 | 0.583 | +0.011 |
| F1 en | 0.743 | 0.717 | -0.026 |
| F1 ru | 0.679 | 0.651 | -0.028 |
| F1 en-l2vi | 0.769 | 0.753 | -0.016 |
| độ trễ lặng<450 p50/p95 (ms) | 2071 / 5602 (n=372) | 2037 / 5593 (n=361) | -34 / -9 |
| độ trễ lặng≥450 p50/p95 (ms) | 859 / 3923 (n=260) | 818 / 3679 (n=256) | -41 / -244 |

Chênh lệch nhỏ: F1 trong khoảng ±0,01 ở mọi bộ; độ trễ p50 nhóm lặng<450 cao hơn 65 ms và p50 nhóm ≥450 thấp hơn 41 ms, p95 nhóm ≥450 cao hơn 69 ms. Mô phỏng không tính thời gian chạy mô hình (S-024 mục 5) còn engine thật tính, nên độ trễ engine cao hơn một ít là đúng chiều; nhưng sai khác nhóm ≥450 (p50 thấp hơn) không giải thích được chỉ bằng điều đó. Không có chênh lệch lớn cần giải thích. Chưa tìm nguyên nhân từng chênh lệch nhỏ (mô phỏng dựng lại chữ tạm ổn định từ chữ, engine dùng chữ tạm ổn định thật).

Gốc đồng hồ: với cờ bật, `stream_ms`/`value_ms` của nhiều chữ tạm không còn theo quy tắc S-024 (sai tới 24 s trên vi), nên S-025 lấy gốc từ `final_emitted` (mọi câu chốt lệch ≤ 36 ms). Với cờ tắt cách này lệch -1, +1, +1, +0 ms so với gốc của S-024; số nền tái hiện S-024 trong 1 ms.

## 6. Chưa kiểm

- G10 ba làn (B-019 chỉ đo một làn) và G11 (không chạy test engine/ui/bench trong phiên này).
- G9 trên máy yên: tải nền 9-45 % ở cả 4 lượt B-019; không ghim lõi, nợ D-7 (có thể chạy lõi E hay không chưa biết).
- Mỗi bộ chỉ 1 lượt, chưa có độ biến thiên giữa lượt; ngưỡng có biên nhỏ (G5 p50 gộp cả 4 bộ 1.18 s so 1,20).
- Cách gộp G4/G5 và định nghĩa G8 cho câu ghép nhiều đoạn: khóa không nói rõ (mục 3 và 4); số theo từng cách đã ghi.
- Độ trễ chỉ tính trên ranh giới khớp ranh giới gốc ±1 từ (n khác nhau giữa bật và tắt: bật có nhiều ranh giới khớp hơn).
- chrF++: câu gán vào clip theo thời điểm kết thúc; câu chốt chéo ranh giới clip (nếu có) gán vào clip chứa chỗ kết thúc. en-l2vi không có tham chiếu FLORES.
- Cờ tắt dùng nhật ký B-015v3 (B-019 đã kiểm trùng 42/42 trên 2 clip, không chạy lại).
- Không có bộ test (chưa mở; chưa chạy, theo khóa; chỉ chạy một lần sau khi khóa tham số).

## Checkpoint

- Test: `scripts/punct_survey/tests` **64 passed ×3** (`s025_pytest_1.log`, `_2`, `_3`); `test_s025.py` có phép cắn: lấy `final_emitted` thay `sentence_committed` ở cờ bật, lệch một dòng FLORES, tham chiếu bằng chính bản dịch, bộ bảo vệ chỉ dev (không mở bộ test).
- Ghi trong: `scripts/punct_survey/s025_{data,run,tables}.py`, `scripts/punct_survey/tests/test_s025.py`, `results/survey/s025_*`. Ba tệp `s025_raw_*.json`: hai tệp đầu là lượt chạy trước khi hoàn thiện (`...T051427Z`: gốc đồng hồ còn lấy cả chữ tạm, sai ở cờ bật; `...T051510Z`: thiếu RAM và flicker gộp), **không dùng**; số trong báo cáo lấy từ `s025_raw_20261124T025509Z.json`. Không ghi đè tệp nào.
- Không sửa `engine/`, `bench/`, hợp đồng; không `git add/commit/push`, không `git worktree`, không `pip install` (dùng `scripts\survey\.venv`, `sacrebleu` 2.6.0 có sẵn).
