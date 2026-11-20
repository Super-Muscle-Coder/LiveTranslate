# Lộ trình v3 — chất lượng dịch (vi↔en): tổng quan

Bản 1.1 · 13/11/2026 (cập nhật trạng thái; bản 1.0 ngày 10/11) (thay bản nháp 0.1 ngày 09/11; rút gọn theo rà soát độc lập 10/11). **Thứ tự đợt, phụ thuộc và trình tự khóa ngưỡng chỉ ở `.plans/v3/implementation_plan.md`**; tệp này chỉ là tổng quan một trang.

Phạm vi và quyết định: `v3_scope.md` (D1–D13). Cách chấm: `v3/eval_protocol.md`. Mốc mục tiêu 31/12/2026 (không phải hạn cứng); báo cáo thực tập cuối tháng 3/2027.

## Các chặng (trạng thái 13/11/2026)

| Chặng | Ý | Trạng thái |
|---|---|---|
| 0 | Dọn nền nhỏ (ui U-010, scripts S-011) | xong 09/11 |
| Công cụ S1 | `engine translate-text`, `bench text-eval`, `bench text-score`, mốc NLLB (đợt 36-39) | xong 10/11 |
| D | Kịch bản và thu âm bộ phát triển (4 chủ đề) | xong 11/11 |
| S1 | Đo nền v2 trên chữ đúng, chấm mù 1; M1-audio cả chuỗi | xong 11-12/11 |
| Khóa A / B | Ngưỡng phần văn bản / phần âm thanh | khóa 11/11 / 13/11 |
| S2–S4 | Sàng lọc lõi (S-013, S-015): giữ envit5; ngữ cảnh (S-014): bỏ; E-020 + glossary: giữ; chấm mù 2: không kém v2, A4 trượt | xong 12/11 |
| T-set | Bộ kiểm tra t5/t6, băm 13/11, thu âm tối 13/11 | xong (14/11) |
| S5 | Đo cuối một lần, chấm mù, báo cáo | xong 15/11 (`v3/s5_results.md`) |
| G | Đóng gói 3.0.0 | xong 15/11 (B-010, P-005; v3 đóng) |

## Ràng buộc

- Một phiên, một layer; hai làn song song khi tập ghi không giao nhau (`lanes.md`).
- Mọi thay đổi hợp đồng: báo chủ dự án trước khi chép vào `.contracts/`.
- Mọi mô hình hay công cụ mới: kiểm giấy phép riêng, chủ dự án duyệt (D12). Công cụ so sánh chỉ nhận chữ do kịch bản (D9); ghi công cụ, phiên bản, ngày.
- Phiên coding mặc định chạy cục bộ; đám mây chỉ khi chủ dự án báo trước.
- S1 chỉ ra nhận dạng tiếng Anh là nguyên nhân chính (M1-audio 12/11): chủ dự án quyết 13/11 (D13): không sửa trong v3, để v4.

## Mục "chờ xác nhận" đã giải quyết

- `v3_scope` mục 4.5: duyệt 09/11; sửa 10/11 cho đúng dữ liệu (tham chiếu bộ phát triển do AI; `||*` là câu nguồn).
- D14 (gói nâng cao không bao giờ được chọn tự động): 10/11 chủ dự án chọn thiết kế bật tay, chỉ xây khi đủ bốn cổng (`implementation_plan` mục 2).
- S-012: dùng cho mốc NLLB (không phải `dataset_tools`); xong 10/11.

Rủi ro: xem `implementation_plan.md` mục 4.
