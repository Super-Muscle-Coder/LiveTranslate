# U-009 — thanh điều hướng co giãn và ẩn được (báo cáo, 08/11/2026)

**Kết luận:** Đạt về mã. `npm run check` x3 xanh (90 file, 1494 test), `npm run build` xanh, hợp đồng 2.0.0 không đổi. Chưa kiểm bằng mắt (hoạt ảnh, bề rộng thật, sáng/tối).

## Quyết định thiết kế
- **Bề rộng nav** = `clamp(--size-nav-min 8rem, --size-nav-share 22vw, --size-nav-basis 13.75rem)`, toàn bằng token mới/cũ trong `tokens.css`; nhãn và tên ứng dụng cắt bằng dấu ba chấm.
- **Ngưỡng "rất hẹp": 40rem** (~640 px), hằng `DRAWER_QUERY` trong `AppShell.tsx` (media query không đọc được token; CSS chỉ theo `data-mode`). Dưới ngưỡng: nav là ngăn kéo (`position:absolute`, trượt bằng `transform`), mặc định ẩn, có lớp phủ; `Esc`, bấm lớp phủ hoặc chọn một mục thì đóng. Trên ngưỡng: nav đẩy trang (trượt bằng `margin-inline-start`), mặc định hiện, chọn mục không đóng, `Esc` không ẩn. Qua ngưỡng khi đang mở thì lấy lại mặc định của bề rộng mới.
- **Hành vi "nav nhảy lên đầu trang khi hẹp" (flex-wrap) đã bỏ** vì mâu thuẫn với trượt/ngăn kéo.
- **Ẩn** = `inert` trên khung nav ngay lập tức (không Tab, không đọc được; không ảnh hưởng hoạt ảnh). Tiêu điểm: ẩn → nút nổi góc trên-trái; hiện → nút trong đầu nav; `Esc`/lớp phủ/chọn mục → nút nổi.
- **Hai nút "sinh đôi"** (trong đầu nav và nút nổi) cùng `aria-label` `nav.toggle` (vi "Thanh điều hướng", en "Navigation bar"), `aria-expanded`, `aria-controls`. Nút trong đầu nav **nằm ngoài thẻ `<nav>`** (đè lên đầu bên phải) để các test hiện có đếm nút trong nav giữ nguyên, không phải nới.
- Trạng thái chỉ ở React state; không `localStorage`, không trường cài đặt. **Tồn đọng nếu chủ dự án muốn:** nhớ ẩn/hiện qua lần tải lại cần trường cài đặt = đổi hợp đồng.
- Hoạt ảnh `transition` (không `@keyframes`), tắt trong `prefers-reduced-motion`; `motion_budget` vẫn xanh.

## Tệp
Sửa: `ui/src/kit/components/AppShell/AppShell.{tsx,module.css}`, `SideNav/SideNav.{tsx,module.css}`, `Icon/Icon.tsx` (thêm `menu`, `chevron-left`), `kit/index.ts` (export + khối checkpoint), `kit/tokens/tokens.css`, `screens/layouts/main_layout/MainLayout.tsx`, `logic/shared/i18n/texts_{vi,en}.ts` (+`nav.toggle`).
Thêm: `ui/src/tests/nav_u009.test.tsx` (12 test), `results/ui/u009_check_1..3.txt`, `u009_build.txt`, báo cáo này. Không xóa.

## npm run check x3
Mỗi lần: exit 0, `Test Files 90 passed (90)`, `Tests 1494 passed (1494)` (trước phiên: 1482). Lần chạy đầu (trước khi chuyển nút ra ngoài `<nav>`) đỏ 5 test cũ vì đếm nút trong nav; sửa bằng thiết kế, không sửa test cũ.

## Phép cắn (trên nav_u009)
Bỏ `inert` → 6 test đỏ; `Esc` sai khóa → 1 đỏ; bỏ đóng khi chọn mục (ngăn kéo) → 1 đỏ; bỏ `transition:none` ở reduced-motion → 1 đỏ; bỏ chuyển tiêu điểm → 1 đỏ; làm `ACTIVATED_BY_SPACE` mất tác dụng → test Space đỏ. Đã khôi phục từng lần. **Lưu ý:** phép cắn chạy trước khi chuyển nút trong ra ngoài `<nav>`; các đường mã được cắn không đổi, nhưng không chạy lại sau chuyển.

## check_scope
`check`: `ok: true`, U-009: 15 tệp, ngoài làn 0, cấm 0, vùng Orchestrator 0. (Không có `snapshot` chụp trước phiên, nên chỉ đối chiếu theo `git status`.) Quét `localStorage`: mã mới không có.

## Chưa kiểm
Cảm giác hoạt ảnh trượt; bề rộng thật ở 320-640 px; chủ đề sáng/tối của nút nổi và lớp phủ; nút trong đầu nav đè đúng vị trí ở mọi bề rộng; Tab/trình đọc màn hình thật (jsdom không tính `inert`); trong ngăn kéo bấm nút nổi khi chuyển giữa hai chế độ lúc đang đổi cỡ cửa sổ. Test phím Space kiểm qua `listenKeyAction`, chưa qua trang Phiên thật.

## Sửa lệch dọc (chủ dự án kiểm tay, 08/11)
**Triệu chứng:** nội dung trang tụt xuống ~1 cm khi nav ẩn.
**Nguyên nhân gốc (đã đọc CSS, chưa đo bằng mắt):** `AppShell.module.css` có `.main { padding: var(--space-xl) ... }` (đệm trên 2rem) và lớp phụ `.mainClear { padding-block-start: calc(var(--size-touch-small) + var(--space-sm)) }` chỉ được gán cho `<main>` khi nav ẩn (`className={canHide && !open ? ... mainClear : main}`). Đệm trên khác nhau giữa hai trạng thái nên toàn bộ nội dung nhảy dọc khi chuyển. Lỗi có cả ở chế độ đẩy và ngăn kéo (cùng lớp).
**Sửa:** bỏ `.mainClear`; `.main` luôn có đệm trên `calc(var(--size-touch-small) + var(--space-sm))` (đủ chừa chỗ cho nút nổi), một giá trị cho cả hai trạng thái; `<main>` luôn `className={styles.main}`. Nút nổi `.outerToggle` đổi từ `position: absolute` sang `position: fixed` (ngoài luồng, không trôi theo cuộn, không đẩy nội dung). Khi chuyển trạng thái chỉ còn chiều ngang đổi. Hệ quả: khi nav hiện, đệm trên của trang cũng bằng giá trị này (lớn hơn trước ~0,25 rem), nhất quán hai trạng thái.
**Test:** `nav_u009.test.tsx` thêm "no vertical jump": `.outerToggle` có `position: fixed|sticky`; `.main` có đệm dạng `calc(` ; không còn `mainClear`; `className` của `<main>` giống nhau trước và sau khi bấm; nút nổi không nằm trong `<main>`.
**Phép cắn:** đổi `fixed` thành `relative` → đỏ; thêm lại `.mainClear` → đỏ; đưa đệm `.main` về `var(--space-xl)` → đỏ; khôi phục → 13/13 xanh.
**Kết quả:** `npm run check` x3 xanh, `build` xanh (nhật ký ghi đè; số test ở dòng tổng của từng tệp).
**Chưa kiểm:** chủ dự án nhìn lại bằng mắt (không còn nhảy dọc ở hai chế độ; nút nổi không che tiêu đề trang; đệm trên lúc nav hiện có chấp nhận được).
