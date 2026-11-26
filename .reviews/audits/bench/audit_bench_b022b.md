# Audit B-022b (tiếng Đức de→en, cờ tắt và cờ bật), 26/11/2026

**Kết luận: PASS.** Đủ điều kiện mở S-029.

## Kết quả
- **Máy yên:** tải nền 10,5 % trước lượt tắt và 7,7 % trước lượt bật, đều dưới 15 %. Đây là lượt đo yên nhất của tiếng Đức.
- **D5:** cả hai lượt có `source_ended`, không có mã lỗi, `chunks_dropped` 0, stderr rỗng. Lượt bật có gói `punct` đã nạp, 2607 lần `punct_applied`, 62 lần chốt theo V2.
- **Chữ bản dịch tiếng Anh** có trong nhật ký, nên chấm được D3 de→en.
- **Order:** chỉ khác B-022 ở đích dịch, tiền tố và đường dẫn. Diff đã lưu.
- **Test bench:** 247 ×3 và 906 + 8 ×3.
- **RAM đỉnh (working set):** 515 MB khi tắt, 861 MB khi bật. Chiều de→en chỉ nạp `mt-opus-de-en`, nên thấp hơn de→vi.

## Ghi chú
- Lệch nhỏ, chấp nhận: script ghi tiến trình theo **tổng thời gian CPU đã dùng**, không theo tải đang chạy. Lần này tải không vượt 15 % nên không dùng tới.
- Mỗi bên chỉ có 1 lượt. Theo phần bổ sung của khóa, số D1, D2, D4 của hai lượt này chỉ để tham khảo.
