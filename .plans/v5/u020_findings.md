# Ghi nhận nghiệm thu web U-019B và đối chiếu mã, 25/11/2026

Chủ dự án thử bản web ngày 25/11/2026. Orchestrator đọc mã `ui/src` để tìm nguyên nhân từng hiện tượng.

## 1. Nút đang chọn mờ, gần như không nhận ra ở chế độ tối

**Nguyên nhân trong mã:**

| Nơi | Token dùng | Tối | Sáng |
|---|---|---|---|
| `SegmentedControl` (Một chiều/Hội thoại, Sáng/Tối/Hệ thống, ngôn ngữ giao diện) | `--color-segment-selected` | `#253041`, trùng một bậc bề mặt của thang nền | `#dee2e2`, xám nhạt |
| `ChoiceToggles` | `--color-segment-selected`, viền `--color-accent-text` | | |
| `SideNav` (Mở phiên/Cài đặt) | `--color-surface-selected` | `#1d2838`, một bậc bề mặt | `#fdfaf3`, gần trắng |

Ô đang chọn chỉ khác nền **một bậc bề mặt**, nên không mang nghĩa "đang chọn".

**Phương án:** thêm token `--color-selected-fill` (lapis) và `--color-on-selected` (chữ ngà/trắng), áp cho cả ba component.

Tương phản đo được:

| Màu lapis | Chữ ngà trên nền lapis | Nền lapis so với khung tối | Nền lapis so với nền sáng |
|---|---|---|---|
| `#26619C` (lapis thương hiệu) | 5,63 | **2,58**, dưới 3:1 | 5,63 |
| `#3164a3` (lapis của bộ chỉnh) | 5,29 | 2,74, dưới 3:1 | 5,29 |
| `#2f6db5` (lapis nâng một nấc) | 4,63 | **3,13** | 4,63 |

Đề xuất: chế độ sáng dùng `#3164a3`; chế độ tối dùng `#2f6db5`, hoặc `#26619C` kèm viền lapis-light đã có (`--color-accent-edge`). Test tương phản phải phủ cả cặp chữ/nền lapis và cặp nền lapis/khung.

## 2. Nút Mở rộng và Thu gọn lệch hàng, nhỏ

**Nguyên nhân trong `AppShell.module.css`:**
- `.outerToggle` (Mở rộng, biểu tượng ba gạch) là `position: fixed`, đặt ở `inset-block-start: var(--space-xs)`.
- `.innerToggle` (Thu gọn, mũi tên) là `absolute`, đặt ở `inset-block-start: var(--space-lg)`. Hai nút lệch nhau đúng khoảng chênh `space-lg − space-xs`.
- Cả hai cỡ `--size-touch-small`.
- Tiêu đề `.title` của `SideNav` căn giữa, có lề hai bên.

**Phương án:**
- Hàng đầu của thanh điều hướng gồm tiêu đề căn **đầu dòng** và nút Thu gọn ở cuối hàng, cùng đường cơ sở với nút Mở rộng khi thanh đóng. Dùng chung một token vị trí cho cả hai.
- Hai nút to thêm khoảng 30%: token mới `--size-nav-toggle`, gồm cả kích thước biểu tượng.
- Một đường kẻ mảnh dưới hàng đầu, ngăn với các nút trang. Chế độ sáng màu lapis, chế độ tối màu trắng. Độ mờ để chủ dự án chỉnh sau.

## 3. Trạng thái gói ngôn ngữ chỉ đổi khi bấm "Kiểm tra gói"

**Nguyên nhân:**
- `use_app_startup.ts` chỉ kết nối engine rồi gọi `checkMachine.ensureProfile()`. Không gọi `verify`.
- `manage_packs_ui.verify()` chỉ chạy khi bấm nút.
- Mở phiên thành công hay thất bại đều không cập nhật bảng gói.
- Hợp đồng có `POST /packs/verify` (`verify_installed`): engine băm lại tệp của mọi gói đã cài.
- Hợp đồng **không có** điểm giao tiếp nạp sẵn mô hình. Mô hình chỉ được nạp khi `begin_recognition`/`begin_translation` chạy, tức lúc mở phiên.

**Phương án A (chỉ ui, không đổi hợp đồng):**
1. Mở app xong, khi đã kết nối, tự gọi `verify` **một lần, chạy nền**. Bảng gói hiện "Đang kiểm…" rồi kết quả. Không chặn việc mở phiên.
2. Sau nhập hoặc xóa gói thì tự kiểm lại.
3. Mở phiên **thành công**: các gói phiên dùng được đánh dấu "đã nạp trong phiên" (chỉ dùng trường hợp đồng đã có). Mở phiên **thất bại do gói**: đánh dấu gói lỗi kèm thông điệp. Nếu hợp đồng không cho biết phiên dùng những gói nào, kiểm lại toàn bộ sau khi phiên mở hoặc lỗi.
4. Nút "Kiểm tra gói" vẫn còn để kiểm lại bằng tay.

**Phương án B (nạp sẵn mô hình khi mở app):** cần hợp đồng mới (điểm giao tiếp nạp sẵn) và phiên engine.
- Lợi: mở phiên gần như tức thì.
- Hại:
  - app giữ khoảng 1–2,4 GB RAM ngay cả khi không dùng (số đo E-030 một làn đến ba làn); máy 8 GB chịu thiệt;
  - mở app chậm hơn;
  - phải đoán trước người dùng sẽ mở cấu hình ngôn ngữ nào.

**Chủ dự án quyết.**

## 4. Lỗi đã biết từ U-019B
Thanh trượt cỡ chữ ở chế độ tối: phần chưa tô hiện màu trắng.

**Nguyên nhân:** `Slider` dùng `<input type=range>` của trình duyệt với `accent-color`. Phần rãnh chưa tô do trình duyệt tự vẽ theo `color-scheme`. Trong token không đặt `color-scheme` cho từng chế độ, nên trình duyệt vẽ rãnh sáng.

**Phương án:** đặt `color-scheme: dark` hoặc `light` theo `data-theme`. Thanh cuộn, ô chọn và hộp tick của trình duyệt cũng đi theo. Nếu vẫn chưa đẹp thì tự vẽ rãnh bằng token.
