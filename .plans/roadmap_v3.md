# Lộ trình v3 — chất lượng dịch (vi↔en)

> Kế hoạch triển khai chi tiết theo đợt và làn: `.plans/v3/implementation_plan.md` (10/11).

Phiên bản 0.1 (nháp), 09/11/2026. Phạm vi và quyết định: `v3_scope.md` (D1–D13). Mốc mục tiêu 31/12/2026 (không phải hạn cứng); báo cáo thực tập cuối tháng 3/2027.

## Thứ tự

| Chặng | Việc | Layer / làn | Điều kiện bắt đầu | Thời lượng |
|---|---|---|---|---|
| 0 | Dọn: tải lại trang hiện bảng hội thoại; nhãn "Hiện câu gốc (một chiều)"; ghi chú đầu `scripts/survey/convert_ct2.py` | ui U-010 ∥ scripts S-011 (`lanes/wave35.toml`) | Chủ dự án duyệt plan | vài ngày |
| D | Kịch bản bộ phát triển (4 chủ đề) → chủ dự án sửa → thu âm (~15/11) | Chủ dự án; công cụ `.reviews/tools/v3_script_tool.py` | Kịch bản xong | tuần 1 |
| S1 | Đo baseline trên bộ phát triển; quy trình chấm; phân bổ lỗi ASR / tách đoạn / dịch | engine E-018 (`translate-text`) ∥ bench B-008 (đo văn bản) + phiên scripts cho công cụ so sánh | Hợp đồng 2.1.0 duyệt (`v3/contract_2_1_proposal.md`) | ~2 tuần |
| (khóa) | Đóng băng ngưỡng C2, tỉ lệ C3, ngưỡng tầng nâng cao | Orchestrator + chủ dự án | S1 xong | 1–2 ngày |
| S2–S4 | Cải tiến theo bằng chứng S1 (ngữ cảnh câu trước trong cùng làn trước; thử mô hình/gói nâng cao chỉ CPU; điều chỉnh tách đoạn) | theo S1 | Kết luận S1 | ~3 tuần |
| S5 | Chạy bộ kiểm tra (một lần) cùng D-1a 40% (O-4), v2 và v3 cùng lúc; chấm mù; báo cáo | bench + chủ dự án | Tập kiểm tra đã viết | ~1 tuần |
| dự phòng | | | | 1 tuần |

Số hiệu phiên (đã kiểm thư mục): ui 016, scripts 011 dùng ở chặng 0; engine kế tiếp 028 (cuối cùng là 027); bench kế tiếp theo `.plans/bench/` (B-008 theo ghi chép, cần kiểm lại khi viết plan). Có thể cần S-012 cho `dataset_tools` nếu thu âm theo lượt gặp vướng (hiện đã kiểm `load_script` chấp nhận).

## Ràng buộc

- Một phiên, một layer; hai làn song song cùng đợt khi tập ghi không giao nhau (`lanes.md`).
- Mọi thay đổi hợp đồng: báo chủ dự án trước khi chép vào `.contracts/`.
- Mọi mô hình hay công cụ mới: kiểm giấy phép riêng và chủ dự án duyệt (D-quy ước v3). Công cụ so sánh (Google Translate qua API chính thức hoặc dán tay ~100 câu; NLLB-200 chỉ trong bench) chỉ nhận chữ do chủ dự án viết; ghi công cụ, phiên bản, ngày.
- Phiên coding mặc định chạy cục bộ; đám mây chỉ khi chủ dự án báo trước.
- Ranh giới ASR / dịch: nếu S1 chỉ ra nhận dạng là nguyên nhân chính, báo chủ dự án quyết.

## Rủi ro đã biết

- Bản tham chiếu bộ phát triển do LLM soạn có thể làm điểm phát triển cao giả; mọi kết luận chọn cấu hình dựa vào tập con chủ dự án tự viết (`||*`) và bộ kiểm tra (`v3_scope` mục 4.5, chờ chủ dự án xác nhận).
- Một giọng, một micro: kết quả không nói được về giọng khác.
- D14 (chọn gói theo `min_tier` thấp nhất) khiến gói nâng cao không bao giờ được chọn: cần quyết định hợp đồng trước S3.
