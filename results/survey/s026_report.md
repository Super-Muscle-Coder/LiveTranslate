# S-026: mô phỏng 5 cải tiến ghép câu (V1–V5) trên bộ dev, trước E-029

Wave 76, 23/11/2026 · scripts · hợp đồng 2.7.0 · bộ dev `v5dev-*-longform-v3` (`v5test-*` không mở, có test quét mã). Ngưỡng lấy nguyên văn từ `.plans/v5/lock_a2_v5.md` (không đổi). **Không chọn cấu hình**; bảng chỉ xếp hạng theo số đếm đơn giản. Đây là **mô phỏng** trên nhật ký B-015v3 (cờ tắt), không phải engine.

Mã: `scripts/punct_survey/s026_{model,data,sim,run,tables}.py`, `tests/test_s026.py`. Số thô: `s026_raw_<bộ>_20261123T064045Z.json` (4 tệp). Bảng đầy đủ: `s026_tables_20261123T064045Z.md`; mọi ô dạng CSV: `s026_grid_20261123T064045Z.csv`. Nhật ký chạy: `s026_run_20261123T064045Z.log`. Không ghi đè tệp nào.

## 1. Mốc gốc tái hiện S-024b (và khớp engine thật)

Cấu hình khóa: K=2, θ=0,7, Y_max=3000, N=60, W=64, nguồn S.

- **Đồng nhất với S-024b**: cả 4 bộ có tally (dung sai 0/1/2), mẫu độ trễ, số lần chốt, số lần gọi mô hình, số câu gốc bị cắt vụn **giống hệt** tệp S-024b (vi 0,5724 / en 0,7434 / ru 0,6795 / en-l2vi 0,7691). Danh sách commit cũng bằng `simulate_b` (test).
- Mô phỏng nay còn dựng lại **cái engine hiển thị** (chữ tạm và chữ chốt, theo `_emit_sentence_partial` và `render_sentence` của engine) để đo G6 mức thời gian và G8. So với engine thật bật cờ (S-025):

| chỉ số | mô phỏng | engine thật |
|---|---|---|
| F1 gộp vi+en+ru | 0,669 | 0,672 |
| cắt vụn mức thời gian vi / en / ru / en-l2vi | 0,1675 / 0,0539 / 0,0401 / 0,0761 | 0,1634 / 0,0544 / 0,0405 / 0,0786 |
| nhấp nháy bench gộp 4 bộ | 1,171 | 1,180 |
| độ trễ lặng<450 p50/p95 gộp (ms) | 2071 / 5602 | 2136 / 5598 |
| độ trễ lặng≥450 p50/p95 gộp (ms) | 859 / 3923 | 818 / 3992 |

Sai khác nhỏ, cùng cỡ với S-025 mục 5 (mô phỏng không tính thời gian chạy mô hình). Chỉ số cắt vụn mức thời gian của mô phỏng được kiểm riêng: trên nhật ký cờ tắt, hàm tính trùng **đúng** `fragmented_ratio` của bench ở 4 bộ (test). Đặc biệt, mô phỏng tái hiện G6 trượt ở en (0,0539 > 0,0448) và G8 trượt (+0,060 gộp; engine +0,069).

## 2. Từng biến thể riêng lẻ

"cổng" = số cổng mô phỏng được đạt trong 7 (G1 G2 G3 G4 G5 G6 G8); G7, G9, G10, G11 **không đo được ở đây**. G4/G5 chấm trên gộp vi+en+ru (cách đọc của S-025). Cổng trượt của mốc gốc: **G6 (en) và G8**.

