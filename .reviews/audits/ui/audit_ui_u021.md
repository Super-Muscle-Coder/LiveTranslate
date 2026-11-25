# Audit U-021 (chớp khi gập khối; đường kẻ dưới hàng đầu thanh điều hướng), 25/11/2026

**Kết luận: PASS về mã. Chờ chủ dự án nghiệm thu bằng mắt.**

## Chớp khi gập khối
- **Cách sửa:** các hàng của khối gập mờ dần với `fill: 'both'`, nên giữ độ mờ 0 cho tới khi khối gập xong. Đây là thay đổi nhỏ nhất có thể, không đổi token thời gian.
- **Dọn animation:** khi chuyển động kết thúc, đổi chiều giữa chừng hoặc component bị gỡ, các animation đang giữ trạng thái đều bị hủy. Không còn giá trị độ mờ treo lại.
- **Rà các animation khác của nhánh gập:** không thấy lỗ hổng tương tự.
  - `extras` có sẵn `opacity: 0` trong CSS của trạng thái gọn.
  - `foldInner` được giữ `visible` suốt thời gian gập.

## Đường kẻ dưới hàng đầu
- `SideNav.head` đổi `padding-block-end` từ `--space-sm` sang `--space-md` (8 px lên 16 px).
- Cỡ nút, mốc trên và việc thẳng hàng với nút Mở rộng giữ nguyên.
- **Ghi chú:** ngưỡng 12 px trong test là ước tính hình học, giả định vòng tiêu điểm khoảng 4 px, không phải số đo. Chủ dự án xem bằng mắt mới là bằng chứng cuối.

## Test (lời khai của agent)
- 1712 passed ×3; lint 0 cảnh báo; build sạch.
- 7 test mới; 2 phép cắn, đều bị bắt.
- **Thứ tự thời gian:** agent khai log mới hơn tệp sửa cuối (13:53:01 so với 13:53:41 trở đi). Orchestrator chưa tự đọc mtime ở phiên nhỏ này. Bằng chứng cuối là lượt nghiệm thu của chủ dự án.
