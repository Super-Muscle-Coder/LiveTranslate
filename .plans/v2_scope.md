# Live Translate 2.0 — phạm vi và hướng đi

Orchestrator · 02/11/2026 · Bản 0.1 (nháp để chủ dự án duyệt) · Nguồn: bản 1.0.0 giao ITM + phản hồi của ITM + quyết định chủ dự án 02/11 15:48-16:38.

## 1. Bản 1.0.0 (mốc đã xong)

Commit `9e9f46e`, bộ cài `LiveTranslate-Setup-9e9f46e-20261102.exe`, 1069,6 MB, SHA-256 `c6bdfd0746a46134ed4233772e8b7efd2d023cf16b6253ed540c68a522dfcf7e`. Smoke cài đặt PASSED (14:06); chủ dự án thử tay: đạt; ITM cài và dùng được.

## 2. Phản hồi của ITM (người dùng thật đầu tiên) và quyết định

| # | Phản hồi | Quyết định |
|---|---|---|
| 1 | Giao diện gọn, sạch, dễ dùng, mượt | Giữ. Không đổi phong cách |
| 2 | Giao diện tiếng Việt chưa "quốc tế"; đề xuất thuần tiếng Anh | **Làm trong 2.0**: ngôn ngữ giao diện chọn được (English / Tiếng Việt). Lý do thật: người ngồi đối diện nói tiếng Anh cũng nhìn màn hình. Mặc định và cách chọn: chủ dự án quyết khi duyệt plan |
| 3 | Không có hai chiều dịch cùng hoạt động | **Trọng tâm của 2.0**: xem mục 3 |
| 4 | Lo gói ngôn ngữ lỗi thời vì không có mạng để cập nhật | **Chấp nhận, ghi giới hạn**. Gói là dữ liệu (`manifest.json`); cập nhật = nhập tệp gói mới bằng cơ chế nhập gói sẵn có, không cần sửa code. Tải gói qua mạng vẫn ngoài phạm vi (CLAUDE.md mục 1) |
| 5 | Nên chạy cloud/API ngoài cho nhẹ | **Không làm.** Trái cam kết cốt lõi (không gửi âm thanh/chữ ra ngoài, chạy được khi không có mạng, không chi phí vận hành). Ghi vào báo cáo như một quyết định thiết kế có lý do, kèm nhược điểm: bộ cài ~1,07 GB, cần RAM, phụ thuộc máy |
| 6 | Dịch chuẩn hơn với giọng/vùng miền | **Không hứa trong 2.0.** Dữ liệu đo chỉ có một giọng (D-1b đã bỏ). Mô hình là gói thay được: khi có mô hình tốt hơn và dữ liệu đo thì thay gói, không đổi code. Ghi là giới hạn đã biết |

## 3. Tính năng trọng tâm: hội thoại hai chiều trong một phiên

**Vấn đề.** Hai người đối diện, mỗi lần đổi người nói phải Dừng → đổi chiều → Bắt đầu (ba thao tác, cộng độ trễ nạp mô hình lần đầu đổi chiều).

**Quyết định của chủ dự án.** Giữ nguyên nguyên tắc: một lúc chỉ một bên nhận micro; chọn bên nói bằng một cú nhấp, kiểu thẻ trình duyệt; bản 2.0 giới hạn hai; thiết kế để sau này thêm ngôn ngữ thì mở được. Cách hiện thực để Orchestrator nghiên cứu.

**Hướng Orchestrator đề nghị (chờ duyệt):** *một phiên, hai làn (lane)*.
- Làn = một chiều dịch. Một phiên có tối đa `max_lanes = 2` làn (hằng số có tên, không ghi cứng 2 ở nơi khác).
- Một micro, một dòng thu; **một** làn đang nghe tại một thời điểm. Đổi làn không dừng phiên, không mở lại micro.
- **Làn bị tạm dừng không phải làn dừng hẳn:** ngừng nhận âm thanh mới nhưng hoàn tất câu đang dở (chốt và dịch) rồi mới yên.
- Mô hình **dùng chung** giữa các làn (không nạp bản sao mỗi làn): số đo E-009g cho thấy envit5 ~2,1 GB commit nếu nạp riêng, Parakeet thêm ~680 MB.
- Làn thứ hai nạp sẵn ở nền ngay sau khi phiên bắt đầu để đổi làn tức thì.
- Giao diện: **một dòng thời gian chung** hiện lời của cả hai bên, mỗi dòng gắn nhãn làn; hai nút lớn chọn làn nghe, làn đang nghe nổi rõ; phím tắt đổi làn. "Sao chép toàn bộ" cho ra cả đoạn hội thoại đúng thứ tự.
- Hợp đồng: mở rộng (1.4.0), không phá. Không làm nhiều phiên độc lập thật (phá điều "tối đa một phiên" và nhân đôi bộ nhớ).

**Rủi ro đã biết.** (a) mất chữ cuối của câu khi đổi làn nếu không hoàn tất câu dở; (b) độ trễ đổi làn nếu làn hai chưa nạp xong; (c) người kia nói trước khi ai bấm → làn đang nghe ra chữ nhiễu (chỉ giảm được bằng nút rõ và phím tắt; tự nhận ngôn ngữ ngoài phạm vi); (d) quy tắc chia luồng R1-R6 khi hai làn chồng nhau lúc hoàn tất câu dở; (e) RAM trên máy 8 GB.

**Việc đầu tiên: E-013 (phiên thăm dò ở engine, chưa viết mã sản phẩm).** Đo thật trên CPU, ghi máy và số nhân: RAM khi hai làn cùng nạp, thời gian đổi làn, chữ cuối có mất không, luồng chồng nhau. Kết quả quyết định hợp đồng 1.4.0.

## 4. Thứ tự đề nghị

1. E-013 thăm dò (engine) → báo cáo số đo.
2. Orchestrator soạn hợp đồng 1.4.0 (hai làn) → chủ dự án duyệt.
3. Đợt 23: engine (hai làn) ∥ ui (dòng thời gian chung, chọn làn, phím tắt).
4. Ngôn ngữ giao diện (ui; có thể gộp với đợt 23 hoặc đợt 24 tùy kích thước).
5. Dựng `--release`, smoke, thử tay, giao ITM bản 2.0.

## 5. Để dành cho báo cáo cuối kỳ thực tập

Quyết định thiết kế **offline-first** (không cloud) kèm lý do và đánh đổi, phản hồi ITM làm bằng chứng người dùng thật, và danh sách giới hạn đã biết (một giọng đo, gói không tự cập nhật, bộ cài lớn).