| cấu hình | cổng | F1 gộp (vi/en/ru/en-l2vi) | G4 p50/p95 ms | G5 p50/p95 ms | G6 en | G8 gộp (tăng) | >30 từ |
|---|---|---|---|---|---|---|---|
| mốc gốc | 5/7 | 0,669 (0,572/0,743/0,679/0,769) | 2071/5602 | 859/3923 | 0,0539 trượt | 1,171 (+0,060) trượt | 3,0 % |
| V1 | 5/7 | không đổi | không đổi | không đổi | không đổi | 1,444 (+0,333) trượt | 3,0 % |
| V2 | 6/7 | 0,647 (0,577/0,712/0,641/0,766) | 1950/5758 | 769/3631 | 0,0517 trượt | 1,128 (+0,017) đạt | 2,6 % |
| V3 (K=1) | 6/7 | 0,660 (0,570/0,740/0,659/0,768) | 1892/5394 | 859/3646 | 0,0510 trượt; ru 0,0523 trượt | 1,154 (+0,043) đạt | 2,8 % |
| V4 (M=3) | 5/7 | 0,678 (0,576/0,755/0,689/0,767) | 2071/5602 | 859/3923 | 0,0481 trượt | 1,174 (+0,063) trượt | 3,1 % |
| V4 (M=4) | 5/7 | 0,674 (0,572/0,751/0,688/0,756) | 2087/5690 | 805/3923 | 0,0462 trượt | 1,174 (+0,063) trượt | 3,1 % |
| V5 (N=30) | 5/7 | 0,642 (0,506/0,737/0,677/0,769) | 2065/5770 | 813/3631 | 0,0551 trượt | 1,168 (+0,056) trượt | 0,5 % |
| V5 (N=40) | 5/7 | 0,664 (0,559/0,741/0,679/0,769) | 2071/5690 | 813/3923 | 0,0537 trượt | 1,170 (+0,059) trượt | 2,7 % |

Nhận xét theo số:

- **V1 làm G8 xấu đi** theo định nghĩa bench nguyên văn: +0,273 gộp (vi +0,84, ru +0,39); ở cách bỏ qua hoa thường và dấu câu thì **không đổi** (0,756), vì V1 chỉ đổi dạng chữ. Lý do là dấu "nhảy": trong 3763 lần một dấu hiện ra ở chữ tạm có 1873 lần bị đổi hoặc mất ở chữ tạm kế, thêm 477 lần khác đúng ở lúc chốt; **1648 trong 1873 lần nhảy nằm ở từ ổn định cuối cùng** (mô hình chưa có chữ phía sau nên dấu ở từ cuối không đáng tin). F1, độ trễ, cắt vụn không đổi vì V1 chỉ là hiển thị. Biến thể "bỏ dấu ở từ ổn định cuối" **không nằm trong plan, không được thử**; số nhảy ở từ cuối cho thấy đó là chỗ cần xem.
- **V2** (xác nhận ở chỗ cắt cưỡng bức) là biến thể duy nhất đưa G8 về đạt mà không đổi gì khác (+0,017); giảm độ trễ cả hai nhóm (p50 −121 / −90 ms; p95 nhóm ≥450 −292 ms, p95 nhóm <450 +156 ms) và >30 từ 3,0→2,6 %. Giá: **F1 gộp −0,022** (en −0,032, ru −0,038), thêm 61 câu (nhiều câu hơn, cắt thêm ở en, ru). Kiểm θ chạy trên 23 / 133 / 157 / 77 chỗ cắt (vi/en/ru/en-l2vi), xác nhận 5 / 54 / 68 / 34.
- **V3 (K=1)**: p50 lặng<450 −179 ms, p95 −208 ms, p95 lặng≥450 −277 ms; F1 gộp −0,009 (ru −0,020); G6 ru trượt thêm (0,0523 > 0,0449).
- **V4**: F1 tăng (+0,009 M=3; +0,005 M=4), cắt vụn mức thời gian giảm ở mọi bộ (en 0,0539→0,0481/0,0462) nhưng **không đủ để G6 en đạt** khi dùng riêng; không đổi độ trễ, G8. M=4 làm en-l2vi F1 −0,013.
- **V5**: N=30 làm câu dài biến mất (>30 từ 3,0→0,5 %, dài nhất 32 từ) nhưng **F1 vi −0,066** (0,572→0,506; G2 vẫn đạt 0,506 ≥ 0,50 sát biên) và F1 gộp −0,027; N=40 gần như không đổi ở ngoài vi (−0,013). Số lần chốt theo quy tắc độ dài ("cap") ở vi: 1 → 69 (N=30) / 15 (N=40).
- **Khả năng chỉ hiển thị trong plan nói 4 điểm yếu**: nói liền chậm ở en và en-l2vi (p50 3,6 / 4,0 s) **không biến thể nào sửa được**: tốt nhất V2+V3+V4 còn en 3,4 s, en-l2vi 3,7 s (mục 4a của bảng); chấm riêng từng bộ, G4 trượt en và en-l2vi, G5 trượt vi (p95) ở mọi cấu hình trừ vài cấu hình có N=30.

