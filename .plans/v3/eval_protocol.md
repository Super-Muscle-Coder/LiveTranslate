# Quy trình đánh giá chất lượng dịch v3 (nháp)

09/11/2026. Bổ sung cho `v3_scope.md` mục 4. Ngưỡng số (C2, C3, tầng nâng cao) vẫn **chưa đặt**, khóa sau S1.

## 1. Ba mức đo (S1), để biết lỗi nằm ở đâu

| Mức | Đầu vào | Cho biết |
|---|---|---|
| A. Văn bản đúng → dịch | Câu nguồn viết sẵn, qua `translate-text` | Chất lượng khâu dịch thuần |
| B. Cả chuỗi | Âm thanh bộ phát triển qua engine (phát lại), lấy bản dịch cuối | Chất lượng người dùng thấy |
| C. Công cụ so sánh | Cùng câu nguồn mức A qua Google Translate (API chính thức hoặc dán tay ~100 câu) và NLLB-200 (chỉ trong bench) | Mốc tham chiếu; chỉ chữ do chủ dự án viết được gửi đi; ghi công cụ, phiên bản, ngày |

Phân bổ lỗi mỗi câu chấm tay: **ASR** (nghe sai), **tách đoạn** (VAD cắt giữa câu/ghép nhầm), **dịch** (nguồn đúng, bản dịch sai/gượng), hoặc không lỗi. Nếu ASR/tách đoạn là nguyên nhân chính: báo chủ dự án quyết, không tự mở rộng phạm vi.

## 2. Thang chấm tay (1–5, ba tiêu chí)

- **Nghĩa:** 5 đúng đủ; 4 sai nhẹ không đổi ý chính; 3 mất/thêm ý đáng kể; 2 sai ý chính; 1 vô nghĩa.
- **Tự nhiên:** 5 như người bản ngữ; 3 hiểu được nhưng gượng/từng-từ-một; 1 không thể đọc.
- **Thuật ngữ:** chỉ chấm câu có `terms`; 5 dùng đúng và nhất quán trong lượt, 1 sai hoặc bỏ.

Mẫu chấm baseline ~100 câu, chia đều hai hướng và bốn chủ đề, chọn bằng hạt giống cố định (ghi hạt giống). Chấm **mù với tham chiếu** trước, rồi mới xem tham chiếu để ghi chú. Bất đồng: ghi cả hai điểm và lý do; số đo tự động (COMET, chrF++) làm trọng tài phụ (D-quy định ở `v3_scope`).

## 3. Chống thiên lệch tham chiếu

Tham chiếu bộ phát triển do tôi soạn nháp nên có thể làm điểm phát triển cao hơn thật. Biện pháp: (1) xếp hạng cấu hình dựa thêm vào tập con `||*` do chủ dự án tự viết, ≥30 câu mỗi hướng; (2) chấm tay mù không dùng tham chiếu; (3) khẳng định cuối cùng chỉ dựa bộ kiểm tra chạy một lần (chờ chủ dự án xác nhận mục 4.5 `v3_scope`).

## 4. Chấm A/B cuối (S5)

Hai hệ (v2 và v3), thứ tự ngẫu nhiên và ẩn nhãn, toàn bộ bộ kiểm tra; chủ dự án chọn "tốt hơn / ngang / kém" mỗi câu, kèm lý do ngắn khi chọn. Tỉ lệ "ưu tiên v3" (C3) và hiệu C2 chỉ tính sau khi ngưỡng được khóa.

## 5. Ghi chép bắt buộc mỗi lần đo

CPU, số nhân, RAM, phiên bản thư viện, `engine_version`, `pack_ids`, nhãn máy; số đo giả lập ghi rõ là giả lập (quy ước 8). Số của agent là lời khai: Orchestrator chạy lại ≥3 lần trên Windows với `LT_PACKS_DIR` và `LT_MODELS_DIR`.
