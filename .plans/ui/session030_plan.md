# Plan phiên 030: ui, TRÊN MÁY (U-023: chữ phụ trong ô đang chọn phải theo màu chữ trên lapis)

Mã: U-023 (v5, N20) · Soạn: Orchestrator, 27/11/2026 · Hợp đồng **2.8.0** · Làn U-023 (`.plans/lanes/wave93.toml`).

**Phiên nhỏ.** Căn cứ: chủ dự án nghiệm thu bộ cài 5.0.0 ngày 27/11 (`.plans/v5/acceptance_5_0_0.md`).

## Hiện tượng
Chế độ sáng, trang Mở phiên, chế độ Hội thoại. Thẻ làn đang chọn ("RU 1") có nền lapis và mã ngôn ngữ trắng. **Số phím tắt "1" vẫn màu xám đậm** nên chìm vào nền lapis. Bản web cũng bị, nhưng lúc nghiệm thu không nhận ra.

## Nguyên nhân (Orchestrator đã đối chiếu mã)
Trong `ui/src/kit/components/ChoiceToggles/ChoiceToggles.module.css`:
- `.on` đổi `color` thành `var(--color-on-selected)`;
- nhưng `.hint` và `.hintHidden` (số phím tắt) đặt màu riêng `color: var(--color-text-muted)`, nên **không thừa hưởng** màu của `.on`.

U-020 có test tương phản cho cặp `--color-on-selected` trên `--color-selected-fill`, nhưng không có test cho **phần tử con có màu riêng** bên trong ô đang chọn.

## Việc

1. **Sửa `ChoiceToggles`:** trong ô `.on`, số phím tắt dùng màu chữ trên lapis.
   - Dùng `--color-on-selected`, hoặc một token mới `--color-on-selected-muted` nếu muốn số nhạt hơn mã ngôn ngữ một chút.
   - Phải đạt **≥ 4,5:1** trên `--color-selected-fill` ở **cả hai chế độ**: số này là chữ nhỏ.
   - Dấu chờ (`.marker`) trong ô đang chọn cũng theo màu đó.
2. **Rà các component khác có cùng lỗi:** phần tử con đặt màu riêng (`--color-text-muted`, `--color-text`, `--color-accent-*`…) nằm trong vùng nền `--color-selected-fill`. Ít nhất rà `SegmentedControl` (`.thumb` và nhãn hay phần phụ của nó), `SideNav` (`.active`, biểu tượng và nhãn), `ChoiceToggles`. Sửa mọi chỗ tìm được, liệt kê từng chỗ.
3. **Test chặn lỗi tái diễn:**
   - test tương phản cho màu chữ phụ trên `--color-selected-fill`, cả hai chế độ, ≥ 4,5;
   - test đọc CSS: trong mọi component dùng `--color-selected-fill`, mọi quy tắc đặt `color` cho phần tử con của trạng thái đang chọn phải dùng token `--color-on-selected*`. Viết theo cách gọn nhất; nếu khó viết tổng quát thì kiểm cụ thể từng component đã rà ở bước 2.

### Test
- **Phép cắn:** đưa `.hint` trong ô `.on` về `--color-text-muted`, test phải đỏ.
- **Chạy:** toàn bộ test ui ×3, lint và `npm run build`, **sau lần sửa cuối**. Log mới. Mốc: 1714 passed.

## Giao
`results/ui/u023_report.md`, gồm:
- nguyên nhân;
- danh sách chỗ đã sửa;
- bảng tương phản;
- số test và phép cắn;
- mtime của tệp sửa cuối và của log cuối;
- mục **chưa kiểm**.

Dừng để chủ dự án nghiệm thu trên bản web.

## Không làm
- Chỉ ghi `ui/**` (trừ `ui/node_modules`) và `results/ui/u023_*`.
- Không đổi thiết kế đã duyệt (màu lapis, bố cục).
- Không sửa `engine/`, `packaging/`, hợp đồng.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