Biến thể "có lợi" theo số (mô tả, không chọn): V2 và V3 là hai biến thể duy nhất cải thiện độ trễ và G8 cùng lúc; V4 cải thiện F1 và cắt vụn; V5 chỉ cải thiện độ dài câu và đổi bằng F1 vi; V1 không có lợi theo G8.

## 3. Cấu hình gộp (đủ 72 tổ hợp, không chỉ những biến thể có lợi)

Đã chạy đủ V1 × V2 × K{2,1} × M{tắt,3,4} × N{60,30,40}. Xếp hạng theo: số cổng mô phỏng đạt, rồi số tiểu kiểm đạt (trong 20: G3, G6, G4, G5, G8 mỗi thứ theo 4 bộ), rồi F1 gộp. Chỉ là cách xếp bảng, không phải khuyến nghị. Mốc gốc hạng 47/72.

Cấu hình đạt **7/7 cổng mô phỏng** (5 cấu hình, đều có V2 + V4(M=4), không có V1):

| hạng | cấu hình | tiểu kiểm | F1 gộp (vi/en/ru/en-l2vi) | G4 p50/p95 | G5 p50/p95 | G6 en | G8 gộp (tăng) | >30 từ |
|---|---|---|---|---|---|---|---|---|
| 1 | V2+V4(M=4)+V5(N=30) | 15/20 | 0,621 (0,505/0,708/0,643/0,752) | 1928/5690 | 758/3152 | 0,0417 | 1,129 (+0,018) | 0,5 % |
| 2 | V2+V4(M=4) | 14/20 | 0,648 (0,577/0,713/0,643/0,752) | 1950/5690 | 758/3631 | 0,0401 | 1,130 (+0,019) | 2,8 % |
| 3 | V2+V4(M=4)+V5(N=40) | 14/20 | 0,642 (0,563/0,711/0,643/0,752) | 1950/5758 | 750/3631 | 0,0399 | 1,130 (+0,019) | 2,5 % |
| 4 | V2+V3(K=1)+V4(M=4) | 14/20 | 0,639 (0,574/0,706/0,626/0,752) | 1742/5355 | 758/3474 | 0,0396 | 1,118 (+0,006) | 2,6 % |
| 5 | V2+V3(K=1)+V4(M=4)+V5(N=40) | 14/20 | 0,634 (0,559/0,705/0,626/0,752) | 1742/5394 | 750/3474 | 0,0395 | 1,118 (+0,007) | 2,4 % |

Nhận xét theo số:

- **Biên mỏng ở G1**: hạng 1 có F1 gộp 0,621 so ngưỡng 0,62; V2+V3(K=1)+V4(M=4)+V5(N=30) trượt G1 (0,618). Mô phỏng khớp engine trong khoảng ±0,006 F1 (S-025), tức nhỏ hơn biên này ở hạng 1.
- Hạng 2: giữ F1 vi 0,577 và còn biên G1 0,028; G6 đạt ở cả 4 bộ (en 0,0401 ≤ 0,0448) nhờ V2+V4 cùng nhau (riêng từng cái thì trượt).
- G3 (≥ nền engine tắt + 0,10) đạt ở cả 4 bộ ở mọi cấu hình có trong mục này (en-l2vi thấp nhất: 0,752 so 0,6266).
- Mọi cấu hình có V1 đều trượt G8 (+0,27 đến +0,34); cấu hình 7/7 duy nhất mà có V1 thì không có.
- Ba cấu hình theo số khác nhau: (a) hạng 2 — ít thay đổi nhất, F1 cao nhất trong nhóm 7/7; (b) hạng 4 — độ trễ thấp nhất trong nhóm 7/7 (G4 p50 1742 ms), F1 ru thấp hơn (0,626); (c) hạng 1 — câu ngắn nhất (>30 từ 0,5 %, dài nhất 32) với F1 vi 0,505 sát G2.
- **Chấm riêng từng bộ, không cấu hình nào đạt G4/G5 ở en và en-l2vi** (p50 lặng<450 3,4 s en; 3,7–3,9 s en-l2vi so 2,6 s). Trong nhóm 7/7 tiểu kiểm tối đa là 15/20.

## 4. Chưa kiểm

