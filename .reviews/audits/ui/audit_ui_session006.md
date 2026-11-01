# Audit U-006a (phiên ui 006) — 01/11/2026

**Kết luận: Đạt có điều kiện.** Hai điều kiện đo lại (mục 4) và ba điểm chuyển sang U-006b (mục 5).

## 1. Đối chiếu plan
- Q1-Q10 được làm đúng chữ plan (đọc mã `app_root.tsx`, `navigation.ts`, `layer_configs.ts`, `SessionPage`, `use_session.ts`, `index.html`, token). `enabledPages` ở `LAYER_CONFIGS` → Main → `AppRoot`; `goTo` từ chối trang ẩn; `isEnabled` có; hai hook cũ dùng lại, không sao chép; không `localStorage`; phông hệ thống, không tải ngoài (`index.html` sạch).
- Hai chỗ lệch chữ plan đều đã được báo và hợp lý: (1) cửa sổ đánh dấu cuộn tự động chỉ che chiều không đi lên (`FollowScroll`): đọc mã, vẫn chỉ dựa vào vị trí cuộn, giải quyết đúng lỗi "chữ tạm làm mới cửa sổ nên không thoát được"; (2) `ThemeScope` phát `data-theme="system"`.
- Ghi chú nhỏ: `Select` đóng bằng `blur`; kéo thanh cuộn của một danh sách dài sẽ đóng nó. Hai danh sách hiện có ngắn nên không ảnh hưởng.

## 2. Tự chạy lại (chủ dự án chạy trên máy dự án, Orchestrator đối chiếu)
- `npm run check` ×3: **61 tệp, 1098 test**, xanh cả ba lần (14:22, 14:23, 14:23). Khớp báo cáo.
- `npm run build`: xanh (css 29,67 kB, js 382,83 kB), khớp báo cáo.

## 3. Nhìn giao diện thật (engine thật, `--mode web`, trình duyệt tích hợp, 01/11 14:30)
| Kiểm | Kết quả |
|---|---|
| 1280×800 | Thanh trái + hai thẻ cạnh nhau + bảng phụ đề lấp phần còn lại; không cuộn trang. Đúng thiết kế |
| 900×800 | Hai thẻ xếp chồng, bảng phụ đề vẫn lấp; không thanh cuộn ngang (scrollWidth = 900) |
| 1920×1080 | Nội dung giãn đủ, không còn dải trống hai bên |
| Chữ 150% (đặt cỡ chữ gốc 24px) ở 900×700 | Thanh trái xếp lên trên, mọi thứ xuống hàng, không thanh cuộn ngang (886 ≤ 900); trang cuộn dọc |
| Phông thực dùng | `"Segoe UI Variable", "Segoe UI", system-ui` (không tải ngoài) |
| Danh sách thả | Mở, hiện dấu ✓ ở mục đang chọn; ↓ + Enter đổi mục |
| Bắt đầu | "Đang khởi động…" (vòng xoay, khóa) → "Dừng" + huy hiệu "Đang chạy: …" + "Đang nghe. Hãy bắt đầu nói."; **không tự chuyển trang** |
| Dừng | Nút trở lại "Bắt đầu"; câu "Phiên dịch đã dừng." |
| Tab (vai trò) | `combobox "Chọn micro"`, `combobox "Chọn chiều dịch"`, nút có tên truy cập đủ |

Không chạy được trong phiên này: tự cuộn theo giọng nói thật (không có lời nói), khối micro bị chặn thật, 2560 px, WebView2, Windows 10 (ghi "chưa kiểm"; hành vi cuộn dựa vào test kit_follow_scroll (a)-(h) và phép cắn của agent).

## 4. Điều kiện
1. `check_scope --lanes-file .plans\lanes\wave18.toml check` do chủ dự án chạy và dán (chưa dán).
2. Quét URL ngoài trong `dist` **chưa hợp lệ**: lệnh `findstr` đã dùng (`https\?://`) không hỗ trợ `\?` trong `findstr`, nên kết quả rỗng không có giá trị. Chạy lại bằng PowerShell (lệnh trong phiên).

## 5. Chuyển sang U-006b (không chặn commit U-006a)
- **F-1 trùng thông tin khi dừng phiên:** hai câu cùng nói phiên đã dừng ("Phiên dịch đã dừng." trong thẻ Micro và "Đã dừng phiên. 0 câu đã chốt." trong thẻ Chiều dịch). "0 câu đã chốt" là thông tin kỹ thuật. Giữ một câu, bỏ số đếm.
- **F-2 "Đang nghe. Hãy bắt đầu nói." nằm trong thẻ Micro dưới dạng khung riêng**, trùng ý nhãn trạng thái cạnh nút Dừng; thiết kế chỉ có một chỗ ("Đang nghe" cạnh Dừng). Thông báo mức `info` mặc định không cần khung.
- **F-3 Nhãn lựa chọn chiều dịch "Chỉ phụ đề: tiếng anh"** viết thường (A3, đã có trong U-006b).
- Ghi nhận (không lỗi): bảng phụ đề trắng khi cài đặt đang là "Sáng" (máy thử đang lưu "Sáng"); mặc định "Theo hệ thống" sẽ trắng trên hệ thống sáng, đúng Q4.
