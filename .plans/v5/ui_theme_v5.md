# Giao diện 5.0: hai chế độ sáng và tối, 4 màu thương hiệu

Soạn: Orchestrator, 22/11/2026, theo quyết định của chủ dự án cùng ngày. Bản phác để cảm nhận hướng màu: https://claude.ai/artifact/NEvqvsDi9CWtKUpE1z8tug. Đây chưa phải thiết kế chốt.

## 1. Quyết định đã chốt

- **Hai chế độ cho toàn app: sáng và tối.** Người dùng chọn trong Cài đặt; có thêm lựa chọn "theo Windows".
- **Khung phụ đề theo chế độ của app**, không chỉnh riêng được nữa. Cài đặt `subtitle_theme` thôi tác dụng.
- **Chỉ dùng 4 màu thương hiệu: đen (đen khói), trắng ngà, navy, lapis.** Mỗi màu đổi sắc độ theo độ sâu của lớp giao diện. Không thêm màu khác, trừ hai nhóm:
  - ba màu ngôn ngữ, chỉnh lại để hợp từng chế độ và không lẫn với lapis;
  - màu trạng thái trầm (kiểu b của U-017), chỉnh lại cho từng chế độ.
- **Vàng kim không có trong 4 màu.** Bảng chỉnh có một mẫu thử vàng kim; nếu chủ dự án thấy màu mè thì bỏ.
- Phát hành trong **5.0.0**.

## 2. Vai trò màu (hình dung của chủ dự án; con số chốt do bảng chỉnh quyết)

| Vai trò | Chế độ tối | Chế độ sáng |
|---|---|---|
| Nền chủ đạo | Đen (đen khói) | Trắng ngà |
| Nguồn sáng, chiều sâu | Vùng sáng navy loang từ góc trên trái (như U-017) | Nền ngà sáng dần về góc trên trái; bóng đổ pha sắc navy |
| Mảng nhấn (mục đang chọn, làn đang nghe, nút chính) | Navy | Lapis |
| Họa tiết (đường kẻ, viền, góc) | Trắng ngà mờ | Navy mờ |
| Chữ | Ngà | Mực navy |
| Vùng sâu và vùng nông | Bậc navy sáng dần | Bậc ngà sáng dần, phân tách bằng bóng đổ và viền mảnh |
| Khung phụ đề | Nền navy tối, chữ ngà | Nền ngà sáng gần trắng, chữ mực navy, gạch chân lapis ở đầu khung |

## 3. Nguyên tắc

1. **Đơn giản mà sang.** Ít màu, nhiều sắc độ. Chất "đắt tiền" đến từ bóng đổ mềm nhiều lớp và viền mảnh, không đến từ gradient mạnh hay màu rực.
2. **Lapis có hai phiên bản.** Lapis chuẩn khoảng `#26619C` dùng trên nền sáng. Trên nền tối phải dùng sắc sáng hơn mới đủ tương phản (≥ 3:1 cho thành phần, ≥ 4,5:1 cho chữ).
3. **Màu ngôn ngữ không được trùng lapis hay navy.** Phải phân biệt được bằng độ sáng, không chỉ bằng sắc.
4. **Tương phản đạt WCAG AA ở cả hai chế độ**, đo ở chỗ sáng nhất và chỗ tối nhất của nền (bài học U-017).
5. **Hiệu năng:** không dùng lớp phủ toàn màn hình có `mix-blend-mode` hoặc `will-change` (bài học U-017).
6. **Bố cục giữ nguyên:** chỉ đổi màu, viền, bóng, nền.

## 4. Kỹ thuật và hợp đồng

- **Hợp đồng 2.7.0** (bản nháp ở `.plans/v5/contract_2_7_draft/`):
  - `user_settings` thêm `ui_theme: 'light' | 'dark' | 'system'`;
  - `subtitle_theme` vẫn nằm trong kiểu nhưng thôi tác dụng;
  - đây là **đổi có phối hợp**: ui và `manage_settings` đổi cùng lần phát hành.

  **Chỉ áp vào hợp đồng sau khi E-027 xong**, vì các test ghim phiên bản hợp đồng sẽ đỏ giữa phiên.
- **Engine** (phiên nhỏ E-028, sau E-027): `manage_settings` lưu và trả `ui_theme`, giá trị mặc định đặt trong cấu hình. Tệp `settings.json` cũ thiếu khóa này thì tự bổ sung giá trị mặc định khi đọc.
- **Ui:**
  - token màu tách hai bộ, chọn bộ theo `ui_theme`;
  - lựa chọn "theo Windows" đọc `prefers-color-scheme`;
  - Cài đặt có nút chọn chế độ, nút chọn nền khung phụ đề bị bỏ;
  - các test của `subtitle_theme` sửa theo.

## 5. Các phiên

| Phiên | Việc | Khi nào |
|---|---|---|
| U-019 pha A | Bảng chỉnh hai chế độ, mẫu khởi điểm theo mục 2, tham chiếu sản phẩm thật dùng nền sáng và màu lam; chủ dự án chỉnh bằng mắt rồi xuất giá trị | Ngay, song song với E-027 |
| Hợp đồng 2.7.0 | Áp bản nháp vào hợp đồng | Sau E-027 |
| E-028 | Engine lưu `ui_theme` | Sau hợp đồng 2.7.0 |
| U-019 pha B | Áp token hai chế độ, nút chọn chế độ, bỏ `subtitle_theme` trên ui, ảnh thật ở các cỡ cửa sổ và mức zoom | Sau khi chủ dự án chốt giá trị và E-028 xong |
