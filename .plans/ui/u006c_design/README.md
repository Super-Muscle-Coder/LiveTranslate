# Bản thiết kế giao diện U-006c (chủ dự án duyệt 01/11/2026 tối)

Nguồn: canvas dựng trong Claude Design theo góp ý của chủ dự án ("giữ nguyên khung, chuốt cho đẹp, bớt chữ thừa; gu minimalist modern, ưu tiên visual communication"). Đây là **tham chiếu thị giác và hành vi**, không phải mã để chép. Nó **thay** các tệp cùng tên trong `.plans/ui/u006_design/` ở mọi chỗ khác nhau (ít chữ hơn).

- `Main.dc.html` — Mở phiên: dải điều khiển một hàng (micro + làm mới + Thử micro + thanh, chiều dịch, Bắt đầu/Dừng có chấm đỏ), bảng phụ đề rỗng chỉ có biểu tượng, hai nút biểu tượng ở góc. Chạy thử được (Bắt đầu → Dừng, Thử micro).
- `Settings.dc.html` — Cài đặt: ba thẻ, không tiêu đề trang, không mô tả dưới công tắc, một dòng ở "Hỗ trợ".
- `Components.dc.html` — Bộ thành phần: nút, ô chọn, nhóm chọn, công tắc (có viền khi tắt), thanh trượt, thanh mức (yên / đang / cảnh báo), nút biểu tượng, thông báo nhẹ không khung, hộp thoại mất kết nối rút gọn.
- `Motion.dc.html` — **Từ vựng trạng thái động**: nút ghi 5 trạng thái (hình + màu + chuyển động), phụ đề đang hiện (đuôi mờ, từ mới trượt vào), thanh mức, nhóm chọn có ô sáng trượt, viên trạng thái kết nối. Chạy thử được.
- `lt.css` — màu, khoảng cách, bán kính, hoạt ảnh dùng chung; chỉ để **đọc giá trị**, chuyển sang token `rem` trong `tokens.css`.
- `canvas.json` — khung canvas của công cụ thiết kế.

Lưu ý khi đọc:
- Các tệp gọi `./support.js` của công cụ thiết kế: **không đưa vào ứng dụng**. Phông là ngăn xếp Segoe UI, không phông ngoài.
- `Motion.dc.html` dùng dữ liệu giả (từ, mức tiếng ngẫu nhiên). **Hợp đồng 1.2.0 không có luồng mức tiếng trong phiên**: trong ứng dụng thanh là chỉ báo có tiếng nói (plan S4), và nút tròn 76 px chỉ là bảng từ vựng trạng thái (plan S6), không đổi bố cục.
- `StatusPill` (viên trạng thái kết nối) và các nền hiệu ứng không đưa vào ứng dụng (plan S10).
