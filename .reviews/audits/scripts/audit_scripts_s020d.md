# Audit S-020d (A0 sets `-v3`), 21/11/2026

**Kết luận: PASS.**

## Kết quả phép kiểm

Phép kiểm: khoảng lặng thật giữa hai câu, đo theo ngưỡng 5 % đỉnh của từng câu, phải nằm trong `gap_ms` ± 100 ms. Tất cả 4 bộ dev đều trên 90 %.

| Bộ dev | Tỉ lệ đạt |
|---|---|
| en | 97,1 % |
| vi | 93,5 % |
| ru | 99,6 % |
| en-l2vi | 99,3 % |

Với bộ test, agent chỉ đọc mảng `boundaries`: en 94,9 %, vi 91,1 %, ru 99,6 %.

## Test

25 passed, chạy 3 lần. Phép cắn trên bước chuẩn hóa bắt được lỗi.

## Ghi chú

1. **Mở rộng mép tiếng nói (≤ 300 ms, chỉ áp dụng cho `-v3`).** Thêm ngoài plan; chấp nhận vì có lý do (VAD dừng sớm hơn chỗ năng lượng thật sự tắt) và có test. Bước này chưa có phép cắn riêng, trần tạp âm −40 dB cũng vậy.
2. **Xóa bộ `-v3` của lần dựng đầu.** Agent xóa 6 bộ `-v3` do chính phiên này tạo ở lần dựng đầu, nằm ngoài kho, chưa ai dùng. Chấp nhận. Log của lần dựng đầu vẫn giữ nguyên.
3. **Hệ số khuếch đại FLEURS en lên tới +46 dB.** Nguồn quá nhỏ, nên tạp âm trong chính câu đó cũng to lên. Khi đọc WER của en trong số nền A0 cần nhớ điểm này.
