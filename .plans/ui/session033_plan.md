# Plan phiên 033: ui, TRÊN MÁY (U-026: thay chữ "Live Translate" trên thanh điều hướng bằng logo, đổi màu theo giao diện)

Mã: U-026 (v5, đợt 96b, chạy song song với B-024b) · Soạn: Orchestrator, 28/11/2026 · Hợp đồng **2.8.0** (không đổi) · Làn U-026 (`.plans/lanes/wave96b.toml`).

**Yêu cầu của chủ dự án (28/11):**
- Thay dòng chữ "Live Translate" ở đầu thanh điều hướng bằng logo.
- Chế độ sáng: logo màu xanh, như hiện tại.
- Chế độ tối: logo màu trắng sáng, để không chìm vào nền.

Không chạy test engine và không mở app đã cài trong phiên.

## Đọc trước

- `CLAUDE.md`
- skill `iwca-implementation`
- `ui/README_dev.md`
- `.plans/v5/brand/README.md`, đặc biệt mục "Bổ sung 28/11"
- `.plans/v5/ui_theme_v5.md`
- `ui/src/screens/layouts/main_layout/MainLayout.tsx` (đang gọi `SideNav title="Live Translate"`)
- `SideNav` trong `kit`
- `kit/tokens/tokens.css`
- `results/ui/u025_report.md` (băm `ui/dist` mốc)

## Mốc

1723 passed. Lint, lint:style, lint:deps và build đều exit 0.

## Việc

1. **Tài sản ảnh.**
   - Chép `.plans/v5/brand/livetranslate_mark_blue_128.png` vào `ui/src/kit/` (thư mục tài sản của kit theo đúng quy ước hiện có), để Vite gom vào bản dựng. Không dùng CDN, không dùng đường dẫn tuyệt đối.
   - Nếu cách làm ở bước 2 cần thêm tệp trắng thì chép thêm `livetranslate_mark_white_128.png`.
2. **Thành phần logo trong kit** (ví dụ `BrandMark`). Cách đề xuất:
   - Một phần tử dùng `mask-image` là logo, nền tô bằng token mới `--color-brand-mark`. Token này khai trong `tokens.css` cho từng giao diện: sáng `#207CC7`, tối `#FFFFFF`. Như vậy logo tự đổi màu theo Sáng / Tối / Theo Windows mà không cần JavaScript.
   - Không viết cứng màu trong component (K9 / quy tắc màu của U-022).
   - Nếu `mask-image` không chạy trên WebView2 hoặc trình duyệt mục tiêu (Edge/Chromium vẫn hỗ trợ, có tiền tố `-webkit-mask-image`), dùng phương án hai `<img>` đổi qua thuộc tính giao diện. Phải ghi lý do.
3. **Đưa logo vào `SideNav`.**
   - `SideNav` nhận phần đầu là logo thay cho chuỗi `title`.
   - Tên truy cập vẫn là "Live Translate": `role="img"` kèm `aria-label`, hoặc chữ ẩn cho trình đọc màn hình.
   - Cỡ logo khớp chiều cao vùng tiêu đề hiện tại, khoảng 28–32 px. Căn giữa theo trục của các nút điều hướng (bài học U-021).
   - **Khi thanh điều hướng thu gọn**, logo vẫn hiện và không bị cắt.
   - Nếu `title` chỉ dùng ở một chỗ thì bỏ prop này, thay bằng một prop logo có kiểu rõ ràng. Không để hai đường song song.
4. **Test.**
   - Logo hiện, có tên truy cập "Live Translate", và chữ "Live Translate" không còn hiện ra dưới dạng chữ thường.
   - `tokens.css` có `--color-brand-mark` ở cả hai giao diện, với đúng hai giá trị trên.
   - Bản dựng chứa tệp ảnh, kiểm `dist/assets`.
   - Thanh điều hướng thu gọn vẫn có logo.
   - Sửa các test cũ đang tìm chữ "Live Translate" (ví dụ `app_root.test.tsx`, `u006e.test.tsx`) để tìm theo tên truy cập. Kỳ vọng không đổi về nghĩa ("tên ứng dụng hiện ở đầu thanh"). Ghi từng test đã sửa vào báo cáo kèm lý do.
5. **Kiểm bằng mắt trên bản web.**
   - Mở chế độ web, chụp 4 trạng thái: sáng, tối, thu gọn sáng, thu gọn tối. Ảnh lưu **ngoài kho**, ở `E:\LiveTranslate_work\u026_screens\`.
   - Không đưa ảnh vào kho. Báo đường dẫn để chủ dự án xem.
6. **Kiểm cuối ×3.** Chạy lần lượt test, lint, lint:style, lint:deps và build. Chạy với `NO_COLOR=1` để log dễ đọc. Log ghi ở `results/ui/u026_*`. Ghi băm `ui/dist` mới.

## Giao

`results/ui/u026_report.md`, gồm:
- cách làm (mask hay hai ảnh) và lý do;
- danh sách tệp đã đụng;
- các test mới và test đã sửa;
- đường dẫn ảnh chụp;
- kết quả kiểm ×3 và mtime;
- băm `dist`;
- mục **chưa kiểm**;
- khối checkpoint (`kit/index.ts`, `main.tsx` nếu có đổi).

## Không làm

- Chỉ ghi `ui/**`, `results/ui/u026_*` và `E:\LiveTranslate_work\u026_screens\`.
- Không đổi màu hay token có sẵn, không đổi i18n (trừ khi cần thêm một khóa cho tên truy cập; khi đó phải có ở cả hai tệp ngôn ngữ).
- Không sửa favicon.
- Không `git add`, `git commit` hay `git push`. Không ghi đè log. Không xóa test.

## Dừng và báo khi

- Cần đổi bố cục thanh điều hướng ngoài phần đầu.
- Một test phải đổi **nghĩa** của kỳ vọng mới qua được.
