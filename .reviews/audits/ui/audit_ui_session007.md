# Audit U-006b (ui session 007) — 01/11/2026

**Kết luận: Đạt có điều kiện** (điều kiện nhỏ, không chặn dựng bản `--release`).

## 1. Tự chạy lại
- `npm run check` ×3 (chủ dự án chạy): 67 tệp, 1177 test, xanh cả 3 lần.
- `npm run build`: xanh. Quét URL trong `dist`: chỉ có namespace w3.org và `react.dev/errors`; không có tài nguyên ngoài.
- `check_scope` wave19: `ok: true`, U-006b 65 tệp, `outside_lanes`/`forbidden`/`ambiguous`/`orchestrator_zone` rỗng.

## 2. Kiểm bằng engine thật (trình duyệt, chế độ web, 1280×800)
- Trang Cài đặt: ba thẻ (Phụ đề, Xem trước, Hỗ trợ); thanh cỡ chữ 50-300%, bước 10; xem trước đổi theo; giá trị lưu phía engine, còn nguyên sau khi tải lại; nhóm chọn màu 3 lựa chọn; công tắc "Hiện câu gốc"; nút "Lưu tệp báo lỗi…". Đã trả cỡ chữ về 60%.
- Chủ dự án tự kiểm tay toàn bộ phiên bản (phiên, dừng, cài đặt, lớp phủ): báo mọi thứ ổn.
- Không kích hoạt tải chẩn đoán trong trình duyệt; hộp thoại lưu tệp Windows để kiểm tay ở bản đóng gói.

## 3. Điều kiện (đóng ở phiên giao diện kế tiếp)
- **C-1.** Bỏ phần đếm trong câu dừng: nay hiển thị "Đã dừng phiên. N câu đã chốt." (`choose_session/configs.ts` `segmentCountText`, ghép ở `services.ts` dòng ~392 từ `final_segment_count`). Chủ dự án quyết bỏ: con số kỹ thuật không giúp người dùng. Chỉ còn "Đã dừng phiên." (và các câu theo `ended_reason`). Trường hợp đồng không đổi; cập nhật test và walkthrough liên quan.

## 4. Ghi nhận không chặn
- Xem trước ở cỡ chữ rất lớn bị cắt khung, từ bị bẻ giữa chữ.
- Màu công tắc tắt tương phản ~1,7:1.
- Một số câu mặc định còn dùng chữ "engine".
- Mã chết cho đợt rà soát mã: `stepFontScale`, `setGlossaryEnabled`...
- `retryNow` thử lại mãi nếu token bị từ chối.

## 5. Chưa kiểm
Lớp phủ mất kết nối với engine bị dừng thật (chủ dự án kiểm tay, chưa có ảnh/biên bản); hộp thoại lưu tệp Windows; ngủ/thức với E-011.
