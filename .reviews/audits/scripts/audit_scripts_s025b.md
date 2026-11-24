# Audit S-025b (chấm lại cổng A2 từ nhật ký B-019b), 24/11/2026

**Kết luận về phiên: PASS.**

## Đã kiểm
- **Thứ tự thời gian:** tệp `.py` sửa lần cuối là `s025b_extra.py` (mtime 1795489001743). Lượt test đầu ghi lúc 1795489067979. Test chạy sau lần sửa mã cuối, đúng plan. Kết quả 85 passed ×3, 0 failed.
- **2 test bảo vệ** đã xanh nhờ đổi chuỗi trong mã, không sửa test.
- **Hai biến môi trường mới** (`LT_S025_INDEX`, `LT_S025_PREFIX`): không đặt thì mã chạy như cũ. Chấm lại bằng đúng mã S-025.
- **Khớp mô phỏng S-026:** F1 lệch ≤ 0,008, độ trễ lệch ≤ 100 ms.
- **V2:** tổng 163 lần, khớp số đếm của B-019b.

## Bảng cổng (bộ dev, ngưỡng đã khóa)

| Cổng | Số đo | Kết luận |
|---|---|---|
| G1 | F1 gộp 0,654 | đạt (≥ 0,62) |
| G2, G3 | | đạt |
| G4 | 2,04/5,59 s (gộp) | đạt |
| G5 | 0,82/3,68 s (gộp) | đạt |
| G6 | en 0,036 so với nền 0,045 | **đạt** (ở B-019 trượt) |
| G7 | | đạt |
| G8 | vi +0,372; gộp 4 bộ +0,032 | **trượt ở vi** |
| G9 | | đạt |
| G10, G11 | | chưa kiểm |

## G8: chọn cách đọc và căn cứ
Khóa ghi G8 là "bật so với tắt, tăng không quá 0,05", không nói gộp hay từng bộ. Đây là thiếu sót của khóa, lần thứ hai sau G4/G5.

Ở G4/G5, tôi chọn cách gộp vì ngưỡng được dựng từ số mô phỏng gộp. G8 không có số mô phỏng làm gốc, nên không có căn cứ để chọn gộp. Vì vậy áp **cách nghiêm hơn: từng bộ**. Đó cũng là cách S-025 đã đọc: bảng của S-025 báo trượt theo cả hai cách.

**G8 trượt ở vi.**

Nguyên nhân đã xác định ở audit S-025 mục 3: dấu câu và chữ hoa chỉ xuất hiện lúc chốt.
- Bỏ qua hoa thường và dấu câu thì vi chỉ tăng +0,035, dưới ngưỡng.
- Đưa dấu câu vào chữ tạm (V1) thì nhấp nháy tệ hơn (S-026), nên đây không phải đường sửa.

**Theo khóa:** trượt một ngưỡng chất lượng thì chủ dự án quyết hai việc:
- bật mặc định, ghi G8 vi là ngoại lệ có căn cứ;
- hay phát hành sau cờ.

Orchestrator không tự nới ngưỡng.

## Chênh lệch chưa giải thích
G8 gộp đo được +0,032, mô phỏng dự đoán +0,019. Không đổi kết luận.
