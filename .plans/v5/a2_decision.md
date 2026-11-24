# Quyết định A2 (ghép câu và dấu câu), 24/11/2026

**Chủ dự án quyết ngày 24/11/2026: bật `sentence_assembly` mặc định trong 5.0.0.**

## Căn cứ
- **Bộ dev** (S-025b): đạt G1–G7 và G9.
- **Bộ test, chạy một lần** (B-020, S-027): đạt cả 5 cổng.

  | Cổng | Kết quả |
  |---|---|
  | G1 F1 gộp | 0,630 (ngưỡng ≥ 0,58) |
  | G2 F1 vi | 0,522 (ngưỡng ≥ 0,45) |
  | G4 nói liền | 1,96 / 5,86 s |
  | G5 có lặng | 0,96 / 3,69 s |
  | G7 chrF++ | +2,2 |

- **Tham số chốt:** K = 2, θ = 0,7, `Y_max` = 3000 ms, N = 60, W = 64, V2 bật, M = 4.

## Ngoại lệ có căn cứ: G8 ở bộ vi
G8 trượt ở bộ vi: dev +0,372, test 0,804 so với 0,408. Chủ dự án chấp nhận làm ngoại lệ vì:
- nguyên nhân là dấu câu và chữ hoa chỉ được thêm khi chốt câu, chữ không bị xóa;
- bỏ qua hoa thường và dấu câu thì mức tăng chỉ +0,035;
- cách sửa duy nhất đã thử (V1, dấu câu trong chữ tạm) làm nhấp nháy tệ hơn (S-026).

Ngưỡng **không đổi**; ngoại lệ được ghi riêng ở đây.

## Còn mở
- **G10:** RAM ba làn (E-030).
- **G11:** test tích hợp ba layer.
- **Nợ:** nói liền ở en và en-l2vi còn chậm (p95 5,6–7,2 s).
