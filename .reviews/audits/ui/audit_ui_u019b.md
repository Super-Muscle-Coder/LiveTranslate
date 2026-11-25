# Audit U-019 pha B (áp giao diện hai chế độ), 25/11/2026

**Kết luận: PASS về mã. Còn chờ chủ dự án nghiệm thu bằng mắt trên engine thật (chế độ web).**

## Đã kiểm
- **Thứ tự thời gian:** `tokens.css` sửa lúc 09:52 (mtime 1795575138); tệp sửa cuối là `walkthrough.yaml`, lúc 09:59:32. Log test cuối `_6` lúc 10:02:07, log build lúc 10:02:53. Cả hai sau lần sửa cuối.
- **Ba lượt test cuối** (`_4`–`_6`): 1681 passed, 0 failed. Lint (`tsc`, `eslint`, `stylelint`, `check_deps`) sạch, build ra exit 0. Ba lượt đỏ đầu (`_1`–`_3`) được giữ lại, không ghi đè.
- **Mốc trước khi sửa:** 1615 passed, 8 failed, đều do ghim hợp đồng cũ. Phiên thêm 58 test.
- **Phép cắn:** 4 phép, đều bị bắt.
- **Màu ngôn ngữ:** ΔE nhỏ nhất ở chế độ sáng 0,215, kiểm bằng test từ token. Không còn vàng kim hay thanh mép trái.

## Ghi chú
1. **Giá trị tự dẫn xuất** từ token đã duyệt, vì tệp xuất không có: hover, nền trạng thái, lớp phủ (scrim), bóng hộp thoại. Danh sách ở mục 3 của báo cáo. Xem bằng mắt khi nghiệm thu.
2. **Thanh trượt cỡ chữ ở chế độ tối:** phần chưa tô hiện màu trắng. **Lỗi còn mở**, sửa trước 5.0.0.
3. **Sửa thêm `ExternalLink` và `ChoiceToggles`** ngoài 3 component trong plan, vì navy không đọc được trên nền tối. Hợp lý.
4. **Plan ghi 4 tab nhưng app có 2:** trang Gói đang ẩn. Lỗi của plan.

## Chưa kiểm, gộp vào lượt nghiệm thu
- Engine thật với `settings.json` cũ.
- Chế độ hội thoại.
- Hộp thoại ở cả hai chế độ.
- Đổi sáng/tối của Windows khi app đang mở.
