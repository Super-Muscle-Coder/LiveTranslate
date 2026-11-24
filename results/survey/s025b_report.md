# S-025b: chấm lại cổng A2 (G1-G11) từ nhật ký B-019b (cờ bật) và B-015v3 (cờ tắt)

Wave 79, 24/11/2026 · scripts · hợp đồng 2.7.0 · bộ dev `v5dev-*-longform-v3` (bộ test chưa mở). Ngưỡng nguyên văn từ `.plans/v5/lock_a2_v5.md`, không đổi, không làm tròn có lợi. Dùng đúng mã S-025 (`s025_data/run/tables.py`); chỉ thêm chọn nguồn nhật ký bằng biến môi trường `LT_S025_INDEX` (= `results/bench/b019b_log_index_stream.json`) và `LT_S025_PREFIX=s025b`. Không đề xuất đổi tham số, không chạy bộ test.

Số thô: `s025b_raw_20261124T025509Z.json`; bảng đầy đủ do mã sinh (mục 2-5 của S-025, vẫn ghi chữ "B-019" ở vài chỗ): `s025b_gates_generated.md`; số bổ sung (V2, G8 bỏ hoa thường và dấu câu): `s025b_extra_20261124T025643Z.json` (mã `s025b_extra.py`).

Bước 0: hai test bảo vệ đỏ đã xanh bằng cách đổi 3 chuỗi văn bản trong `s025_tables.py` (không còn chữ `v5test`); không sửa test.

## 1. Bảng cổng (cờ bật = B-019b, cờ tắt = B-015v3)

| # | Ngưỡng đã khóa | Số đo B-019b | Kết luận |
|---|---|---|---|
| G1 | F1 chữ gộp vi+en+ru ≥ 0,62 | 0.6536 (P 0.53 / R 0.85); tắt 0.4134 | **đạt** |
| G2 | F1 chữ vi ≥ 0,50 | 0.5828; tắt 0.3389 | **đạt** |
| G3 | mỗi ngôn ngữ ≥ nền + 0,10 | vi 0.5828 / 0.4389; en 0.7170 / 0.6327; ru 0.6509 / 0.4933; en-l2vi 0.7530 / 0.6266 | **đạt** |
| G4 | lặng <450 ms: p50 ≤ 2,6 s; p95 ≤ 6,5 s | gộp vi+en+ru: 2.04 / 5.59 s (n=361) | **đạt** (cách gộp đã quyết ở audit S-025). Số từng bộ ở dưới |
| G5 | lặng ≥450 ms: p50 ≤ 1,2 s; p95 ≤ 4,5 s | gộp vi+en+ru: 0.82 / 3.68 s (n=256) | **đạt** (cùng cách gộp) |
| G6 | cắt vụn không cao hơn nền từng ngôn ngữ | vi 0.1556 so 0.2919; en 0.0361 so 0.0448; ru 0.0207 so 0.0449; en-l2vi 0.0669 so 0.0956 | **đạt** (cả 4 bộ) |
| G7 | chrF++ clip vs FLORES: gộp không giảm; mỗi chiều giảm ≤ 1 | gộp 120 clip 55.85 so 53.31 (+2.54); vi->en +3.71; en->vi +0.65; ru->en +3.25; en-l2vi không áp dụng | **đạt** |
| G8 | `flicker_ratio` tăng ≤ 0,05 (định nghĩa bench nguyên văn) | vi 0.809 so 0.437 (**+0.372**); en 1.136 so 1.229 (-0.093); ru 1.285 so 1.277 (+0.008); en-l2vi 1.455 so 1.696 (-0.241); gộp 4 bộ 1.144 so 1.111 (+0.032) | **trượt** ở bộ vi (gộp 4 bộ đạt) |
| G9 | `punct_applied` p95 ≤ 200 ms | p95 32 ms (p50 16, max 94; n=10435); vi 46, en 32, ru 32, en-l2vi 31. Máy không yên (tải nền 9-45 %) | **đạt** (chưa đo máy yên) |
| G10 | RAM đỉnh 3 làn tăng ≤ 500 MB | **chưa kiểm** (B-019b chỉ đo một làn; working set đỉnh một làn: vi 1045, en 1670, ru 1030, en-l2vi 1674 MB) | chưa kiểm |
| G11 | test engine 0 failed; ui, bench đúng mốc | **chưa kiểm** ở phiên này (chỉ chạy test `scripts/punct_survey`) | chưa kiểm |

