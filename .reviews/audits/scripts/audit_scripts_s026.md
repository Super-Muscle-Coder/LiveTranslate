# Audit S-026 (mô phỏng 5 biến thể ghép câu), 23/11/2026

**Kết luận: PASS.** Số dùng được để chọn cấu hình cho E-029.

## Đã kiểm
- **Mốc gốc tái hiện S-024b y hệt** trên cả 4 bộ: cùng số lần chốt, cùng mẫu độ trễ.
- **Mốc gốc khớp engine thật** (S-025): F1 lệch ≤ 0,006; nhấp nháy theo định nghĩa bench lệch ≤ 0,035; cắt vụn mức thời gian lệch ≤ 0,0025. Mô phỏng tái hiện đúng cả hai cổng mà engine trượt (G6 en, G8), nên dùng được để chọn cách sửa hai cổng này.
- **Lưới 72 cấu hình**, biến thể áp như nhau cho mọi ngôn ngữ.
- **21 test mới**, có phép cắn, đều qua.

## Kết quả chính
- **V1 (dấu câu trong chữ tạm) làm nhấp nháy tệ hơn:** tăng +0,273, vì một nửa số dấu đã hiện (1873/3763) bị đổi hoặc mất trước khi câu chốt. Đề xuất V1 của Orchestrator ở audit S-025 bị **bác bằng số**. Bỏ V1.
- **Cấu hình chọn: V2 + V4 (M = 4).** Đạt cả 7 cổng mô phỏng được. Cấu hình xếp hạng 1 (thêm N = 30) **không chọn**, vì F1 vi giảm 0,07 và G1 chỉ còn cách ngưỡng 0,001.

| Chỉ số | Mốc khóa | V2 + V4 (M = 4) | Ngưỡng |
|---|---|---|---|
| F1 gộp vi+en+ru | 0,669 | 0,648 | ≥ 0,62 |
| F1 vi | 0,572 | 0,577 | ≥ 0,50 |
| Nói liền p50/p95, gộp | 2,07/5,60 s | 1,95/5,69 s | ≤ 2,6/6,5 s |
| Có lặng p50/p95, gộp | 0,86/3,92 s | 0,76/3,63 s | ≤ 1,2/4,5 s |
| Cắt vụn en | 0,0539 (trượt) | 0,0401 | ≤ 0,0448 |
| Nhấp nháy, mức tăng | +0,060 (trượt) | +0,019 | ≤ 0,05 |

- **Cái giá:** F1 gộp giảm 0,021, chủ yếu ở en (−0,03) và ru (−0,04). Đổi lại, hai cổng trượt được sửa và độ trễ có lặng giảm khoảng 100–300 ms.
- **Chưa sửa được nói liền chậm ở en và en-l2vi** (p50 3,4–3,9 s, p95 tới 7,1 s). Không biến thể nào chữa được; nguyên nhân là chữ tạm ổn định chậm ở ASR tiếng Anh. Ghi làm nợ, không thuộc A2.

## Lỗi của Orchestrator ở audit S-025
2 test bảo vệ `v5test` của `scripts/punct_survey` đang đỏ:
- `test_punct_core.py::test_source_never_mentions_test_sets_outside_guards`;
- `test_s025.py::test_never_reads_v5test`.

Nguyên nhân: S-025 sửa `s025_tables.py` 82 giây **sau** lần chạy test cuối. Bản sửa thêm chuỗi văn bản nhắc tới `v5test-*` vào báo cáo; không có bộ test nào bị mở. Tôi đã chấp nhận số "64 passed ×3" mà không chạy lại, nên lỗi lọt vào commit của S-025. **Sửa ở phiên scripts kế tiếp:** đổi chuỗi trong `s025_tables.py`, không nới test.

## Chưa kiểm
- G7, G9, G10, G11.
- V2 và V4 chưa chạy trên engine thật.
