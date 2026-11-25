# Audit U-020 (vá giao diện sau nghiệm thu web), 25/11/2026

**Kết luận: PASS về mã. Chờ chủ dự án nghiệm thu trên bản web với engine thật.**

## Lời khai của agent
- Toàn bộ test ui ×3, mỗi lượt 1705 passed (U-019B là 1681).
- `tsc`, `eslint`, `check_deps`, `stylelint` và build đều sạch.
- Log cuối mới hơn mọi tệp đã sửa.

## Đã làm, so với plan
- **Ô đang chọn:** dùng token `--color-selected-fill` (`#3164a3` sáng, `#2f6db5` tối), chữ trên ô dùng `--color-on-selected`. Có test tương phản cho cả hai cặp.
- **Thanh điều hướng:** đúng plan.
- **Thanh trượt:** vẽ bằng token.
- **Tự kiểm gói:**
  - chạy một lần sau khi kết nối, ở nền, chỉ dùng `POST /packs/verify`;
  - nhập hoặc xóa gói không tự kiểm lại;
  - kiểm không được thì hiện "Không kiểm được";
  - nối lại kết nối không kiểm lại.
- **Phép cắn:** 3, đều bị bắt.
- **`PackListView.checkFailed`** là kiểu nội bộ của ui, không thuộc hợp đồng. Hợp lệ.

## Lệch plan
- **Chưa chụp ảnh.** Plan có yêu cầu. Chấp nhận, vì chủ dự án nghiệm thu trực tiếp trên bản web; ảnh không thay được bước đó.

## Chưa kiểm, gộp vào lượt nghiệm thu
- Chế độ `drawer` (cửa sổ hẹp).
- Thanh trượt trên Firefox. Bản đóng gói dùng WebView2, nên Firefox không bắt buộc.
- Tự kiểm gói với engine thật.
