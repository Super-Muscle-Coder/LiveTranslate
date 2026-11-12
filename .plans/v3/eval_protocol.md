# Quy trình đánh giá chất lượng dịch v3

09/11/2026, sửa 10/11/2026 (bản 1.1, sau rà soát độc lập). Bổ sung cho `v3_scope.md` mục 4. Ngưỡng số **chưa đặt**; trình tự khóa (Khóa A phần văn bản, Khóa B phần cả chuỗi) ở `implementation_plan.md` mục 1b, giá trị ở `thresholds.md`.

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
- **Hợp ngữ cảnh và mức trang trọng:** (mới) câu có hợp tình huống, xưng hô và quan hệ giữa hai người không (anh/chị/em/mình, giọng dịch vụ hay giọng bạn bè), và có nối đúng với câu trước (đại từ, tỉnh lược) không. 5 hợp hẳn; 3 đúng nhưng trung tính/lạc giọng; 1 sai xưng hô hoặc sai quan hệ gây hiểu lầm. Chấm theo chính câu nguồn của dòng đó, không dùng lượt trước (sửa 12/11: hệ thống dịch từng câu riêng lẻ, phiếu mù xáo trộn câu; xem `core_decision.md`).
- **Thuật ngữ:** chỉ chấm câu có `terms`; 5 dùng đúng và nhất quán trong lượt, 1 sai hoặc bỏ.

Điểm mức cả câu là bốn số riêng, không cộng gộp thành một điểm. **Cổng chỉ gồm Nghĩa và Tự nhiên khi nói** (10/11); Hợp ngữ cảnh, Thuật ngữ, COMET, chrF++ chỉ báo cáo.

Mẫu chấm baseline ~100 câu, chia đều hai hướng và bốn chủ đề, chọn bằng hạt giống cố định (ghi hạt giống). Chấm **mù với tham chiếu** trước, rồi mới xem tham chiếu để ghi chú.

**Người chấm (D4, sửa 10/11):** chủ dự án và Orchestrator chấm độc lập trên cùng phiếu. Điểm chủ dự án tính vào cổng; điểm Orchestrator báo cáo riêng (`v3_blind_sheet.py compare`), các câu lệch ≥ 2 điểm ghi cả hai điểm kèm lý do. Phiếu trộn ~10% câu lặp ẩn (`--repeat-percent 10`); `decode` báo độ nhất quán của từng người chấm. Cột tùy chọn `doan_he`: người chấm ghi hệ mình đoán (nếu đoán được); `decode` báo bảng đoán–thật để biết phiếu có thật sự mù.

## 2b. Giới hạn đã biết và việc dời sang v4 (chủ dự án duyệt 10/11)

- COMET và chrF++ chỉ là bộ lọc tự động rẻ; quyết định dựa trên chấm tay mù và A/B (C1, C3). Bản dịch tham chiếu phải theo lối nói tự nhiên, nếu không COMET phạt bản dịch tự nhiên hơn: điều này áp cho tham chiếu bộ kiểm tra do chủ dự án viết; tham chiếu bộ phát triển do AI soạn (mục 3).
- Nhiều nhóm tình huống hơn (khiếu nại khách hàng, gọi món, phỏng vấn, cha mẹ–con, hỏi đường...): có thể thêm 4–6 nhóm **chỉ có văn bản**, không thu âm, chỉ chạy `bench text-eval`; không bắt buộc. Nhóm y tế và khẩn cấp: không dùng làm mục tiêu chất lượng; báo cáo cuối ghi sản phẩm không dành cho hai tình huống đó. Đây là dữ liệu thử, không phải chế độ trong mã (điều cấm 13).
- **Dời v4:** 20–30 nhóm có thu âm nhiều giọng; dịch theo xưng hô và quan hệ (cần mô hình lớn hơn và thông tin quan hệ mà hệ thống không có); v3 chỉ thử ngữ cảnh câu trước (D2, C4) và gói nâng cao (H2) với kỳ vọng thấp.

