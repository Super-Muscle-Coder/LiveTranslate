# Plan phiên 026: ui, TRÊN MÁY (U-019 pha B: áp giao diện hai chế độ sáng/tối vào app; ghim hợp đồng 2.8.0)

Mã: U-019, pha B (v5, giao diện) · Soạn: Orchestrator, 25/11/2026 · Hợp đồng **2.8.0** · Làn U-019B (`.plans/lanes/wave84.toml`).

**Căn cứ:** chủ dự án duyệt bộ chỉnh U-019 pha A vòng 3 ngày 25/11/2026.
- Giữ nguyên mọi giá trị của bộ chỉnh. Chế độ tối giữ như v4, màu nhấn đổi sang navy kèm viền lapis-light.
- **Bỏ vàng kim.** Chỉ dùng 4 màu thương hiệu.
- **Bỏ thanh màu mép trái.** Ngôn ngữ chỉ phân biệt bằng màu chữ và ký hiệu đầu dòng hiện có.
- Màu ngôn ngữ chế độ sáng lấy theo vòng 3: vi `#c60583`, en `#057c22`, ru `#8c0afa`, de `#763800`. Khoảng cách màu nhỏ nhất giữa hai ngôn ngữ 0,215.

## Đọc trước

- `CLAUDE.md`;
- skill `iwca-implementation`;
- `.plans/v5/ui_theme_v5.md`;
- `results/ui/u019a_report.md`, cả ba vòng;
- **`results/ui/u019_final_tokens.txt`**: bản xuất cuối của bộ chỉnh. Đây là **nguồn giá trị duy nhất**. Thiếu tệp này thì dừng và báo;
- `results/ui/u017_report.md` và `.plans/ui/session023_plan.md`: cách U-017 áp token, bài học về hiệu năng (`mix-blend-mode`, `will-change`);
- hợp đồng 2.8.0: `user_settings` (`ui_theme`, `subtitle_theme`), `manage_settings`, luật "Tương thích cài đặt";
- `ui/src/kit/tokens/tokens.css`.

## Việc

0. **Mốc trước khi sửa:**
   - chạy toàn bộ test ui một lần và ghi số passed;
   - chạy `npm run build` và ghi kết quả;
   - liệt kê các test đang ghim phiên bản hợp đồng. Lúc này chúng đỏ, vì hợp đồng đã lên 2.8.0.
1. **Ghim hợp đồng 2.8.0:** sửa `contract_support.ts`, `frames_conformance.test.ts`, `connect_engine/tests/contract_conformance.test.ts` và mọi chỗ khác còn ghim 2.6.0 hay 2.7.0. Kiểu `user_settings` của ui thêm `ui_theme`.
2. **Token hai chế độ.**
   - Đưa giá trị của `u019_final_tokens.txt` vào `ui/src/kit/tokens` thành hai bộ, sáng và tối, đổi bằng một thuộc tính trên gốc trang (ví dụ `data-theme`).
   - Không viết cứng màu trong component.
   - Màu ngôn ngữ theo từng chế độ.
   - Không còn token vàng kim hay token thanh mép trái.
3. **Chọn chế độ:**
   - Trang Cài đặt có điều khiển Sáng / Tối / Theo Windows, lưu vào `ui_theme` qua `manage_settings`. Không dùng localStorage (quy ước 12).
   - Khi là `system`: theo `prefers-color-scheme` và đổi ngay khi Windows đổi.
   - **Trước khi tải xong cài đặt:** dùng `prefers-color-scheme` để không chớp sai màu. Tải xong thì áp `ui_theme`.
4. **`subtitle_theme`:**
   - Bỏ khỏi giao diện.
   - Vẫn **gửi lại nguyên giá trị đã đọc** khi PUT, vì PUT phải đủ 13 khóa.
   - Không đổi giá trị đó, không dùng nó cho việc gì.
   - Khung phụ đề đi theo `ui_theme`.
5. **Các thành phần chưa theo chủ đề màu:** 3 component còn dùng màu riêng (nợ v5) phải theo token ở cả hai chế độ. Liệt kê tên từng cái.
6. **Kiểm tương phản tự động:**
   - Thêm test tính tỉ lệ WCAG từ chính token của mỗi chế độ, cho các cặp chữ/nền chính, màu ngôn ngữ trên khung phụ đề, và màu trạng thái.
   - Ngưỡng: AA 4,5 cho chữ, 3 cho thành phần điều khiển.
   - Thêm test khoảng cách màu nhỏ nhất (OKLab ΔE) giữa màu ngôn ngữ: chế độ sáng ≥ 0,18.
7. **Hiệu năng:** không dùng lớp phủ toàn màn hình có `mix-blend-mode` hay `will-change`. Đổi chế độ không làm tải lại trang hay mất phiên đang chạy.

### Test

- Test đơn vị và thành phần cho:
  - đổi chế độ;
  - `system` theo `prefers-color-scheme`;
  - PUT giữ nguyên `subtitle_theme`;
  - cài đặt cũ thiếu `ui_theme`: engine trả giá trị mặc định;
  - không có localStorage.
- **Ít nhất 3 phép cắn:**
  - PUT làm mất `subtitle_theme`;
  - một màu ngôn ngữ ở chế độ sáng tụt dưới AA;
  - `system` không theo Windows.
- **Chạy:** toàn bộ test ui ×3 và `npm run build`, **sau lần sửa cuối**. Log cuối phải mới hơn mọi tệp đã sửa.
- **Ảnh:**
  - cả hai chế độ, 4 tab, 2 cỡ cửa sổ, chạy với engine giả;
  - khung phụ đề có câu dài có dấu câu, tự viết;
  - ảnh để trên máy, không vào kho.

## Giao

`results/ui/u019b_report.md`, gồm:
- mốc trước khi sửa;
- các ghim đã đổi;
- danh sách tệp token;
- các component đã sửa;
- bảng tương phản và ΔE từ test;
- số test và phép cắn;
- mtime của tệp sửa cuối và của log cuối;
- mục **chưa kiểm**.

Cuối phiên **dừng** để chủ dự án nghiệm thu bằng mắt trên app thật (chế độ web với engine thật).

## Không làm

- Chỉ ghi `ui/**` (trừ `ui/node_modules`, `ui/dist`) và `results/ui/u019b_*`.
- Không sửa `engine/`, `bench/`, hợp đồng.
- Không thêm thư viện npm.
- Không tải font hay CDN khi chạy.
- Không localStorage.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Thiếu `u019_final_tokens.txt`, hoặc giá trị trong đó mâu thuẫn với vòng 3.
- Một cặp màu không đạt ngưỡng mà không chỉnh được trong khuôn giá trị đã duyệt.
- Kiểu `user_settings` của ui không khớp 2.8.0.
