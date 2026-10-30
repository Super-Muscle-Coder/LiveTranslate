# Audit phiên 004 — ui (U-004: kiểm tra máy, chẩn đoán, lỗi dễ hiểu, quyền micro; ui lên 1.2.0)

Orchestrator · 30/10/2026 · Plan: `.plans/ui/session004_plan.md` (bản 1.1 + ghi chú 27/10) · Đợt 8

**Kết luận: Đạt.** Một phép cắn sống (N1), các điểm UX chuyển U-006.

## 1. Cách audit

Cùng cây audit đợt 8 (xem `audit_engine_session011.md` mục 1). `node_modules` dựng từ cùng `package-lock.json` (md5 trùng). **Lưu ý:** cây dựng từ commit trên GitHub **không biên dịch được** (TS2307, thiếu `ui/src/screens/pages/packs/PacksPage`), vì `.gitignore` bỏ qua thư mục đó từ U-003. Tôi lấy 4 tệp đó từ máy chủ dự án (trùng từng byte với cây audit U-003) rồi mới chạy. Xem audit tích hợp, R1.

## 2. Tự chạy lại

| Phép kiểm | Agent khai | Orchestrator |
|---|---|---|
| `npm run check` ×3 | 48 tệp, 944 test, xanh 3/3 | 48 tệp, **944 passed** ×3, exit 0 |
| `npm run build` | — | exit 0; gói `index-79f5D3Ks.js` **trùng tên băm** với bản chủ dự án build trên Windows 28/10, nên mã nguồn hai nơi là một |
| `check_scope` | 104 tệp, chỉ `ui/**` | 104, ok |
| Phép cắn | 18/18 | Bộ riêng 14 phép: **13 bắt, 1 sống** |

## 3. Phép cắn của Orchestrator

| # | Đổi | Kết quả |
|---|---|---|
| U01 | `replaced` giữ nguyên `client_id` | bắt |
| U02 | 1001 nối lại không giới hạn | bắt |
| U03 | `session_stopped` không làm phiên ở trang Chuẩn bị phiên kết thúc | bắt |
| U04 | `session_stopped` không đổi trạng thái kết nối | bắt |
| U05 | "Đo lại máy" gửi `force_recalibration: false` | bắt |
| U06 | Không hiện hướng dẫn quyền micro khi `open_failed` | bắt |
| U07 | Nhãn "Đang ghi chữ để đo" của phiên **do thẻ khác bắt đầu** lấy `false` thay cho `log_text` | **sống** (N1) |
| U08 | "Chi tiết kỹ thuật" mở sẵn | bắt |
| U09 | Tải chẩn đoán không gửi token | bắt |
| U10 | Mất câu 409 riêng của tải gói lên | bắt |
| U11 | 1009 không tính là vi phạm | bắt |
| U12 | Dải cỡ chữ 0,5-3,5 | bắt (đối chiếu YAML) |
| U13 | Bảng lỗi chung thiếu `ERR_DATASET_INVALID` | bắt |
| U14 | Không thu hồi URL đối tượng sau khi tải | bắt |

## 4. Chạy thật trong Chromium (engine thật E-009b)

- **Khởi động:** fragment bị xóa khỏi địa chỉ; `localStorage` rỗng; `sessionStorage` có `lt.api`, `lt.client_id`, `lt.token`, `lt.view`.
- **Kiểm tra máy:** đường khởi động tự đo bằng đoạn mẫu thật của chủ dự án (42 s, sandbox 2 nhân), trang hiện "Mức tối thiểu", ba số đo kèm câu giải thích, lời khuyên, bảng phần cứng 11 hàng. "Đo lại máy" → hộp xác nhận → đo lại 29 s → "Đã đo xong máy", mức đổi thành "Dưới mức tối thiểu" (dao động thật của phép đo, không phải lỗi giao diện).
- **Chẩn đoán:** "Tạo gói chẩn đoán" hiện tên tệp, 6,5 KB, 6 tệp. "Tải về máy" sinh **sự kiện tải về thật** của trình duyệt; tệp lưu được mở ra: 5 nhật ký + `settings.json`, không âm thanh, 0 sự kiện có chữ, không có token. Token chỉ nằm trong query của `GET /diagnostics/download` (đúng hợp đồng E-009).
- **`replaced`:** thẻ thứ hai chép `sessionStorage` của thẻ đầu (như nhân bản thẻ). Thẻ đầu đổi `client_id` mới, vẫn "Đã kết nối".
- **409 khi gỡ gói đang dùng:** "Gói đang được dùng trong phiên. Hãy dừng phiên trước khi gỡ gói."
- **`session_stopped`:** bấm "Dừng" → trang Chuẩn bị phiên "Đã dừng phiên. 4 câu đã chốt."; trang Phụ đề "Phiên dịch đã dừng.", các dòng cuối giữ nguyên.
- **Engine tắt (1001):** "Đang nối lại / Engine đã tắt.", rồi sau các lần thử "Kết nối thất bại. Engine đã tắt. Hãy mở lại ứng dụng…".
- **Kiểm tay trên Windows** (chủ dự án, 28/10): M2 a-c (rút/cắm micro, tắt quyền micro) "thấy" cả ba; trang Kiểm tra máy đổi đúng nguồn điện khi rút sạc.

## 5. Phát hiện

| # | Mức | Nội dung | Xử lý |
|---|---|---|---|
| N1 | Nhẹ | U07 sống: không test nào khóa nhãn "Đang ghi chữ để đo" cho phiên do thẻ khác bắt đầu (nhánh đọc `GET /session/current`) | U-006 thêm test |
| N2 | Nhẹ, rủi ro chấp nhận | Khi WebSocket không nối được, **Chromium tự in** địa chỉ `ws://…&token=…` vào console của trình duyệt (3 dòng sau khi engine tắt). Đây là thông báo của trình duyệt, không phải mã giao diện. Token đi trong query là do hợp đồng (trình duyệt không cho đặt tiêu đề cho WebSocket). Lúc đó engine đã tắt nên token hết hạn; nhưng gặp 403 khi engine còn chạy thì token còn sống | Ghi backlog hợp đồng: vé ngắn hạn cho WebSocket (lấy bằng `POST` có tiêu đề token) nếu cần đóng hẳn |
| N3 | UX | Câu 404 khi đo máy ("Thiếu gói ngôn ngữ hoặc đoạn mẫu…") không nói thiếu cái gì; tên tệp chỉ nằm trong mục đóng sẵn. Câu này do plan H2 của Orchestrator viết. Biểu tượng ▲ (cảnh báo) cho việc người dùng tự dừng; "Chỉ phụ đề: tiếng anh" viết thường | Đưa vào `.plans/ui_ux_polish_backlog.md` (U-006) |
| N4 | Chấp nhận | `ViewResult` 'rejected' thêm `details?`; ESLint cho phép `document` đúng một chỗ (`createFileDownloader`) | Chấp nhận, đã ghi trong checkpoint |

## 6. Chưa kiểm

Edge trên Windows do Orchestrator tự chạy (chủ dự án đã dùng); hai thẻ hiện/ẩn thật (D3): Chromium không cửa sổ luôn `visible`.
