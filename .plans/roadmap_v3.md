# Lộ trình v3 — chất lượng dịch (vi↔en): tổng quan

Bản 1.0 · 10/11/2026 (thay bản nháp 0.1 ngày 09/11; rút gọn theo rà soát độc lập 10/11). **Thứ tự đợt, phụ thuộc và trình tự khóa ngưỡng chỉ ở `.plans/v3/implementation_plan.md`**; tệp này chỉ là tổng quan một trang.

Phạm vi và quyết định: `v3_scope.md` (D1–D13). Cách chấm: `v3/eval_protocol.md`. Mốc mục tiêu 31/12/2026 (không phải hạn cứng); báo cáo thực tập cuối tháng 3/2027.

## Các chặng

| Chặng | Ý | Trạng thái 10/11 |
|---|---|---|
| 0 | Dọn nền nhỏ (ui U-010, scripts S-011) | xong 09/11 |
| Công cụ S1 | `engine translate-text`, `bench text-eval`, `bench text-score`, mốc NLLB (đợt 36-39) | xong 10/11 |
| D | Kịch bản bộ phát triển (chốt 10/11), thu âm 11-14/11 | đang làm |
| S1 | Đo nền v2: chữ đúng, cả chuỗi, công cụ so sánh; chấm mù; phân bổ lỗi | chờ gói sửa tài liệu và T0 |
| Khóa A / B | Khóa ngưỡng phần văn bản (sau K-text) và phần cả chuỗi (sau K-audio) | chưa |
| S2–S4 | Cải tiến theo bằng chứng: H1 ngữ cảnh, H4 beam, H2 gói nâng cao (chỉ khi đủ bốn cổng), H3 tách đoạn | chưa |
| T-set | Bộ kiểm tra do chủ dự án viết (xong 29/11), thu 30/11-01/12, kín | chưa |
| S5 | Đo cuối một lần, A/B mù, báo cáo | chưa |
| G | Đóng gói 3.0.0 | chưa |

## Ràng buộc

- Một phiên, một layer; hai làn song song khi tập ghi không giao nhau (`lanes.md`).
- Mọi thay đổi hợp đồng: báo chủ dự án trước khi chép vào `.contracts/`.
- Mọi mô hình hay công cụ mới: kiểm giấy phép riêng, chủ dự án duyệt (D12). Công cụ so sánh chỉ nhận chữ do kịch bản (D9); ghi công cụ, phiên bản, ngày.
- Phiên coding mặc định chạy cục bộ; đám mây chỉ khi chủ dự án báo trước.
- Nếu S1 chỉ ra nhận dạng là nguyên nhân chính: báo chủ dự án quyết (D13).

## Mục "chờ xác nhận" đã giải quyết

- `v3_scope` mục 4.5: duyệt 09/11; sửa 10/11 cho đúng dữ liệu (tham chiếu bộ phát triển do AI; `||*` là câu nguồn).
- D14 (gói nâng cao không bao giờ được chọn tự động): 10/11 chủ dự án chọn thiết kế bật tay, chỉ xây khi đủ bốn cổng (`implementation_plan` mục 2).
- S-012: dùng cho mốc NLLB (không phải `dataset_tools`); xong 10/11.

Rủi ro: xem `implementation_plan.md` mục 4.
