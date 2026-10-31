# Các tình huống phổ biến của người dùng thật (mục tiêu 80-90%)

Soạn: Orchestrator, 31/10/2026. Nguyên tắc chủ dự án chốt 31/10: giao bộ cài cho người dùng thật, không kịch bản đo; ta chỉ đảm bảo các tình huống **phổ biến nhất** chạy tốt, phần còn lại sẽ tự lộ khi có người dùng. Tệp này là danh sách đó, và là tiêu chí nghiệm thu của bộ cài (P-002). Không thêm tình huống hiếm vào đây.

Cột "Bằng chứng" ghi những gì Orchestrator **thực sự biết** đã kiểm bằng test/audit; "chưa rõ" nghĩa là chưa có bằng chứng trong hồ sơ, không phải đã hỏng.

## A. Cài đặt và khởi động

| # | Tình huống | Ai kiểm | Bằng chứng |
|---|---|---|---|
| 1 | Chạy bộ cài không cần quyền admin, cài xong có biểu tượng mở được | P-002 + chủ dự án (máy sạch/VM) | Chưa có (P-002) |
| 2 | Tên tài khoản Windows có dấu tiếng Việt | Agent (e2e) | E-009f: dịch chạy được với thư mục dữ liệu có dấu |
| 3 | Mở ứng dụng: cửa sổ riêng, không cmd, không mở trình duyệt | E-010 + chủ dự án | E-010: cửa sổ thật hiện (agent tự chạy, Orchestrator chưa chạy lại trên Windows); chưa nhìn bằng mắt |
| 4 | Mở ứng dụng lần hai khi đang chạy (bấm đúp hai lần) | E-010 | Có test (mutex, hộp thông báo, mã 11); chưa thử bằng tay |
| 5 | Cài xong là dùng được ngay: gói tiếng Anh/Việt và dịch hai chiều **đi cùng bộ cài, tự nạp**, người dùng không làm gì (chủ dự án chốt 31/10) | P-002 + chủ dự án | Chưa có (P-002 Việc 3); nếu nạp lỗi, ứng dụng nói rõ gói nào thiếu |
| 6 | Gỡ cài đặt sạch (hỏi giữ hay xóa dữ liệu) | P-002 + chủ dự án | Chưa có (P-002) |
| 7 | Cài lại/nâng cấp đè lên bản cũ, giữ cài đặt và gói | P-002 + chủ dự án | Chưa có (P-002) |
| 8 | Máy không có mạng | Thiết kế (chạy cục bộ) | Chạy cục bộ theo thiết kế; chưa thử riêng trên bản cài |

## B. Dùng hằng ngày

| # | Tình huống | Ai kiểm | Bằng chứng |
|---|---|---|---|
| 9 | Chọn micro, chọn chiều dịch, bấm bắt đầu, thấy phụ đề, bấm dừng | Agent + chủ dự án | Có: e2e engine, bench, chủ dự án đã thử tay trên giao diện web |
| 10 | Đổi chiều dịch giữa phiên | Agent | Có (đã đo ở S-001b/E-009; sau E-010 thử lại 1 lần bằng tay) |
| 11 | Chỉ phụ đề (không dịch) | Agent | Có theo hợp đồng và test |
| 12 | Phiên dài 1-3 giờ không chậm dần, không đầy RAM | Agent + chủ dự án | Có: B-005 3 giờ trên máy phát triển, Đạt |
| 13 | Đóng cửa sổ giữa phiên: tắt sạch, không tiến trình treo | E-010 | E-010: `WM_CLOSE` → thoát 0, không tiến trình mồ côi (e2e thật của agent); test dừng phiên khi đóng có phép cắn |
| 14 | Nhập gói zip bằng hộp chọn tệp; gói hỏng bị từ chối rõ ràng | Agent + chủ dự án | Một phần: nhập/kiểm gói có test; hộp chọn tệp desktop chưa |
| 15 | Cài đặt (cỡ chữ, chủ đề, micro đã chọn) còn nguyên sau khi mở lại | Agent | Có test lưu cài đặt ở engine |
| 16 | Xuất chẩn đoán để gửi báo lỗi | Agent + chủ dự án | Một phần: xuất qua web có; hộp "Lưu thành" desktop chưa |

## C. Sự cố thường gặp

| # | Tình huống | Ai kiểm | Bằng chứng |
|---|---|---|---|
| 17 | Quyền micro Windows bị tắt: báo rõ, có đường tới trang cài đặt | Chủ dự án (10 phút) | Chưa rõ trên thiết bị thật |
| 18 | Rút/cắm micro hoặc tai nghe giữa phiên | Chủ dự án (10 phút) | Chưa rõ trên thiết bị thật |
| 19 | Tai nghe Bluetooth (mức lấy mẫu khác) | Chủ dự án nếu có tai nghe | Chưa rõ |
| 20 | Laptop ngủ/đóng nắp giữa phiên rồi mở lại | Chủ dự án (5 phút) | **Chưa có bằng chứng trong hồ sơ** |
| 21 | Máy yếu hơn máy phát triển: tự chọn mức nhẹ hơn, không treo | Thiết kế | Có cơ chế đo máy; chưa có máy yếu thật (đã chấp nhận, ghi "chưa kiểm") |
| 22 | Diệt virus/SmartScreen chặn | P-002 + ITM | Dự kiến cảnh báo (không ký số); ITM xử lý |

## D. Chủ dự án kiểm tay (gom lại, sau khi có bộ cài, ~30 phút)

Chỉ các dòng có "chủ dự án" ở trên, theo thứ tự: 1, 3, 4, 13, 14 (hộp chọn tệp), 16 (hộp lưu), 17, 18, 20, 6, 7, và 10. Mỗi mục: làm, ghi "ổn / lỗi + một dòng mô tả". `manual_checks_dev.md` là bản chuẩn bị trước (W2, Edge/Chrome) cho chế độ web và sẽ được rút lại khi bộ cài có.

## Việc đã cố ý **không** làm

Kịch bản đo độ trễ/WER trên máy lạ, Gate 2, nhiều tổ hợp phần cứng, Windows 10 chưa cập nhật, hai thanh RAM, nhiễu nền, DPI/nhiều màn hình, cờ hiếm của ứng dụng. Gặp lỗi thật mới xử lý.
