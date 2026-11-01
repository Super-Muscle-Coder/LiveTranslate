# Bản thiết kế giao diện U-006 (chủ dự án chốt 01/11/2026)

Nguồn: bản thiết kế dựng trong Claude Design theo góp ý của chủ dự án. Đây là **tham chiếu thị giác và hành vi**, không phải mã để chép.

- `Main.dc.html` — Mở phiên, đang dịch (có nút Bắt đầu → đang khởi động → Dừng, danh sách thả tự dựng, bảng phụ đề tự cuộn). **Hành vi tự cuộn nằm trong khối `<script>` của tệp này** (hàm `componentDidUpdate`, `onScroll`, `armResume`).
- `MicBlocked.dc.html` — Mở phiên khi micro bị chặn (thẻ cảnh báo, nút mở cài đặt quyền micro, "Làm thủ công" thu gọn).
- `Settings.dc.html` — Cài đặt (cỡ chữ, màu cửa sổ phụ đề, hiện câu gốc, xem trước, Hỗ trợ).
- `Disconnected.dc.html` — Lớp phủ khi mất kết nối với engine.
- `canvas.json` — chỉ là khung canvas của công cụ thiết kế.

Cách đọc: mở như tệp văn bản. Màu, khoảng cách, cỡ chữ, biểu tượng SVG (đường vẽ) lấy từ đây. Các tệp này **gọi phông Inter từ Google Fonts và một `support.js` của công cụ thiết kế: không đưa cả hai vào ứng dụng** (ứng dụng chạy không cần mạng; xem plan U-006a, ràng buộc 4). Số đo `px` trong bản thiết kế được chuyển sang token `rem` (plan U-006a, Việc 1).
