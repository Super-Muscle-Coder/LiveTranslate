# Plan phiên 028: ui, TRÊN MÁY (U-021: chữa chớp khi gập khối lúc mở phiên; tách đường kẻ khỏi nền nút Thu gọn)

Mã: U-021 (v5, giao diện) · Soạn: Orchestrator, 25/11/2026 · Hợp đồng **2.8.0** · Làn U-021 (`.plans/lanes/wave86.toml`).

Phiên nhỏ. Nghiệm thu U-020 của chủ dự án ngày 25/11/2026: mục 1, 3, 4 đạt; mục 2 đạt nhưng cần chỉnh thêm một chi tiết. Ngoài ra chủ dự án phát hiện một lỗi mới.

## Hiện tượng và nguyên nhân (Orchestrator đã đối chiếu mã)

### 1. Chớp khi mở phiên
Bấm Bắt đầu, khối cấu hình gập lại. Trong một tích tắc, các phần tử "nhấp nháy", như thể chưa gập xong mà khung phụ đề đã đẩy lên. Chiều ngược lại (dừng phiên, khối mở ra) không có lỗi.

Nguyên nhân nằm ở `ui/src/kit/components/CompactBar/use_block_morph.ts`, hàm `play`, nhánh `toCompact`:

| Phần | Lúc chạy |
|---|---|
| Các hàng trong khối gập (`foldRows`) mờ dần | 0 → 150 ms (`--duration-morph-fade`) |
| Khối gập (`grid-template-rows`) thu lại | bắt đầu ở 100 ms, kéo dài 280 ms, xong ở 380 ms |
| `foldInner` giữ `visibility: visible` bằng animation | 0 → 380 ms |

Mọi animation đều dùng `fill: 'backwards'`. Khi animation mờ dần của các hàng kết thúc ở 150 ms, hàng **trở về CSS cuối**. CSS ở trạng thái gọn **không** đặt `opacity` cho các hàng: chỉ `.foldInner` có `visibility: hidden`, mà `.foldInner` vẫn đang được animation giữ `visible` tới 380 ms.

Kết quả: từ khoảng 150 ms tới 380 ms, các hàng **hiện lại với độ mờ 1** trong lúc khối còn đang gập. Đó là cái chớp.

Phần `extras` không bị, vì CSS ở trạng thái gọn có `opacity: 0`.

### 2. Nền nút Thu gọn che đường kẻ
Khi rê chuột, nền của nút Thu gọn (`.innerToggle:hover`) đè lên một phần đường kẻ dưới hàng đầu thanh điều hướng.

## Việc

1. **Chữa chớp.** Sau khi mờ hẳn, các hàng giữ độ mờ 0 cho tới khi khối gập xong.
   - Cách gợi ý: animation mờ dần của các hàng dùng `fill: 'both'` hoặc `'forwards'`.
   - Hoặc cho thời lượng của chúng phủ tới hết `foldDelay + foldTime`, phần sau giữ ở độ mờ 0.

   Ràng buộc:
   - Chọn cách gọn nhất, ghi lý do.
   - Animation phải được **hủy hoặc dọn** khi đổi chiều giữa chừng và khi kết thúc, như cơ chế `running`/`generation` hiện có, để không còn giá trị độ mờ treo lại sau khi khối mở ra.
   - Không đổi token thời gian, không đổi chiều mở.
   - Rà luôn các animation khác của nhánh `toCompact` xem có lỗ hổng tương tự không: phần tử nào có animation kết thúc trước khi phần chứa nó bị ẩn. Ghi kết quả rà.
2. **Tách đường kẻ khỏi nền nút.** Đặt đường kẻ thấp hơn một chút, sao cho nền nút khi rê chuột (và vòng tiêu điểm) **không chạm** đường kẻ.
   - Dùng token khoảng cách, không viết số cứng.
   - Cỡ nút, vị trí nút và việc nút Thu gọn thẳng hàng với nút Mở rộng **giữ nguyên**: chủ dự án đã duyệt.

### Test

- **Chớp:** test cho `play` với `Element.animate` giả. Trong nhánh gập, mỗi hàng của khối gập phải được giữ độ mờ 0 suốt từ lúc mờ xong tới hết thời gian gập: kiểm `fill` hoặc `duration` của keyframe. Đổi chiều giữa chừng thì không còn animation treo.
- **Đường kẻ:** test so khoảng cách. Mép dưới của nền nút khi rê chuột phải nằm trên đường kẻ: tính từ token, hoặc đọc CSS đã tính.
- **Ít nhất 2 phép cắn:**
  - đưa `fill` về `'backwards'`;
  - bỏ khoảng cách mới của đường kẻ.
- **Chạy:** toàn bộ test ui ×3, lint và `npm run build`, sau lần sửa cuối. Log cuối phải mới hơn mọi tệp đã sửa.

## Giao

`results/ui/u021_report.md`, gồm:
- cách chữa và lý do;
- kết quả rà các animation khác;
- số test và phép cắn;
- mtime của tệp sửa cuối và log cuối;
- mục **chưa kiểm**.

Dừng để chủ dự án nghiệm thu trên bản web.

## Không làm

- Chỉ ghi `ui/**` (trừ `ui/node_modules`) và `results/ui/u021_*`.
- Không sửa `engine/`, hợp đồng.
- Không đổi thiết kế đã duyệt.
- Không thêm thư viện.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
