# M1-text mục A và C: mốc v2 (envit5) và NLLB trên kịch bản đã chốt, số của người vận hành

11/11/2026, Orchestrator v3. **Trạng thái: số do người vận hành chạy (lời khai), tôi đọc thẳng từ `text_score.json`; chưa phải số nền chính thức.** Theo `runbook_m1.md`, Orchestrator tự chạy lại một lần trên máy yên trước khi dùng làm số nền (CLAUDE.md mục 3 điều 5). Tôi không chạy lại được từ phiên này.

Máy: Intel Core i5-12450HX, 8 nhân vật lý / 12 luồng logic, RAM 32 GB, Windows 10.0.26300, Python 3.11.9, ctranslate2 4.8.3, sentencepiece 0.2.2; engine 0.1.0; gói `mt-envit5`; **giải mã greedy, `mt_threads` = 2**; chạy 11/11/2026 từ 09:24 (giờ ghi trong tên thư mục: 02:24 UTC). COMET: `Unbabel/wmt22-comet-da@2760a223…`. Không giới hạn nhân (không phải số giả lập).

| Chiều | Câu | chrF++ | COMET | Thuật ngữ đúng | translate_ms median / p95 (không câu đầu) |
|---|---|---|---|---|---|
| vi→en | 170 | 52,861 | 0,8439 | 12 / 27 | 94 / 188 (lần 1), 94 / 187, 94 / 172 |
| en→vi | 174 | 52,159 | 0,8738 | 18 / 37 | 109 / 203 (cả ba lần giống nhau) |

`owner_rewritten` (câu nguồn do chủ dự án viết lại): vi→en 36 câu, chrF++ 43,98, COMET 0,8279, thuật ngữ 4 / 9. en→vi: không có (0 câu nguồn tiếng Anh do chủ dự án viết; trường là `null`, đúng như dự kiến).

**Giải mã tất định:** điểm từng câu (chrF++, COMET, thuật ngữ) giống hệt nhau giữa ba lần mỗi chiều. Chỉ thời gian khác nhau, và rất ít.

**So với "số tạm" trên bản nháp kịch bản** (10/11): vi→en 54,4 / 0,845 / 13 trên 26; en→vi 52,2 / 0,874 / 17 trên 35. Số mới nằm cùng khoảng (kịch bản đã đổi 36 câu nguồn và ba thuật ngữ nên không so từng điểm được). Chỉ số thuật ngữ chỉ **báo cáo**, không quyết cổng (eval_protocol v1.1).

**Nhận xét sơ bộ (chưa kết luận):**
- Thời gian dịch trên máy này rất thấp (median ~0,1 giây, p95 ~0,2 giây), dưới ngưỡng `translate_recommended_max_ms = 300` với biên rộng. Đây là máy 8 nhân vật lý và `mt_threads` 2; **không đại diện máy tối thiểu** (CLAUDE.md mục 9). Ngưỡng tầng nâng cao ở Khóa A phải dựa trên máy 8 nhân 16 GB như đã chốt, không dựa số này.
- Thuật ngữ đúng chỉ ~44-49%: nhiều chỗ để H1/H2 cải thiện, nhưng đừng chọn biến thể chỉ vì con số này (eval_protocol).

**Chưa kiểm:** chạy lại trên máy yên bởi Orchestrator; so với hai hệ ngoài (NLLB, Google); chấm tay mù (Nghĩa, Tự nhiên khi nói), là cổng thật.


## Mục C: NLLB-200-distilled-600M chạy lại (so sánh, CC-BY-NC, không phát hành)

Chạy 11/11/2026 (09:38–09:44 giờ máy) bằng `scripts/baseline/nllb_baseline.py` (S-012) trên cùng `eval_sentences.jsonl`, CT2 int8, CPU, **2 luồng**, từng câu một, câu khởi động nguội bỏ đi. Cùng máy và cùng COMET như mục A. Thư viện: ctranslate2 4.8.3, transformers 5.20.2, torch 2.14.1+cpu. Mỗi cấu hình chạy **một lần** (điểm tất định; thời gian chưa lặp ba lần).

| Hệ (giải mã, 2 luồng) | Chiều | chrF++ | COMET | Thuật ngữ | translate_ms median / p95 |
|---|---|---|---|---|---|
| envit5 (greedy) | vi→en | 52,86 | 0,8439 | 12 / 27 | 94 / 188 |
| NLLB beam 1 | vi→en | 51,21 | 0,8234 | 12 / 27 | 297 / 547 |
| NLLB beam 4 | vi→en | 51,85 | 0,8271 | 12 / 27 | 422 / 859 |
| envit5 (greedy) | en→vi | 52,16 | 0,8738 | 18 / 37 | 109 / 203 |
| NLLB beam 1 | en→vi | 49,11 | 0,8542 | 13 / 37 | 343 / 703 |
| NLLB beam 4 | en→vi | 50,60 | 0,8686 | 16 / 37 | 422 / 859 |

Tập con 36 câu nguồn do chủ dự án viết (chỉ vi→en): envit5 43,98 / 0,8279 / 4 trên 9; NLLB beam 1 45,06 / 0,8241 / 6 trên 9; NLLB beam 4 45,40 / 0,8324 / 6 trên 9.

**Đọc sơ bộ (chưa phải kết luận; cổng thật là chấm tay mù):**
- Trên cả ba chỉ số tự động, envit5 đứng đầu cả hai chiều ở toàn bộ tập, và nhanh gấp khoảng 3-4 lần NLLB. Beam 4 cải thiện NLLB so với beam 1 (chrF++ +0,64 vi→en, +1,49 en→vi; COMET +0,004, +0,014) nhưng chậm thêm.
- Ở tập con 36 câu do chủ dự án viết, NLLB beam 4 nhỉnh hơn envit5 về COMET và thuật ngữ (6 trên 9 so với 4 trên 9). Chỉ 36 câu, chênh nhỏ: không đủ để rút kết luận; chỉ là lý do để chấm tay mù kỹ hơn nhóm này.
- NLLB beam 4 ở en→vi (COMET 0,8686) gần envit5 (0,8738): khoảng cách nhỏ hơn ở vi→en. Con số tự động chưa nói được ai nghe tự nhiên hơn.
- **Độ phân giải thời gian:** mọi giá trị `translate_ms` là bội gần đúng của 15,6 ms (độ phân giải đồng hồ Windows), nên median và p95 mang sai số cỡ ±16 ms; hai ô trùng nhau (422 và 859 của NLLB beam 4 hai chiều) là ngẫu nhiên, danh sách từng câu khác nhau. Áp dụng cho cả mục A.
- Thời gian NLLB beam 4 (p95 859 ms) vượt ngưỡng 500 ms của Bảng 7.2 nhưng NLLB chỉ để so sánh (CC-BY-NC), không phải ứng viên đóng gói.

**Còn lại của M1-text:** T3 (Google, dán tay) và chấm tay mù (~100 câu, có câu lặp ẩn); sau đó K-text và Khóa A.
