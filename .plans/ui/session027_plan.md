# Plan phiên 027: ui, TRÊN MÁY (U-020: vá giao diện sau nghiệm thu web U-019B)

Mã: U-020 (v5, giao diện) · Soạn: Orchestrator, 25/11/2026 · Hợp đồng **2.8.0** · Làn U-020 (`.plans/lanes/wave85.toml`).

**Căn cứ:**
- chủ dự án nghiệm thu bản web ngày 25/11/2026;
- nguyên nhân từng hiện tượng đã đối chiếu với mã ở `.plans/v5/u020_findings.md` (**đọc trước**);
- chủ dự án đã chốt: (a) lapis chế độ tối là `#2f6db5`, không viền; (b) chỉ sửa ui, không nạp sẵn mô hình.

## Đọc trước

- `CLAUDE.md`;
- skill `iwca-implementation`;
- `.plans/v5/u020_findings.md`;
- `results/ui/u019b_report.md`;
- `ui/src/kit/tokens/tokens.css`;
- các component `SegmentedControl`, `ChoiceToggles`, `SideNav`, `AppShell`, `Slider`;
- `ui/src/screens/use_app_startup.ts`;
- `logic/workflows/manage_packs_ui`;
- hợp đồng 2.8.0: `verify_installed` (`POST /packs/verify`), `pack_check_report`.

## Việc

0. **Mốc trước khi sửa:** toàn bộ test ui một lần, cộng `npm run build`. Mốc của U-019B là 1681 passed.
1. **Ô đang chọn dùng màu lapis.**
   - Token mới `--color-selected-fill`: chế độ sáng `#3164a3`, chế độ tối `#2f6db5`. Token `--color-on-selected` cho chữ và biểu tượng trên ô đó: ngà hoặc trắng, theo kết quả đo tương phản.
   - Áp cho `SegmentedControl` (cả `.thumb`), `ChoiceToggles` (`.on`) và `SideNav` (`.active`, cùng biểu tượng của nó). **Không viền** quanh ô đang chọn.
   - Ô chưa chọn giữ như hiện nay.
   - Hover của ô chưa chọn không được trông giống ô đang chọn.
   - Ô đang chọn mà bị tắt (`disabled`) vẫn phân biệt được với ô chưa chọn.
2. **Hàng đầu thanh điều hướng.**
   - Tiêu đề "Live Translate" căn **đầu dòng**, nút Thu gọn ở cuối cùng hàng.
   - Hàng này thẳng hàng với nút Mở rộng (khi thanh đóng) ở cùng mốc trên và cùng đường giữa.
   - Hai nút dùng chung một token vị trí. Thôi để `.outerToggle` theo `space-xs` còn `.innerToggle` theo `space-lg`.
   - Cỡ hai nút và biểu tượng tăng khoảng **30%** bằng token mới `--size-nav-toggle` (và cỡ biểu tượng tương ứng), để chủ dự án chỉnh sau.
   - Một **đường kẻ mảnh** dưới hàng đầu, ngăn với các nút trang: chế độ sáng màu lapis, chế độ tối màu trắng. Độ dày và độ mờ là token, mặc định 1 px, độ mờ nhẹ.
   - Chế độ thanh trượt ra (`drawer`, cửa sổ hẹp) vẫn đúng.
   - Vùng `main` không bị nút che: lề trên tính lại theo cỡ mới.
3. **Thanh trượt:** tự vẽ rãnh, phần đã tô và núm bằng token ở cả hai chế độ (`::-webkit-slider-runnable-track`, `::-webkit-slider-thumb`, cùng phần đã tô qua biến CSS). Không còn phần rãnh trắng do trình duyệt vẽ. Giữ vòng tiêu điểm và trạng thái tắt.
4. **Tự kiểm gói khi mở app.**
   - Kết nối engine thành công thì gọi `manage_packs_ui.verify()` **một lần, chạy nền**. Không chặn mở phiên, không chặn kiểm tra máy.
   - Bảng gói ở Cài đặt › Nâng cao hiện "Đang kiểm…" trong lúc chạy, rồi kết quả từng gói.
   - Kết quả giữ cho cả phiên làm việc của trang. Mở và đóng mục Nâng cao không kiểm lại.
   - **Sau thao tác gói** (nhập, xóa): **không** tự kiểm lại.
     - gói mới nhập hiện "Chưa kiểm";
     - gói đã xóa biến khỏi bảng;
     - gói khác giữ kết quả cũ.
   - Nút "Kiểm tra gói" vẫn kiểm toàn bộ khi bấm.
   - Kiểm lỗi (mất kết nối, lỗi engine): bảng ghi rõ "Không kiểm được", kèm nút kiểm lại. Không coi là "Chưa kiểm".
   - Mất kết nối rồi nối lại: **không** tự kiểm lại.

   Chỉ dùng điểm giao tiếp đã có. **Không** thêm điểm giao tiếp, không nạp sẵn mô hình.

### Test

- **Tương phản**, mở rộng `theme_contrast.test.ts`:
  - `--color-on-selected` trên `--color-selected-fill` ≥ 4,5 ở cả hai chế độ;
  - `--color-selected-fill` so với nền dưới nó ≥ 3 (tối: khung và thanh điều hướng; sáng: nền trang và thanh điều hướng);
  - đường kẻ thanh điều hướng có mặt ở cả hai chế độ.
- **Thanh điều hướng:** hai nút cùng mốc trên (đọc từ CSS đã tính, hoặc so token); tiêu đề căn đầu dòng.
- **Tự kiểm gói:**
  - kết nối xong thì gọi `verify` đúng một lần;
  - không chặn mở phiên;
  - nhập gói thì gói mới "Chưa kiểm", gói khác giữ kết quả;
  - xóa gói thì gói đó biến mất, không gọi `verify`;
  - lỗi thì "Không kiểm được";
  - nối lại thì không kiểm lại.
- **Ít nhất 3 phép cắn:**
  - ô đang chọn quay về `--color-segment-selected`;
  - bỏ tự kiểm gói khi mở app;
  - nhập gói lại gọi `verify`.
- **Chạy:** toàn bộ test ui ×3, lint và `npm run build`, **sau lần sửa cuối**. Log cuối phải mới hơn mọi tệp đã sửa.
- **Ảnh** (để trên máy, không vào kho):
  - hai chế độ, tab Mở phiên và Cài đặt (mở mục Nâng cao), cỡ 1366×768;
  - thanh điều hướng mở và đóng;
  - thanh trượt.

## Giao

`results/ui/u020_report.md`, gồm:
- mốc trước khi sửa;
- token mới, kèm giá trị;
- bảng tương phản;
- các component đã sửa;
- luồng tự kiểm gói;
- số test và phép cắn;
- mtime của tệp sửa cuối và log cuối;
- mục **chưa kiểm**.

Cuối phiên dừng để chủ dự án nghiệm thu trên bản web với engine thật.

## Không làm

- Chỉ ghi `ui/**` (trừ `ui/node_modules`) và `results/ui/u020_*`.
- Không sửa `engine/`, hợp đồng.
- Không thêm thư viện npm.
- Không localStorage.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Màu lapis đã chốt không đạt ngưỡng tương phản ở một cặp bắt buộc.
- Tự kiểm gói cần thông tin hợp đồng không có.
