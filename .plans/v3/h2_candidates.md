# Ứng viên gói dịch nâng cao (H2): giấy phép, cỡ, đường chạy

> **Trạng thái 13/11/2026: đã kết thúc.** Ứng viên đo ở S-013/S-015, không ai qua S1-S2; quyết định ở `core_decision.md`.

10/11/2026, Orchestrator v3. **Chưa có mô hình nào được duyệt.** Mỗi mô hình phải qua: (1) chủ dự án đọc văn bản giấy phép gốc ở đúng commit sẽ dùng và duyệt riêng; (2) chỉ sau đó mới tải (đợt 40, S-013) và đo. Thông tin dưới đây lấy từ trang mô hình và tin tức (tra ngày 10/11, chưa đọc văn bản giấy phép đầy đủ), nên chỉ là cơ sở để chọn ai đáng đọc kỹ.

Điều kiện chung (`implementation_plan.md` mục 2): giấy phép cho dùng thương mại, chạy được trên CPU, chuyển được sang CTranslate2 bằng công cụ của chính dự án (không dùng bản chuyển đổi của cá nhân, điều cấm 8), có vi↔en, RAM vừa 16 GB, thời gian dịch qua ngưỡng riêng của tầng nâng cao trên máy 8 nhân (Khóa A). Mức `minimum` (500 ms/câu) và `recommended` (300 ms) của gói nền **không** áp cho tầng này.

## Danh sách ngắn (đề xuất cho S-013, theo thứ tự)

| # | Mô hình | Giấy phép (theo trang mô hình) | Cỡ | Đường chạy | Nhận xét |
|---|---|---|---|---|---|
| 1 | **MADLAD-400-3B-MT** (`google/madlad400-3b-mt`) | Apache-2.0 | ~2,94 tỷ tham số, T5 mã hóa-giải mã; CT2 int8 khoảng 3 GB | **Cùng họ T5 như envit5** → công cụ chuyển CT2 và `build_pack` hiện có nhiều khả năng dùng lại; thẻ gốc ghi hỗ trợ tiếng Việt; chọn chiều bằng thẻ đích `<2vi>`, `<2en>` | Ứng viên phù hợp nhất về giấy phép và kỹ thuật. Rủi ro: chậm (gấp ~10 lần envit5 về cỡ) và RAM ~3-4 GB; đo trước khi kết luận. Phải tự chuyển từ kho Google, không dùng bản CT2 của bên thứ ba |
| 2 | **NiuTrans LMT-60-1.7B** (và 4B) | Apache-2.0 (thẻ HF) | 1,7B / 4B, giải mã đơn (nền Qwen3) | Mô hình ngôn ngữ giải mã đơn → **không** đi qua `Translator` của CTranslate2 như envit5; cần đường `Generator` hoặc runtime khác (đổi công nghệ chốt) | Có tiếng Việt trong 60 ngôn ngữ; kiến trúc khác nên chi phí tích hợp cao hơn #1. Chỉ đo nếu #1 không đạt hoặc để so |
| 3 | **Tencent Hy-MT2-1.8B** (và 7B, 30B-A3B) | **Mâu thuẫn:** thẻ HF gắn Apache-2.0 nhưng kho vẫn chứa `LICENSE.txt` kiểu "Tencent HY Community License"; bản trước (HY-MT1.5) theo giấy phép cộng đồng có điều khoản thông báo và ngưỡng người dùng | 1,8B (bản lượng tử ~440 MB), 7B, 30B-A3B | Giải mã đơn, như #2 | **Chưa duyệt được** khi chưa đọc cả hai văn bản và biết cái nào ràng buộc, kể cả điều khoản theo lãnh thổ nếu có. Chất lượng tuyên bố cao so cỡ |
| 4 | **TranslateGemma 4B / 12B** (Google) | Gemma Terms of Use (không phải giấy phép mã nguồn mở thông thường: cho dùng thương mại nhưng kèm chính sách sử dụng bị cấm và phải chuyển tiếp điều khoản) | 4B / 12B | Giải mã đơn; tải có cổng đồng ý trên Hugging Face theo từng người dùng | Khó phân phối gói theo kiểu nhập tệp (điều khoản phải chuyển tiếp, tải qua cổng). Xếp sau |

## Không dùng / không xét (và lý do)

- **NLLB-200**: CC-BY-NC, chỉ làm mốc so sánh (đã duyệt 10/11).
- **North Small Translate** (Cohere): thẻ ghi dùng phi thương mại.
- **VinAI Translate**: AGPL-3.0 (đã loại ở tài liệu 02).
- **M2M100 1.2B** (MIT): giấy phép sạch, chạy được trên CT2, nhưng đã cũ; không kỳ vọng vượt envit5 ở tiếng Việt. Chỉ xét nếu cần một mốc MIT.
- Bản chuyển đổi hay tinh chỉnh của cá nhân trên Hugging Face: điều cấm 8.

## Việc chủ dự án cần làm (một lần, trước đợt 40)

1. Chọn ứng viên đi đo (đề nghị: **chỉ #1 trước**; #2 nếu #1 không đạt hoặc muốn so; #3 chỉ sau khi giấy phép rõ).
2. Với mỗi ứng viên được chọn: đọc văn bản giấy phép gốc ở commit sẽ dùng và duyệt riêng (mẫu ghi chú như `nllb_license_note.md`; tôi soạn).
3. Quyết khi nào mở đợt 40: **sau Khóa A** (không phải trước), đúng `implementation_plan.md`.

## Cách đo (đợt 40, S-013, một mình, `scripts/survey`)

Tải ghim commit; chuyển CT2 int8 bằng công cụ của dự án; chạy trên `eval_sentences.jsonl` đã chốt, hai chiều, đúng khuôn thư mục lần chạy `text-eval` (như S-012) để `text-score` chấm; ghi **số luồng (2 và 8), RAM đỉnh, `translate_ms` p50/p95**; ghi cấu hình giải mã. Số thời gian trên máy 32 GB của chủ dự án là số giả lập cho máy 8 nhân 16 GB (quy ước 8) nếu giới hạn số nhân.

## Nguồn (tra 10/11/2026)

- MADLAD-400-3B-MT: https://huggingface.co/google/madlad400-3b-mt (thẻ ghi Apache-2.0, hỗ trợ `vi`)
- NiuTrans LMT: https://github.com/niutrans/LMT ; https://huggingface.co/NiuTrans/LMT-60-4B (thẻ `license: apache-2.0`, nền Qwen3, có Vietnamese)
- Tencent Hy-MT2: https://huggingface.co/tencent/Hy-MT2-7B (kho có `LICENSE.txt`), tin về nhãn giấy phép và lệch giữa các tệp: https://startupfortune.com/tencent-makes-hy-mt2-easier-for-startups-to-use-commercially/
- TranslateGemma: https://the-decoder.com/googles-new-open-translategemma-models-bring-translation-for-55-languages-to-laptops-and-phones/ (Gemma Terms of Use, chính sách sử dụng bị cấm)
- M2M100 1.2B: https://huggingface.co/facebook/m2m100_1.2B (MIT)