**Số từng bộ cho G4/G5** (ghi để đối chiếu, không dùng để kết luận): lặng <450 p50/p95: vi 1.19/3.96 s; en 3.44/6.33; ru 1.87/4.60; en-l2vi 3.89/7.12 (gộp 4 bộ 2.74/6.41, n=581). Lặng ≥450: vi 0.60/4.80; en 1.33/2.77; ru 0.68/3.05; en-l2vi 1.35/3.25 (gộp 4 bộ 1.18/3.55, n=472). Nếu chấm từng bộ: G4 trượt ở en (p50) và en-l2vi (p50, p95); G5 trượt p95 ở vi (4.80 so 4,5). Gộp 4 bộ: G4 trượt p50 (2.74 so 2,6).

**G8 hai cách đếm** (định nghĩa bench nguyên văn là số kết luận; cột sau chỉ để đối chiếu): bỏ qua hoa thường và dấu câu, bật so tắt: vi 0.381 so 0.346 (+0.035); en 0.716 so 0.724 (-0.008); ru 0.784 so 1.216 (-0.432); en-l2vi 1.183 so 1.225 (-0.042); gộp 4 bộ 0.738 so 0.830 (-0.092). Tức mức tăng của vi nằm gần hết ở chữ đổi dạng lúc chốt (đúng với giải thích audit S-025).

## 2. So sánh ba cột

| chỉ số | B-015v3 (tắt) | B-019 (bật, trước E-029) | B-019b (bật, sau E-029) |
|---|---|---|---|
| G1 F1 gộp vi+en+ru | 0.4134 | 0.6720 | 0.6536 |
| F1 vi / en / ru / en-l2vi | 0.339 / 0.533 / 0.393 / 0.527 | 0.578 / 0.745 / 0.682 / 0.771 | 0.583 / 0.717 / 0.651 / 0.753 |
| G4 gộp vi+en+ru p50/p95 (s) | 0.47 / 2.45 | 2.14 / 5.60 | 2.04 / 5.59 |
| G5 gộp vi+en+ru p50/p95 (s) | 0.63 / 1.73 | 0.82 / 3.99 | 0.82 / 3.68 |
| G6 vi / en / ru / en-l2vi | 0.2919 / 0.0448 / 0.0449 / 0.0956 | 0.1634 / **0.0544** / 0.0405 / 0.0786 | 0.1556 / 0.0361 / 0.0207 / 0.0669 |
| G7 chrF++ gộp 120 clip | 53.31 | 56.07 | 55.85 |
| G8 vi / en / ru / en-l2vi | 0.437 / 1.229 / 1.277 / 1.696 | 0.810 / 1.167 / 1.371 / 1.499 | 0.809 / 1.136 / 1.285 / 1.455 |
| G8 gộp 4 bộ (tăng so tắt) | 1.111 | 1.180 (+0.069) | 1.144 (+0.032) |
| G9 p95 (ms) | - | 32 | 32 |
| Cổng trượt (đã chấm) | - | G6 (en), G8 | **G8 (vi)** |

(Cột B-019 lấy từ báo cáo S-025, cùng mã chấm; cột tắt lấy từ cùng báo cáo.) Thay đổi chính B-019 sang B-019b: G6 en từ trượt thành đạt (0.0544 sang 0.0361); G8 gộp 4 bộ từ +0.069 xuống +0.032 nhưng G8 ở vi gần như không đổi (+0.373 sang +0.372); F1 gộp -0.018 (en -0.028, ru -0.031, en-l2vi -0.018, vi +0.005); độ trễ p95 nhóm ≥450 giảm 0.31 s.

## 3. Đối chiếu với dự đoán s026 (V2 + V4 M=4, hạng 2 của bảng s026)

| chỉ số | s026 dự đoán | B-019b | chênh | ghi chú |
|---|---|---|---|---|
| F1 gộp (vi/en/ru/en-l2vi) | 0.648 (0.577/0.713/0.643/0.752) | 0.654 (0.583/0.717/0.651/0.753) | +0.006 (+0.006/+0.004/+0.008/+0.001) | trong 0,01 ở mọi bộ |
| lặng <450 p50/p95 (ms) | 1950 / 5690 | 2037 / 5593 | +87 / -97 | trong 100 ms |
| lặng ≥450 p50/p95 (ms) | 758 / 3631 | 818 / 3679 | +60 / +48 | trong 100 ms |
| G6 en | 0.0401 | 0.0361 | -0.0040 | cùng chiều (đạt) |
| G8 gộp, tăng so tắt | +0.019 | +0.032 | +0.013 | chênh số lớn hơn 0,01 (xem dưới); cùng kết luận gộp "đạt" |

