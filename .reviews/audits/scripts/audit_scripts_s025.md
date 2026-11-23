# Audit S-025 (tính chỉ số cổng A2 từ nhật ký B-019), 23/11/2026

**Kết luận về phiên: PASS.** Số đo dùng được. Một giải thích trong báo cáo sai và đã được sửa ở đây (mục 3).

**Kết luận về cổng A2: chưa bật mặc định.** Hai cổng trượt theo đúng khóa (G6, G8); hai cổng chưa kiểm (G10, G11). Không đổi ngưỡng.

## 1. Đã tự kiểm lại
- **Nền G3 tái hiện S-024 trong 1 ms**, F1 nền gộp 0,413: cách tính thống nhất giữa S-024 và S-025.
- **Khớp FLORES:** 255/255, 313/313, 279/279. Phép cắn lệch một dòng làm chrF tụt từ 56 xuống 28: cách khớp đúng.
- **Engine thật so với mô phỏng S-024b:** F1 lệch ≤ 0,006, độ trễ lệch ≤ 69 ms. Quy tắc chạy trên engine đúng như đã mô phỏng.
- **Flicker vi theo định nghĩa bench:** tôi tính lại trên nhật ký B-019 vi, ra 0,810, khớp số agent.

## 2. Quyết định về cách gộp G4/G5
Khóa không ghi rõ cách gộp; đây là thiếu sót của Orchestrator. Ngưỡng G4/G5 được suy từ số mô phỏng **gộp vi+en+ru**, nên áp **cùng cách gộp đó**. Quyết định này căn cứ vào cách ngưỡng được dựng ra, không căn cứ vào số vừa thấy.
- Kết quả gộp: **G4 đạt** (2,14/5,60 s), **G5 đạt** (0,82/3,99 s).
- Số từng bộ vẫn phải báo cho chủ dự án, vì không đẹp:
  - en, lặng < 450 ms: p50 3,62 s;
  - en-l2vi, lặng < 450 ms: p50 4,10 s, p95 7,24 s;
  - vi, lặng ≥ 450 ms: p95 4,79 s.

## 3. G8: giải thích của agent sai, nguyên nhân thật đã xác định
Agent cho rằng chữ tạm của một câu mang nhiều `segment_id`. **Kiểm trên nhật ký vi bật thì không đúng:**
- 403 câu có chữ tạm, không có `segment_id` chữ tạm nào bị bỏ rơi (0 id không có chữ chốt);
- `stream_ms` của chữ tạm không đổi trong suốt đời một câu, đúng thiết kế E-027.

Ở lượt bật, `stream_ms` của chữ tạm là **điểm đầu câu**, nên cách lấy gốc đồng hồ của S-024 lệch tới 25 s khi câu dài 11 đoạn ASR. Đó là ngữ nghĩa của trường, không phải lỗi engine. Agent đã xử lý đúng bằng cách lấy gốc từ `final_emitted`.

**Nguyên nhân thật:** chữ tạm không có dấu câu, chỉ viết hoa chữ đầu; dấu câu và chữ hoa của mô hình chỉ xuất hiện **lúc chốt**. Định nghĩa bench so từng từ nguyên văn, nên mọi từ đổi dạng lúc chốt (thêm dấu, đổi hoa thường) đều bị đếm là "bị xóa". Kiểm trên vi:

| Cách đếm | Tắt (B-015v3) | Bật (B-019) | Tăng |
|---|---|---|---|
| Nguyên văn (định nghĩa bench) | 0,437 | 0,810 | +0,373 |
| Bỏ qua hoa thường và dấu câu | 0,346 | 0,387 | +0,041 |
| Chỉ chữ tạm, bỏ qua hoa thường và dấu câu | 0,303 | 0,220 | −0,083 |

Nghĩa là phần lớn mức tăng là **chữ đổi dạng lúc chốt**. Người xem thấy dấu và chữ hoa bật ra ở cuối câu, chứ không thấy chữ bị xóa. Hiện tượng này vẫn là thật trên màn hình. **G8 giữ kết luận trượt theo định nghĩa đã khóa**; bảng trên chỉ để chọn cách sửa.

## 4. G6 (en) trượt
Theo định nghĩa đã khóa, cắt vụn en 0,0544 > 0,0448, tức +21 %. Đo ở mức chữ thì bật tốt hơn tắt ở cả 4 bộ. Chưa có nguyên nhân. Không chỉnh tham số riêng cho một ngôn ngữ (điều cấm rẽ nhánh theo ngôn ngữ).

## 5. Còn mở
- **G10:** 3 làn, bật so với tắt; B-015v3 không có số nền RAM.
- **G11:** bộ test của ba layer, chạy trên cây tích hợp.
- **G9 máy yên:** 32 ms dưới tải nền; biên rất xa nên không cần đo lại để kết luận.
- **Mỗi bộ chỉ 1 lượt.**

## 6. Vi phạm
Không có. Hai tệp `s025_raw` chạy dở được giữ lại và ghi rõ là không dùng.