- **Đây là mô phỏng**, không phải engine. Mô phỏng khớp engine ±0,006 F1 và vài chục ms (mục 1) trên cấu hình khóa; **các biến thể mới (V1, V2…) chưa được kiểm với engine**. V2 thay đổi cả thứ tự chốt nên có thể lệch nhiều hơn.
- **G9 (thời gian mô hình), G10 (RAM 3 làn)** không đo được: mô phỏng không đo thời gian thật; số lần gọi mô hình mỗi giây không đổi ở mọi cấu hình (1,01/s, V2 dùng lại kết quả cửa sổ, V1 không chạy thêm mô hình), nhưng việc chạy cửa sổ khác nhau ở mỗi cấu hình chưa đo thời gian. **G7 (chrF++)** không đo được: không có bản dịch trong mô phỏng; V2, V3, V4, V5 đổi ranh giới câu nên có thể đổi chất lượng dịch. **G11** không chạy.
- Độ trễ mô phỏng không gồm thời gian chạy mô hình (engine gồm).
- Mỗi bộ một lượt, chưa có độ biến thiên; tham số được thử **trên chính bộ dev** (có rủi ro khớp quá mức; V2 và V3 chưa thấy trên giọng khác). Bộ test `v5test-*` chưa dùng.
- Mô hình hiển thị của V1 và G8: chữ tạm hiển thị dựng lại từ nhật ký cờ tắt (sổ chưa chốt + đuôi chưa ổn định), dấu và chữ hoa lấy từ kết quả cửa sổ gần nhất. Khớp engine ở G8 gộp (1,171 so 1,180) nhưng **ở en-l2vi lệch 1,464 so 1,499** và vi 0,806 so 0,810. Số "dấu nhảy" không có số đối chiếu từ engine.
- G6 mức thời gian dùng ước lượng nội suy vị trí cuối câu như engine; lệch nhỏ so engine ở vi (0,1675 so 0,1634) và en-l2vi (0,0761 so 0,0786). Biên G6 en rất nhỏ (0,0401 so 0,0448 ở hạng 2; 0,0417 ở hạng 1).
- Biến thể V2 áp cho mọi đoạn bị cắt cưỡng bức mà **không** do VAD hết tiếng đóng; có 23 / 133 / 157 / 77 đoạn như vậy. Cắt cưỡng bức của quy tắc độ dài (`forced_cut` của Commit) là chuyện khác, không dùng.
- Không thử biến thể ngoài plan (ví dụ bỏ dấu ở từ ổn định cuối cho V1, θ khác cho V2).

## Checkpoint

- Test: `scripts/punct_survey/tests` chạy ×3 (`s026_pytest_1.log`, `_2`, `_3`): mỗi lượt **83 passed, 2 failed** (155 s). 21 test của `test_s026.py` đều qua. **2 test hỏng không thuộc S-026**: `test_punct_core.py::test_source_never_mentions_test_sets_outside_guards` và `test_s025.py::test_never_reads_v5test`; cả hai bắt cùng một dòng chữ trong `scripts/punct_survey/s025_tables.py` (dòng 26: chuỗi báo cáo nhắc `v5test-*` mà không có từ never/rejected/only). Nhiều khả năng dòng đó được sửa sau lần chạy test cuối của S-025 (S-025 khai 64 passed). Tôi **không sửa test hay mã S-025** (ngoài phạm vi, không nới test); Orchestrator quyết. Không có đường dẫn nào tới `v5test-*` bị mở.
- Phép cắn (trong `tests/test_s026.py`): V1 dấu hiện ở phần chưa ổn định (`v1_tail_marked`) → kiểm tra `tail_has_marks` đỏ; V2 áp quy tắc không kiểm θ (`v2_no_theta`) → bản đúng không chốt, bản cắn chốt; V4 chặn cả quy tắc lặng (`v4_block_silence`) → bản đúng còn `vadconf`, bản cắn mất. Không đọc `v5test-*` (test quét mã và 4 bộ có `dataset_id` bắt đầu `v5dev-`).
- Ghi trong: `scripts/punct_survey/s026_*.py`, `scripts/punct_survey/tests/test_s026.py`, `results/survey/s026_*`. Bộ nhớ đệm kết quả mô hình đặt ở thư mục tạm của phiên, không vào kho.
- Không sửa `engine/`, `bench/`, hợp đồng; không `git add/commit/push`, không `git worktree`, không `pip install` (dùng `scripts\survey\.venv`); không ghi đè log.