## 3. Chống thiên lệch tham chiếu (viết lại 10/11 theo dữ liệu thật)

Bộ phát triển: câu nguồn do Orchestrator nháp, chủ dự án viết lại **36 câu nguồn tiếng Việt** (`||*`, chủ đề 1-2); **mọi bản dịch tham chiếu do AI soạn**, kể cả câu `||*`. Trường hợp đồng `owner_reference` nghĩa là *câu nguồn* do chủ dự án viết (hợp đồng làm rõ 10/11). Hệ quả:

1. Tập con `owner_rewritten` (báo cáo gọi là **owner-source**) chỉ kiểm **thiên lệch phong cách câu nguồn**: hệ dịch có làm tốt trên câu nguồn người thật viết như trên câu AI nháp không. Nó **không** kiểm thiên lệch tham chiếu và **không có** ở hướng en→vi.
2. Chống thiên lệch tham chiếu thực sự dựa vào: (a) chấm tay mù không xem tham chiếu là **tín hiệu chính**; COMET/chrF++ là phụ; (b) bộ kiểm tra do chủ dự án viết toàn bộ (cả tham chiếu), chạy một lần ở cuối, là bằng chứng duy nhất không do AI chi phối.
3. **Quy tắc chọn:** trên bộ phát triển, không chọn biến thể chỉ vì COMET/chrF++ cao hơn; chênh lệch chỉ số tự động phải đi **cùng chiều** chấm mù. Lý do: biến thể có văn phong gần mô hình đã soạn tham chiếu sẽ được cộng điểm giả.
4. Bộ kiểm tra hướng vi→en có tham chiếu tiếng Anh do người không bản ngữ viết: ở hướng này **C3 quyết định, C2 chỉ báo cáo**; hướng en→vi **C2 và C3 cùng quyết định** (chủ dự án duyệt 10/11, ghi trước khi viết bộ kiểm tra).

## 4. Chấm A/B cuối (S5)

Hai hệ (v2 và v3), thứ tự ngẫu nhiên và ẩn nhãn, toàn bộ bộ kiểm tra; người chấm chọn "tốt hơn / ngang / kém" mỗi câu, kèm lý do ngắn khi chọn. Tỉ lệ "ưu tiên v3" (C3) và hiệu C2 chỉ tính sau khi ngưỡng được khóa.

Phép kiểm (chủ dự án duyệt 10/11; mức cụ thể chọn ở Khóa A, trước khi có số):
- C3: **sign test một phía**, bỏ câu ngang, mức ý nghĩa chọn trước. **Tự nhiên khi nói** gộp hai hướng (cỡ mẫu: ~100 câu mỗi hướng, bỏ ngang còn khoảng 120 câu gộp), kèm điều kiện không hướng nào tệ hơn rõ rệt khi xét riêng. **Nghĩa** xét từng hướng như điều kiện "không kém" (biên đề xuất ở Khóa A).
- C2: hiệu tính theo **cặp câu** (cùng câu, v3 trừ v2), vai trò theo hướng như mục 3.4.

## 5. Ghi chép bắt buộc mỗi lần đo

CPU, số nhân, RAM, phiên bản thư viện, `engine_version`, `pack_ids`, nhãn máy; số đo giả lập ghi rõ là giả lập (quy ước 8). Số của agent là lời khai: Orchestrator chạy lại ≥3 lần trên Windows với `LT_PACKS_DIR` và `LT_MODELS_DIR`.

## 6. Quy tắc chung cho mọi bảng so (10/11)

- Ghi **cấu hình giải mã** của từng hệ (greedy / beam N, số luồng); không kết luận "mô hình A tốt hơn B" khi khác cả mô hình lẫn cách giải mã.
- Tối đa **3 biến thể mỗi hướng** cải tiến; chỉ dùng cổng nhị phân đã khóa (chống quá khớp bộ phát triển).
- Số đo trước 10/11 trên bản nháp kịch bản (đợt 38, S-012) là **số tạm**, không dùng làm số nền; số nền S1 đo lại trên kịch bản đã chốt và băm (T0).
