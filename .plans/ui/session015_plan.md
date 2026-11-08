# Plan phiên 015 — ui, TRÊN MÁY (U-009: thanh điều hướng co giãn và ẩn được)

Soạn: Orchestrator, 08/11/2026 · Bản 1.0 · Hợp đồng 2.0.0, **không đổi** · Làn U-009 (`.plans/lanes/wave33.toml`) · Ước 2-3 giờ · Trên máy. **Điều kiện mở:** U-008 đã commit; `git status --short` trống; chụp `snapshot`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6), skill `iwca-implementation`, `.plans/ui/session014_plan.md` (mẫu báo cáo).

## Nguồn gốc
Chủ dự án kiểm lại D-2 (08/11, web): giao diện hội thoại sau U-008 "dễ dùng hơn hẳn". Còn một điều chưa ưng: thanh điều hướng bên trái (1) không co theo khi thu nhỏ cửa sổ theo chiều ngang, (2) không ẩn đi được; cửa sổ phụ đề cần phần chỗ đó để đọc rõ hơn. Chủ dự án đã duyệt hướng: nav co giãn linh hoạt, không cỡ cố định, và trượt về trái để ẩn, trang hiển thị trượt sang lấp chỗ trống.

## Dữ kiện đã đọc trong mã (08/11)
- `ui/src/kit/components/AppShell/AppShell.tsx` + `.module.css`: `display:flex; flex-wrap:wrap`, `main` là `flex: 999 1 var(--size-main-basis)`; khi hẹp thì nav **xuống trên đầu** trang (không co).
- `ui/src/kit/components/SideNav/SideNav.tsx` + `.module.css`: `flex: 1 1 var(--size-nav-basis)`, nút chữ + biểu tượng, `aria-current`, tên ứng dụng ở trên.
- Dùng ở `ui/src/screens/layouts/main_layout/MainLayout.tsx`; test ở `ui/src/tests/kit_components_u006a.test.tsx`, `kit_components_u006b.test.tsx` (và test màn hình có thể dùng nav).
- Phím tắt `Space`/`1-9` của hội thoại (`listen_keys.ts`) bỏ qua khi tiêu điểm ở nút khác: nút ẩn/hiện mới **không được làm hỏng** điều đó (Space trên nút ẩn/hiện kích hoạt nút, còn ở ngoài vẫn là phím tắt).

## Việc
1. **Co giãn theo cửa sổ**: bề rộng nav **mượt theo cửa sổ** (ví dụ `clamp(min, X%, max)` bằng token), không cỡ cố định; chữ nhãn cắt bằng dấu ba chấm khi hẹp (không tràn, không xuống dòng làm cao bất thường); tên ứng dụng cũng cắt; không cuộn ngang trang ở bất kỳ bề rộng nào từ ~ 320 px trở lên. Bỏ hành vi "nav nhảy lên đầu trang khi hẹp" nếu nó mâu thuẫn với phần 2 (nêu quyết định trong báo cáo).
2. **Ẩn/hiện bằng nút**:
- Một nút bật/tắt (biểu tượng mũi tên hoặc "menu"; thêm biểu tượng vào kit nếu thiếu) có `aria-label` thật (khóa i18n vi + en), `aria-expanded`, `aria-controls` trỏ tới nav. Khi nav **hiện**: nút nằm trong đầu nav. Khi nav **ẩn**: nút vẫn thấy được, nhỏ, ở góc trên-trái của trang (không che nội dung quan trọng, nằm trong vùng đệm trên của `main`).
- Ẩn = nav **trượt về bên trái** (hoạt ảnh ngắn ~ 200 ms), vùng trang **trượt sang lấp chỗ trống** (không để khoảng trắng). Tôn trọng `prefers-reduced-motion` (không hoạt ảnh).
- Nav ẩn thì **không vào được bằng Tab** và không đọc được bằng trình đọc màn hình (`inert`/`hidden` sau khi hoạt ảnh xong, không phá hoạt ảnh); khi ẩn/hiện, tiêu điểm về nút bật/tắt hoặc mục đang chọn hợp lý (không rơi vào `body`).
- Cửa sổ **rất hẹp** (mặc định ẩn ở dưới một ngưỡng hợp lý, chọn bằng token/container query, nêu trong báo cáo): mở nav thì nó **phủ lên** trang (ngăn kéo), `Esc` và bấm vào vùng trang bên ngoài đóng lại, chọn một mục thì đóng. Cửa sổ rộng: mở nav đẩy trang. Không để hai chế độ tranh nhau.
- Chọn một mục khi ở chế độ ngăn kéo thì đóng; ở chế độ đẩy thì giữ nguyên.
3. **Trạng thái ẩn/hiện** giữ **trong bộ nhớ của trang** (React state) và chọn mặc định theo bề rộng; **không** `localStorage`, **không** thêm trường vào cài đặt (hợp đồng không có; nhớ qua lần tải lại là yêu cầu đổi hợp đồng, **không làm**; ghi vào báo cáo như tồn đọng nếu chủ dự án muốn).
4. **Giữ nguyên** thứ tự mục, `aria-current`, biểu tượng, hành vi chọn trang, `isEnabled`, phím tắt Space/1-9, trang Phiên khi nav ẩn (phụ đề dùng được toàn bề rộng).
5. **Test** (jsdom không đo bố cục, nên kiểm bằng trạng thái và thuộc tính): nút bật/tắt đổi `aria-expanded`; nav ẩn có `inert`/`hidden` (không Tab tới được) và hiện lại thì có; tiêu điểm sau khi ẩn/hiện; `Esc` và bấm ngoài đóng ngăn kéo; chọn mục ở ngăn kéo đóng; ở chế độ đẩy không đóng; `prefers-reduced-motion` tắt hoạt ảnh (kiểm lớp/CSS); Space trên nút bật/tắt không kích hoạt phím tắt chọn lượt nghe, Space ở ngoài vẫn là phím tắt; tên khóa i18n vi/en cân; các test nav cũ còn xanh (không nới).

## Kiểm
`npm run check` **x3**, nhật ký thô `results/ui/u009_check_1..3.txt`; `npm run build` → `results/ui/u009_build.txt`; quét `localStorage` (không); **phép cắn** mỗi nhóm hành vi (ít nhất một test đỏ khi phá, khôi phục); `check_scope ... check`. Khối checkpoint ở mọi tệp mã sửa.

## Giao
`results/ui/u009_report.md`: kết luận một dòng; quyết định thiết kế (ngưỡng, hành vi nav-trên-đầu cũ); tệp thêm/sửa/xóa; `npm run check` x3 (dòng tổng); phép cắn; `check_scope`; **chưa kiểm** (cảm giác hoạt ảnh, bề rộng thật, chủ đề sáng/tối: do chủ dự án nhìn). Không `git add/commit/push`.

## Không làm
Không sửa `.contracts/ .docs/ .plans/ .reviews/ .claude/ CLAUDE.md engine/ bench/ packaging/ scripts/` và tệp `results/` cũ. Không đổi hợp đồng, không thêm trường cài đặt, không `localStorage`, không thư viện mới. Không đổi nội dung các trang. Không nới test.

## Dừng và báo khi
Muốn nhớ trạng thái qua lần tải lại (cần trường cài đặt = đổi hợp đồng); một test hiện có không thể giữ xanh mà không nới khẳng định.
