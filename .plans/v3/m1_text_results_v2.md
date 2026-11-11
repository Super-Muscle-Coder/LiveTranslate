# M1-text mục A: mốc v2 (envit5) trên kịch bản đã chốt, số của người vận hành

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
