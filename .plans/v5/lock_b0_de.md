# Khóa B0-de: cổng quyết định thêm tiếng Đức (khóa trước S-021)

Soạn: Orchestrator, 20/11/2026 · Bản 1.0 · Khóa **trước khi đo**.
Căn cứ: `.plans/v5_scope.md` mục 4; mẫu `.plans/v4/lock_b0.md` (tiếng Nga).
Không có người đọc tiếng Đức, nên mọi số đều là **tự động, sơ bộ**.

## Ngưỡng

Áp trên ứng viên tốt nhất của từng khâu. Máy chuẩn i5-12450HX, CPU, `num_threads` như engine.

| # | Khâu | Chỉ số | "Làm" khi |
|---|---|---|---|
| G1 | ASR de | WER trên FLEURS `de_de` phần test, tập con 300 câu (hạt `20261120`). Chuẩn hóa de: NFC, chữ thường, bỏ dấu câu; ß và umlaut giữ nguyên | ≤ 12 % |
| G3 | ASR de | Giải mã một đoạn, p95, `num_threads 1` | ≤ 1,0 s |
| G4 | Dịch en→de, de→en | chrF++ trên FLORES-200 devtest (1012 câu) | ≥ 50 cả hai chiều |
| G5 | Dịch vi→de, de→vi | chrF++ trên FLORES-200 devtest; lấy đường tốt hơn giữa dịch thẳng (nếu có mô hình) và qua tiếng Anh | ≥ 40 cả hai chiều |
| G6 | Dấu câu | chrF++ của de→en khi nguồn đã bỏ dấu câu và viết thường | Giảm ≤ 5 điểm so với nguồn có dấu, **hoặc** ASR de tự sinh dấu câu và đạt G1 |
| G7 | RAM | Một tiến trình nạp trường hợp **3 làn nặng nhất có tiếng Đức** (VAD, 3 ASR, mọi mô hình dịch cho 6 chiều của 3 ngôn ngữ đó) | Đỉnh ≤ 6 GB working set |
| G8 | Giấy phép | Mọi thành phần có văn bản giấy phép gốc và nguồn được ghi lại | Có đủ |
| G9 | Kích thước | Tổng các zip gói tiếng Đức ước tính (ASR de + dịch en↔de, nén) | ≤ 850 MB. Bộ cài hiện 1,63 GB, ngưỡng 2,5 GB |

## Kết luận

- **Làm:** đạt cả 8 ngưỡng G1, G3, G4, G5, G6, G7, G8, G9.
- **Cân nhắc:** chỉ trượt một ngưỡng chất lượng (G1, G4, G5 hoặc G6), và trượt không quá 20 % giá trị ngưỡng. Chủ dự án quyết.
- **Không làm:** mọi trường hợp còn lại, hoặc trượt G3, G7, G8, G9.
- Không đổi ngưỡng sau khi đã thấy số. Chủ dự án có thể sửa bảng này **trước khi mở S-021**.
