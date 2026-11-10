# Quy trình đánh giá chất lượng dịch v3 (nháp)

09/11/2026. Bổ sung cho `v3_scope.md` mục 4. Ngưỡng số (C2, C3, tầng nâng cao) vẫn **chưa đặt**, khóa sau S1.

## 1. Ba mức đo (S1), để biết lỗi nằm ở đâu

| Mức | Đầu vào | Cho biết |
|---|---|---|
| A. Văn bản đúng → dịch | Câu nguồn viết sẵn, qua `translate-text` | Chất lượng khâu dịch thuần |
| B. Cả chuỗi | Âm thanh bộ phát triển qua engine (phát lại), lấy bản dịch cuối | Chất lượng người dùng thấy |
| C. Công cụ so sánh | Cùng câu nguồn mức A qua Google Translate (API chính thức hoặc dán tay ~100 câu) và NLLB-200 (chỉ trong bench) | Mốc tham chiếu; chỉ chữ do chủ dự án viết được gửi đi; ghi công cụ, phiên bản, ngày |

Phân bổ lỗi mỗi câu chấm tay: **ASR** (nghe sai), **tách đoạn** (VAD cắt giữa câu/ghép nhầm), **dịch** (nguồn đúng, bản dịch sai/gượng), hoặc không lỗi. Nếu ASR/tách đoạn là nguyên nhân chính: báo chủ dự án quyết, không tự mở rộng phạm vi.

## 2. Thang chấm tay (1–5, bốn tiêu chí; chủ dự án duyệt 10/11)

- **Nghĩa:** 5 đúng đủ; 4 sai nhẹ không đổi ý chính; 3 mất/thêm ý đáng kể; 2 sai ý chính; 1 vô nghĩa.
- **Tự nhiên khi nói:** (gộp "tự nhiên" và "dễ đọc" của phụ đề) 5 như người bản ngữ nói thật; 3 hiểu được nhưng gượng, giọng sách vở hoặc từng-từ-một; 1 không thể đọc. Ví dụ: "Hãy để tôi kiểm tra điều đó cho bạn" ≈ 3; "Để tôi kiểm tra giúp anh/chị nhé" = 5.
- **Hợp ngữ cảnh và mức trang trọng:** (mới) câu có hợp tình huống, xưng hô và quan hệ giữa hai người không (anh/chị/em/mình, giọng dịch vụ hay giọng bạn bè), và có nối đúng với câu trước (đại từ, tỉnh lược) không. 5 hợp hẳn; 3 đúng nhưng trung tính/lạc giọng; 1 sai xưng hô hoặc sai quan hệ gây hiểu lầm. Chấm theo ngữ cảnh đã biết từ chủ đề và lượt trước, không đoán thêm.
- **Thuật ngữ:** chỉ chấm câu có `terms`; 5 dùng đúng và nhất quán trong lượt, 1 sai hoặc bỏ.

Điểm mức cả câu là bốn số riêng, không cộng gộp thành một điểm. Câu đạt 4 về nghĩa nhưng 5 về giao tiếp thực tế vẫn là câu tốt; ngưỡng C2/C3 sẽ chốt trên từng tiêu chí sau S1, không trên tổng.

Mẫu chấm baseline ~100 câu, chia đều hai hướng và bốn chủ đề, chọn bằng hạt giống cố định (ghi hạt giống). Chấm **mù với tham chiếu** trước, rồi mới xem tham chiếu để ghi chú. Bất đồng: ghi cả hai điểm và lý do; số đo tự động (COMET, chrF++) làm trọng tài phụ (D-quy định ở `v3_scope`).

## 2b. Giới hạn đã biết và việc dời sang v4 (chủ dự án duyệt 10/11)

- COMET và chrF++ chỉ là bộ lọc tự động rẻ; quyết định dựa trên chấm tay mù và A/B (C1, C3). Bản dịch tham chiếu phải theo lối nói tự nhiên, nếu không COMET phạt bản dịch tự nhiên hơn: chủ dự án viết các câu `||*` như người Việt thật sẽ nói.
- Nhiều nhóm tình huống hơn (khiếu nại khách hàng, gọi món, phỏng vấn, cha mẹ–con, hỏi đường...): có thể thêm 4–6 nhóm **chỉ có văn bản**, không thu âm, chỉ chạy `bench text-eval`; không bắt buộc. Nhóm y tế và khẩn cấp: không dùng làm mục tiêu chất lượng; báo cáo cuối ghi sản phẩm không dành cho hai tình huống đó. Đây là dữ liệu thử, không phải chế độ trong mã (điều cấm 13).
- **Dời v4:** 20–30 nhóm có thu âm nhiều giọng; dịch theo xưng hô và quan hệ (cần mô hình lớn hơn và thông tin quan hệ mà hệ thống không có); v3 chỉ thử ngữ cảnh câu trước (D2, C4) và gói nâng cao (H2) với kỳ vọng thấp.

## 3. Chống thiên lệch tham chiếu

Tham chiếu bộ phát triển do tôi soạn nháp nên có thể làm điểm phát triển cao hơn thật. Biện pháp: (1) xếp hạng cấu hình dựa thêm vào tập con `||*` do chủ dự án tự viết, ≥30 câu mỗi hướng; (2) chấm tay mù không dùng tham chiếu; (3) khẳng định cuối cùng chỉ dựa bộ kiểm tra chạy một lần (chờ chủ dự án xác nhận mục 4.5 `v3_scope`).

## 4. Chấm A/B cuối (S5)

Hai hệ (v2 và v3), thứ tự ngẫu nhiên và ẩn nhãn, toàn bộ bộ kiểm tra; chủ dự án chọn "tốt hơn / ngang / kém" mỗi câu, kèm lý do ngắn khi chọn. Tỉ lệ "ưu tiên v3" (C3) và hiệu C2 chỉ tính sau khi ngưỡng được khóa.

## 5. Ghi chép bắt buộc mỗi lần đo

CPU, số nhân, RAM, phiên bản thư viện, `engine_version`, `pack_ids`, nhãn máy; số đo giả lập ghi rõ là giả lập (quy ước 8). Số của agent là lời khai: Orchestrator chạy lại ≥3 lần trên Windows với `LT_PACKS_DIR` và `LT_MODELS_DIR`.
