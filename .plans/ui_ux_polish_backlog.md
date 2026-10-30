# Yêu cầu chuốt UI/UX trước khi đóng gói (backlog, chưa phải plan)

Ghi 30/10/2026 theo góp ý của chủ dự án sau khi dùng giao diện web thật (sau U-003, U-004 đã xong, chưa audit). Đây là **yêu cầu đầu vào** cho một phiên ui riêng (tạm gọi **U-006**, chưa vào roadmap); Orchestrator soạn plan sau audit U-004 và sau khi chủ dự án đánh dấu màn hình (mục 4).

## 1. Định nghĩa "dễ chịu" (nguyên văn ý chủ dự án)

Có hai loại đẹp: **đẹp thị giác** (màu, nút, khung) và **đẹp cảm giác khi dùng**: nội dung vừa đủ, chỉ hiện cái người dùng thật sự cần và muốn thấy, nút bấm đặt sao cho thao tác dễ và mượt. Phiên chuốt phải nhắm vào loại thứ hai trước.

## 2. Hai vấn đề đã nêu

1. **Bố cục lãng phí chỗ.** Hai bên màn hình còn trống, ước bằng mắt cộng lại gần 50% bề ngang. Yêu cầu: tận dụng không gian, thiết kế **responsive**, không cứng số đo.
2. **Thông tin thừa.** Nhiều thông tin chỉ có ích khi phát triển/thử nghiệm mà người dùng thường không cần. Yêu cầu: cắt bớt, sắp xếp lại bố cục.

## 3. Hiện trạng đã kiểm trong mã (30/10, `ui/src/kit`)

- Mọi `.module.css` dùng token (`var(--...)`); **không có số đo rải rác trong component**. Số px nằm tập trung ở `kit/tokens/tokens.css` (22 chỗ), không có `rem`, `em`, `vw`, `%`.
- Nguyên nhân khoảng trống hai bên: `Page.module.css` đặt `max-width: var(--size-content-max)` = `--base-width-content` = **720px** cho trang thường, và `--base-width-wide` = **1280px** cho trang "wide". Màn 1920px thừa khoảng 62% ở trang thường.
- Cỡ chữ, khoảng cách là px cố định, không co giãn theo màn hình hay theo cỡ chữ trình duyệt.
- Kit đã có `Disclosure` (thu gọn/mở rộng): dùng được ngay cho tầng "chi tiết".

## 4. Nguyên tắc đề xuất (Orchestrator, chủ dự án duyệt)

| # | Nguyên tắc | Ghi chú |
|---|---|---|
| P1 | **Không số đo thô ngoài tệp token.** Component chỉ dùng `var(--...)`; stylelint chặn đơn vị độ dài viết thẳng ở `*.module.css` | Giữ kiến trúc token hiện có, thêm luật máy kiểm |
| P2 | **Token đổi sang đơn vị co giãn:** `rem` cho cỡ chữ và khoảng cách (tôn trọng cỡ chữ trình duyệt, cần cho tiếp cận), `clamp()` cho chữ lớn, `ch`/`%`/`fr`/`minmax()` cho bề rộng; viền 1px là ngoại lệ có tên | **Không cấm `rem`**: đó là đơn vị đáp ứng và tiếp cận; thứ cần cấm là con số cứng như `720px`. Chủ dự án quyết nếu muốn cấm cả px và rem |
| P3 | **Bố cục theo lưới và container query**, không `max-width` cứng cho cả trang: màn rộng chia cột (ví dụ cài đặt hai cột, phụ đề + điều khiển cạnh nhau), màn hẹp xếp chồng | Kiểm ở nhiều bề rộng |
| P4 | **Hai tầng thông tin:** tầng mặc định chỉ có thứ người dùng cần; số đo kỹ thuật, mã, chi tiết chẩn đoán nằm sau `Disclosure` đóng sẵn ("Chi tiết kỹ thuật") | **Không xóa**: bộ test, audit, chẩn đoán vẫn cần dữ liệu |
| P5 | **Không thêm trường hợp đồng.** Công tắc "hiện chi tiết" nếu có chỉ là trạng thái giao diện trong phiên; cài đặt qua `manage_settings` là hợp đồng, phải qua Orchestrator và chủ dự án | Quy ước 12; hợp đồng 1.2.0 |
| P6 | **Màn phụ đề là màn chính:** chữ lớn, ít điều khiển, nút chính dễ với tới; đã có `subtitles_only` làm nền | Theo mục tiêu sản phẩm |

## 5. Việc chủ dự án làm trước khi soạn plan

1. Với mỗi trang (kết nối, chuẩn bị phiên, phụ đề, cài đặt, gói, thuật ngữ, kiểm tra máy, chẩn đoán): chụp màn hình ở độ phân giải đang dùng, **khoanh hoặc ghi** thông tin nào bạn thấy thừa, nút nào khó với tới.
2. Cho biết kích thước màn hình hay gặp (độ phân giải máy bạn; máy của người dùng mục tiêu).
3. Quyết P2: giữ `rem` hay cấm cả px và rem.

## 6. Cách kiểm dự kiến của Orchestrator (không dựa lời báo của agent)

- Chạy engine thật + Chromium (Playwright), chụp từng trang ở bề rộng 1280, 1920, 2560 và 900; đo tỷ lệ bề ngang bị bỏ trống; không có thanh cuộn ngang.
- Thử đổi cỡ chữ trình duyệt (150%): bố cục không vỡ.
- stylelint chặn đơn vị thô: cắn thử bằng cách chèn `width: 123px` vào một component.
- Test hiện có phải còn cắn được (mutation): sửa giao diện có chủ đích thì test đổi theo, nhưng không được bỏ ràng buộc.
- Mọi thông tin bị ẩn vẫn truy cập được sau `Disclosure` (test).

## 7. Vị trí trong lộ trình (đề xuất)

Sau khi U-004 audit xong, **trước chặng 4 (đóng gói)**: vỏ pywebview của E-010 không nên dựng trên giao diện sắp đổi. Cùng làn `ui/`, không chạy song song với phiên ui khác. Mã phiên: U-006 (U-005 đã dành cho `native_dialogs`).

## 8. Bổ sung từ audit đợt 8 (30/10)

| # | Điểm | Nguồn |
|---|---|---|
| A1 | Câu 404 khi đo máy phải nói **thiếu cái gì**: có tên đoạn mẫu trong `details` (ví dụ `cal_vi.wav`) thì nói "Thiếu đoạn mẫu đo máy (cal_vi.wav)…", không gộp "gói hoặc đoạn mẫu". Câu cũ do plan U-004 H2 của Orchestrator viết | chủ dự án 28/10, audit U-004 N3 |
| A2 | Người dùng tự dừng phiên là thông tin, không phải cảnh báo: bỏ biểu tượng ▲ ở "Phiên đã dừng" | audit U-004 N3 |
| A3 | Viết hoa thống nhất tên ngôn ngữ ("Chỉ phụ đề: Tiếng Anh") | audit U-004 N3 |
| A4 | Số `asr_rtf` của engine là tải CPU cả tiến trình, không phải hệ số nhận dạng: đổi nhãn và câu giải thích (chờ quyết định hợp đồng 1.3.0, audit tích hợp đợt 8 mục 4) | audit tích hợp đợt 8 |
| A5 | Thêm test nhãn "Đang ghi chữ để đo" cho phiên do thẻ khác bắt đầu (phép cắn U07 sống) | audit U-004 N1 |
