# Live Translate v3 — Phạm vi và tiêu chí sơ bộ

Ngày 09/11/2026 · Orchestrator (phiên đóng) cùng chủ dự án · Trạng thái: **sơ bộ**, Orchestrator kế nhiệm rà lại trước khi mở phiên đầu. Chưa bàn cách làm.

## 1. Quyết định đã chốt (09/11)

| # | Quyết định |
|---|---|
| D1 | v3 chỉ một trục: **chất lượng dịch**. Thêm ngôn ngữ/làn là v4. Mỗi phiên bản xây trên phần đã chắc của phiên bản trước, không dồn việc. |
| D2 | "Chất lượng" gồm: đúng nghĩa, tự nhiên, thuật ngữ nhất quán, câu không bị cắt vụn/lệch. **Thêm thử nghiệm dịch theo ngữ cảnh** (câu trước ảnh hưởng câu sau). |
| D3 | Không đặt ngân sách tài nguyên; chấp nhận **nới cấu hình** để chọn công nghệ thoải mái, đổi lại phạm vi máy chạy mượt thu hẹp. (Ranh giới chính xác: xem mục 6, mở.) |
| D4 | Chủ dự án và Orchestrator **cùng chấm**: chủ dự án viết một kịch bản hội thoại dài theo chủ đề, dùng "sao chép tất cả" của ứng dụng rồi dán biên bản để chấm chung. |
| D5 | Có **chặng 0 dọn nền** nhỏ (≤ 3 việc), không tính vào tiêu chí hoàn thành. |

## 2. Việc cần làm (scope)

- **S1 — Đo nền v2.** Đo O-4 (bộ kiểm 40%, dùng một lần) và đo chất lượng dịch của v2 trên bộ đánh giá mới. Không cải tiến trước khi có số nền.
- **S2 — Bộ đánh giá dịch.** Câu nguồn + bản dịch tham chiếu, nhiều chủ đề và văn phong; tách **phần phát triển** (dùng lặp lại) và **phần kiểm tra** (dùng một lần, chủ đề khác). Đánh giá dịch trên **văn bản** (loại nhiễu nhận dạng) và trên **đường đầy đủ** (lời nói → phụ đề).
- **S3 — Cải thiện dịch vi↔en.** Gồm: mô hình/cỡ mô hình, tiền-/hậu-xử lý, cách cắt câu, từ điển thuật ngữ (`glossary_enabled` đã có), **thử nghiệm ngữ cảnh**. Mỗi biến thể đo trên phần phát triển, giữ biến thể thắng.
- **S4 — Không thụt lùi.** Giữ nguyên hợp đồng 2.0.0 trừ khi Orchestrator mở lại Điều khoản và chủ dự án đồng ý; độ trễ, ổn định, offline, quyền riêng tư (không ghi chữ ra đĩa) không tệ hơn ngưỡng đã đặt.
- **S5 — Giao v3.** Dựng bộ cài, smoke, ITM thử.

**Ngoài phạm vi v3:** thêm ngôn ngữ/đổi `max_lanes` (v4); đám mây; tự nhận ngôn ngữ; ký số; di động/macOS/Linux; thu âm thanh hệ thống.

## 3. Tiêu chí hoàn thành (sơ bộ)

Ngưỡng số **đặt sau S1 và trước khi thử cải tiến**, ghi vào tài liệu và không nới về sau.

| # | Tiêu chí |
|---|---|
| C1 | Có số nền v2 trên bộ đánh giá (chỉ số tự động trên văn bản + chấm tay). |
| C2 | Bản v3 cải thiện chất lượng dịch so với nền, vượt ngưỡng đặt trước trên **phần kiểm tra dùng một lần**. |
| C3 | Chấm mù A/B (v2 vs v3) trên kịch bản hội thoại dài: v3 được ưa hơn ở tỷ lệ đặt trước, chủ dự án và Orchestrator chấm độc lập rồi đối chiếu. |
| C4 | Có kết luận rõ về dịch theo ngữ cảnh: dùng hoặc bỏ, kèm số đo. |
| C5 | Không thụt lùi: độ trễ phụ đề, ổn định (G0/G1 kiểu kiểm), RAM, offline, không ghi chữ ra đĩa. |
| C6 | Bộ kiểm thử xanh trên Windows với gói thật; smoke cài đặt đạt. |
| C7 | ITM dùng bản v3 và xác nhận cảm nhận chất lượng (phản hồi ghi lại). |

## 4. Giao thức chấm chung (đề nghị)

1. Chủ dự án viết kịch bản dài theo chủ đề; dùng **nhiều chủ đề/văn phong**, chia phần phát triển và phần kiểm tra (chủ đề kiểm tra không lộ khi tinh chỉnh).
2. Chạy v2 và v3 trên cùng âm thanh; xuất biên bản bằng "sao chép tất cả".
3. **Mù:** trộn thứ tự A/B, che nhãn phiên bản; chấm từng câu theo thang đặt trước (đúng nghĩa, tự nhiên, thuật ngữ).
4. Chấm độc lập rồi đối chiếu bất đồng. Lưu ý thiên lệch: người xây dựng dễ chấm cao; Orchestrator cũng không trung lập, nên chỉ số tự động trên văn bản là đối trọng.
5. Một giọng nói chỉ cho kết luận chắc về giọng đó; đánh giá dịch trên văn bản bù phần này.

## 5. Chặng 0 — dọn nền (≤ 3 việc)

1. Nạp lại trang sau khi hội thoại kết thúc đang hiện bảng kiểu Một chiều → hiện đúng khung hội thoại.
2. Nhãn "Hiện câu gốc" chỉ áp dụng Một chiều → làm rõ nhãn/áp dụng đúng.
3. Câu ngắn dịch giống nguồn ("Bye, yeah") / câu "giảm" ở im 1500 ms → điều tra, chỉ sửa nếu nguyên nhân rõ.

## 6. Cấu hình máy — đã chốt nguyên tắc (09/11)

"Nới nhưng trong tầm kiểm soát, không phá thứ gì":

- **Tầng nền (bắt buộc, như v2):** 4-6 nhân, 8-16 GB RAM, chỉ CPU, offline. v3 phải chạy được ở tầng này; mặc định không đổi.
- **Tầng nâng cao (tùy chọn):** gói dịch lớn hơn, người dùng tự chọn; chỉ CPU; gợi ý khởi điểm ≥ 8 nhân, 16 GB. Con số chốt **sau S1**. Là dữ liệu gói (quy ước 5), không nhánh mã riêng.
- **GPU: ngoài phạm vi v3** (điều cấm 6 giữ nguyên); chỉ xét lại ở v4+ nếu đo cho thấy CPU không đủ.
- **Cổng cho mỗi mô hình lớn:** giấy phép (điều cấm 5, 8); độ trễ phụ đề không tệ hơn ngưỡng đặt trước; RAM đỉnh còn dư trên máy 16 GB; chất lượng tăng vượt ngưỡng trên phần phát triển. Không thắng rõ thì không nới.
- `CLAUDE.md` mục 1 chỉ bổ sung tầng nâng cao (Orchestrator kế nhiệm đề xuất khi chốt số), không gỡ điều cấm.
- Mô hình lớn làm bộ cài phình: quyết cách phân phối (gói nâng cao tách khỏi bộ cài) khi chốt mô hình.
