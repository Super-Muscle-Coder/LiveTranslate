# U-020 báo cáo (ui, wave 85)

## Mốc trước khi sửa
Mốc U-019B: 1681 passed. Sau khi sửa code, trước khi thêm test: 1681 passed (chỉ bổ sung fake của test cũ).

## Token mới (`ui/src/kit/tokens/tokens.css`)
| Token | Sáng | Tối |
|---|---|---|
| `--color-selected-fill` | `#3164a3` | `#2f6db5` |
| `--color-on-selected` | `#fffcf4` | `#fcfbf7` |
| `--color-nav-rule` | `rgb(49 100 163 / 45%)` | `rgb(255 255 255 / 35%)` |
| `--color-slider-track` | `#c3cbd3` | `#364457` |
| `--color-slider-fill` | `#3164a3` | `#2f6db5` |
| `--color-slider-thumb` | `#3164a3` | `#fcfbf7` |
| `--base-nav-toggle` / `--size-nav-toggle` | 2,925 rem (1,3 × 2,25) | cùng |
| `--base-nav-toggle-icon` / `--size-nav-toggle-icon` | 1,625 rem (1,3 × 1,25) | cùng |
| `--border-width-nav-rule` | 1 px | cùng |
| `--size-slider-track`, `--size-slider-thumb` | 0,375 rem, 1,25 rem | cùng |

Độ dày đường kẻ và độ mờ (nằm trong màu) chỉnh được ở token.

## Tương phản (test `u020_selected_nav_slider.test.ts`)
Chữ trên ô lapis ≥ 4,5 cả hai chế độ (đo ở test; tối 4,63 theo findings). Ô lapis so với nền dưới ≥ 3 (tối: khung và thanh điều hướng; sáng: nền trang và thanh điều hướng). Đường kẻ có ở hai chế độ. Thanh trượt tối: rãnh không trắng, phần tô ≥ 3 so với khung. Số chính xác: chạy test.

## Component đã sửa
`SegmentedControl` (thumb, không ring, hover ô chưa chọn có nền riêng), `ChoiceToggles` (`.on`), `SideNav` (`.active`, biểu tượng, tiêu đề căn đầu dòng, đường kẻ dưới hàng đầu), `AppShell` (hai nút cùng `inset-block-start`, cùng cỡ `--size-nav-toggle`, biểu tượng theo token, lề trên `main` tính lại), `Slider` (rãnh, phần tô qua biến `--fill`, núm vẽ bằng token; focus và disabled giữ).

## Luồng tự kiểm gói
- `use_app_startup.ts`: sau kết nối ok gọi `managePacks.autoVerify()` một lần, không chờ.
- `manage_packs_ui/services.ts`: giữ trạng thái kiểm trong logic cho cả phiên trang. Gói có bản ghi riêng thì hiện bản ghi đó; gói chưa có bản ghi theo đợt kiểm cuối: đang chạy → "Đang kiểm…", lỗi → "Không kiểm được", xong mà không nêu gói → "Chưa kiểm".
- Nhập gói: đặt "Chưa kiểm" cho gói đó, không gọi `verify`. Xóa gói: bỏ khỏi bảng, không gọi `verify`. Gói khác giữ kết quả.
- Lỗi: bảng ghi "Không kiểm được" và hiện thông báo; nút "Kiểm tra gói" kiểm lại.
- `autoVerify` có cờ một lần nên nối lại không kiểm lại. Dùng đúng `POST /packs/verify`; không đổi hợp đồng.
- `PackListView` thêm `checkFailed` (kiểu của ui, không phải kiểu hợp đồng).

## Test
- Toàn bộ ui ×3 sau lần sửa cuối: **1705 passed** mỗi lần (103 file). Lint (tsc, eslint, check_deps, stylelint) sạch. `npm run build` sạch.
- Test mới: 24 (15 giao diện/CSS, 8 tự kiểm gói, 1 khởi động).
- Phép cắn (sửa tạm, chạy test liên quan, hoàn lại):
  1. ô đang chọn quay về `--color-segment-selected` → 1 test hỏng;
  2. bỏ `autoVerify` khi mở app → 1 test hỏng;
  3. nhập gói gọi lại kiểm → 2 test hỏng.
- Log: `results/ui/u020_final_lint.log`, `u020_final_run_1..3.log`, `u020_final_build.log` (các log `u020_lint.log`, `u020_run_*.log`, `u020_build.log` là lần chạy trước khi sửa kiểu test; giữ nguyên, không ghi đè).

## mtime
Tệp mã sửa cuối: `u020_auto_verify.test.ts` 11:59:29 (25/11). Log cuối cùng cũ nhất của đợt cuối: lint 11:59:52; run 12:00:29, 12:01:05, 12:01:40; build 12:01:48. Tất cả log mới hơn mọi tệp đã sửa.

## Chưa kiểm
- Ảnh chụp 1366×768 (hai chế độ, Mở phiên, Cài đặt › Nâng cao, thanh điều hướng mở/đóng, thanh trượt): **chưa chụp**, cần engine thật và mắt chủ dự án.
- Căn hàng hai nút và đường kẻ chỉ kiểm bằng CSS/token, chưa nhìn trên trình duyệt; chế độ `drawer` cũng chưa nhìn.
- Thanh trượt Firefox (`::-moz-*`) chưa thử; WebView2/Chromium dùng `::-webkit-*`.
- Tự kiểm với engine thật (thời gian, nhiều gói) chưa chạy.
