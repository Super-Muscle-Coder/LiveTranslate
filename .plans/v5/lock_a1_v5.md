# Khóa A1 (v5): cổng chọn mô hình khôi phục dấu câu và tách câu theo nghĩa. Khóa trước khi đo S-022

Soạn: Orchestrator, 21/11/2026. Căn cứ: số nền A0 trong `.reviews/audits/bench/audit_bench_b015v3.md` và quyết định của chủ dự án ngày 21/11 (ưu tiên tách câu theo nghĩa).

## Cách đo (ngoại tuyến, mức chữ)

S-022 đo theo các bước sau:
1. Lấy chữ đã chốt (`final_emitted.text`) của các lượt B-015 trên **4 bộ dev `-v3`**.
2. Nối chữ theo từng đoạn, bỏ hết dấu câu và chữ hoa.
3. Cho mô hình đặt lại dấu câu.
4. Tách câu tại `.`, `?`, `!`.
5. So với ranh giới câu gốc bằng cách gióng hàng từ (vị trí từ, không theo thời gian).

Số nền để so là **chính cách đo này áp lên chữ engine đã ngắt**: lấy ranh giới tại chỗ engine chốt câu.

Không dùng bộ `v5test-*`.

## Ngưỡng

Áp trên ứng viên tốt nhất, CPU, `num_threads` 1.

| # | Chỉ số | Đạt khi |
|---|---|---|
| P1 | F1 ranh giới câu mức chữ, gộp vi + en + ru | ≥ số nền + 0,25, **và** mỗi ngôn ngữ ≥ số nền của chính nó + 0,15 |
| P2 | F1 ranh giới mức chữ tại các chỗ nối có lặng 150–350 ms (en-l2vi, en, ru) | ≥ 0,50 (số nền mức thời gian là 0,08–0,23) |
| P3 | F1 dấu `.` (vi, en, ru; đáp án FLEURS) | ≥ 0,60 |
| P4 | F1 dấu `,` (vi, ru) | ≥ 0,40 |
| P5 | Thời gian chạy mô hình cho một cửa sổ 64 từ, p95, `num_threads` 1 | ≤ 150 ms |
| P6 | RAM thêm khi nạp mô hình | ≤ 800 MB |
| P7 | Kích thước mô hình đã nén (zip) | ≤ 450 MB, để bộ cài có tiếng Đức vẫn ≤ 2,5 GB |
| P8 | Giấy phép và chạy được | Văn bản giấy phép đã lưu, dùng được phi thương mại. Chạy bằng thư viện **không phải PyTorch**: sherpa-onnx, CTranslate2 hoặc onnxruntime. Nếu cần thư viện mới trong engine thì ghi rõ tên, phiên bản, kích thước; chủ dự án duyệt riêng ở A2 |
| P9 | Có hỗ trợ tiếng Đức (thông tin thêm, không chặn) | ghi có/không và F1 `.` trên FLEURS de |

## Kết luận

- **Chọn:** đạt P1 đến P8.
- **Cân nhắc:** chỉ trượt một trong P1, P3, P4, và trượt không quá 20 % so với ngưỡng. Chủ dự án quyết.
- **Không chọn:** mọi trường hợp còn lại. Riêng P5, P6, P7, P8 thì trượt là loại thẳng.
- Không đổi ngưỡng sau khi thấy số.
- Đạt cổng này chỉ là **chọn mô hình**. Cổng mức thời gian, chạy trên engine thật (A2), sẽ khóa riêng sau, khi đã có thiết kế tích hợp.