- **Chênh lớn hơn 0,01 hoặc 100 ms:** chỉ có G8 gộp (+0.013). Chưa tìm được nguyên nhân từ nhật ký trong phiên này. Mô phỏng s026 dựng chữ tạm ổn định lại từ chữ (s026 mục "Giới hạn"), còn engine đưa chữ tạm thật; nên mô phỏng có thể bỏ sót phần nhấp nháy của chữ tạm. Đây là suy đoán, **chưa kiểm**. S-025 đã ghi mô phỏng khớp engine G8 trong 0,035.
- Dự đoán s026 nói G8 sẽ về "đạt" khi V2 bật. Số engine thật: **G8 gộp 4 bộ đạt (+0.032) nhưng G8 vi vẫn trượt (+0.372)**. Dự đoán s026 chỉ tính gộp nên không dự đoán được trượt ở vi; số từng bộ của s026 cho G8 ở vi chưa đối chiếu ở đây (không có trong bảng hạng 2 đã đọc).
- G4/G5, G6 en: khớp dự đoán.

## 4. Đối chiếu với B-019 (khác biệt)

Các chênh lệch lớn hơn 0,01 F1 giữa B-019 và B-019b: en 0.745 sang 0.717 (-0.028), ru 0.682 sang 0.651 (-0.031), en-l2vi 0.771 sang 0.753 (-0.018), gộp 0.672 sang 0.654 (-0.018). Hướng khớp với dự đoán s026 (V2 làm F1 gộp -0.022: en -0.032, ru -0.038), tức nhiều lần chốt hơn ở en, ru (số câu chốt en 441 sang 443, ru 420 sang 434, en-l2vi 636 sang 613, vi 410 sang 405). Độ trễ lặng <450 p50: vi 1233 sang 1185, en 3620 sang 3442, ru 2025 sang 1872, en-l2vi 4103 sang 3893 ms (giảm 48-210 ms, vượt 100 ms ở ru, en-l2vi, en). Nguyên nhân khớp với V2 (chốt ngay chỗ cắt cưỡng bức), nhưng **không tách riêng V2 và V4** nên chưa nói được phần của từng thay đổi.

## 5. Đếm số lần chốt theo V2

Cách đếm đúng như B-019b (`b019b_make_tables_stream.py`): `sentence_committed` có `reason=pause` trong 200 ms theo `stream_ms` sau `forced_cut`, theo thứ tự nhật ký, `speech_end` đặt lại. Mã của S-025b (`s025b_extra.py`) đếm lại độc lập và **khớp từng bộ**:

| bộ | `forced_cut` | chốt `pause` trong 200 ms (V2) | trong B-019 |
|---|---|---|---|
| vi | 23 | 5 | 0 |
| en | 137 | 55 | 0 |
| ru | 164 | 70 | 0 |
| en-l2vi | 79 | 33 | 0 |
| tổng | 403 | **163** (40 % số lần cắt cưỡng bức) | 0 |

V2 có tác dụng ở cả 4 bộ; B-019 (trước E-029) không có lần nào. (Tôi thử đếm theo `stream_ms` của `speech_end` thay vì thứ tự nhật ký: en 58, còn lại giữ nguyên; số dùng là số theo thứ tự nhật ký, khớp B-019b.)

## 6. Chưa kiểm

- G10 ba làn; G11 (test engine/ui/bench; chỉ chạy test `scripts/punct_survey`).
- G9 trên máy yên (tải nền 9-45 %, không ghim lõi, nợ D-7).
- Mỗi bộ chỉ 1 lượt, chưa có độ biến thiên giữa lượt; tham số được chọn trên chính bộ dev.
- Nguyên nhân chênh G8 gộp +0.013 so với s026 (suy đoán ở mục 3, chưa kiểm).
- Không tách đóng góp của V2 và V4 trong chênh B-019/B-019b.
- Độ trễ chỉ tính trên ranh giới khớp ranh giới gốc ±1 từ (n khác nhau giữa bật và tắt).
- G8 vi: giải thích "chữ đổi dạng lúc chốt" lấy từ audit S-025 và từ cột bỏ hoa thường/dấu câu ở trên; chưa kiểm từng câu.
- Không chạy bộ test (`v5test-*`), theo plan.

## Checkpoint

- Test: `scripts/punct_survey/tests` **85 passed ×3** sau lần sửa mã cuối (`s025b_pytest_1.log`, `_2`, `_3`), 0 failed; không sửa tệp `.py` nào sau khi chạy (báo cáo này là `.md`).
- Ghi: `scripts/punct_survey/s025_data.py` (chọn chỉ mục bật qua `LT_S025_INDEX`; không đặt thì như cũ), `s025_run.py`, `s025_tables.py` (tiền tố `LT_S025_PREFIX`; sửa 3 chuỗi `v5test`), `s025b_extra.py` (mới); `results/survey/s025b_*`. Không sửa test, `engine/`, `bench/`, hợp đồng, ngưỡng, tham số. Không ghi đè tệp nào; `s025b_gates_generated.md` là bản sinh nguyên của mã (đổi tên từ `s025b_report.md` trước khi viết báo cáo này).
- Không `git add/commit/push`, không `git worktree`, không `pip install`.
