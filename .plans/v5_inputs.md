# Đầu vào v5 (ghi trong lúc đóng v4)

Ghi: Orchestrator, 18/11/2026, theo lời chủ dự án. Chưa phải phạm vi; phạm vi v5 soạn khi đóng v4.

## Ý của chủ dự án (18/11)
1. **LLM nhẹ hậu xử lý bản dịch** — chỉ triển khai khi mô hình lõi chạy CPU đã tới giới hạn và gia cố xung quanh không còn hiệu quả rõ ràng (cần bằng chứng "chạm trần" trước).
2. **Nhận dạng, tách ý và chốt câu tốt hơn** — câu dài nói liền, không có quãng nghỉ rõ, ra một câu phụ đề không ngắt ý, không dấu câu ngăn cách. Liên quan: khôi phục dấu câu (tiếng Việt, tiếng Nga không có dấu câu từ mô hình), tách câu theo ngữ nghĩa thay vì chỉ theo im lặng VAD, nhận dạng streaming (E4, ghi ở v4: đường duy nhất tới mức chốt câu dài hạn của tiếng Anh).
3. **Ngôn ngữ thứ tư: tiếng Đức** — cần `max_lanes` 4 (hợp đồng), gói ASR de, dịch en↔de (vi↔de qua tiếng Anh), cổng khảo sát như B0. `build_pack` đã dựng thẳng được OPUS-MT (D-2).

## Còn để ngỏ từ v4
- Công cụ thuật ngữ `v3_script_tool.py` dò sai ngôn ngữ ở lượt tiếng Anh (dời từ D-4, chủ dự án 18/11).
- Bộ phát triển nhiều giọng (bài học S5-A: một giọng chọn sai mô hình).
- Gói tự cập nhật; máy tối thiểu thật (ITM thử v4 trên ThinkPad).
- Ký số: **không làm** (phi thương mại, chỉ cài trên máy chủ dự án và một máy sạch; chủ dự án 18/11).
