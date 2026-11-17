# Khóa B0 — cổng quyết định thêm tiếng Nga (khóa trước S-018)

Soạn: Orchestrator, 17/11/2026 · Bản 1.0 · Khóa **trước khi đo** (S-018). Căn cứ: `.plans/v4_scope.md` mục 4, khảo sát `.plans/v4/research/asr_ru_survey_v4.md`. Không có người đọc tiếng Nga: mọi số là **tự động, sơ bộ**; nhãn kết luận "đánh giá tự động, sơ bộ; chưa người bản ngữ kiểm".

## Ngưỡng (trên ứng viên tốt nhất của từng khâu; máy chuẩn i5-12450HX, CPU, `num_threads` như engine)
| # | Khâu | Chỉ số | "Làm" khi |
|---|---|---|---|
| G1 | ASR ru | WER FLEURS ru test (tập con 300 câu, hạt `20261117`), chuẩn hóa ru (chữ thường, ё→е, bỏ dấu câu) | ≤ 12 % |
| G2 | ASR ru | WER Golos (tập con 300 câu, nếu giấy phép cho phép; không thì bỏ G2, ghi rõ) | ≤ 15 % |
| G3 | ASR ru | giải mã một đoạn, p95, `num_threads 1` | ≤ 1,0 s |
| G4 | Dịch en→ru, ru→en | chrF++ FLORES-200 devtest (1012 câu) | ≥ 50 cả hai chiều |
| G5 | Dịch vi→ru, ru→vi | chrF++ FLORES-200 devtest, tốt hơn giữa thẳng và qua tiếng Anh | ≥ 40 cả hai chiều |
| G6 | Dấu câu | ru→en chrF++ khi nguồn là bản bỏ dấu, chữ thường (giả lập ASR không dấu) | giảm không quá 5 điểm so với nguồn có dấu, **hoặc** ứng viên ASR có dấu câu sẵn đạt G1 |
| G7 | RAM | một tiến trình nạp cùng lúc VAD + ASR vi + ASR en + ASR ru + mọi mô hình dịch cần cho 6 chiều | đỉnh ≤ 6 GB working set |
| G8 | Giấy phép | mọi thành phần có văn bản giấy phép gốc và nguồn ghi lại | có đủ |

## Kết luận
- **Làm:** đạt G1, G3, G4, G5, G7, G8, và G6; G2 đạt hoặc bị bỏ có lý do.
- **Cân nhắc:** chỉ trượt một ngưỡng chất lượng (G1, G2, G4, G5, G6) và trượt không quá 20 % giá trị ngưỡng; chủ dự án quyết.
- **Không làm:** còn lại, hoặc trượt G3, G7, G8.
- Không đổi ngưỡng sau khi thấy số. Chủ dự án có thể sửa bảng này **trước khi mở S-018**.
