# Khung sườn v2 — Plan phiên coding agent (có hỗ trợ chạy song song)

> Vị trí: `.plans/<layer>/session<NNN>_plan.md`. Bản 2 (23/10/2026): thêm mục "Làn và phạm vi ghi" và "Bàn giao giữa làn". Phiên chạy một mình (không song song) bỏ hai mục đó và dùng khung bản 1 (`plan_skeleton.md`).

# Plan phiên <N> — <layer> (<mã phiên>: <tên>)

Mã trong roadmap · Soạn · Bản · Trạng thái · Căn cứ (hợp đồng, audit trước, quyết định).

## Bối cảnh và phạm vi
> Phiên trước xong gì, vì sao có phiên này. Một câu về phiên song song (nếu có) và nó ghi vào đâu.

## Làn và phạm vi ghi
> Chỉ có khi chạy song song. Chép nguyên văn từ `.plans/lanes.toml`.
- **Làn:** <mã làn> · **Làn song song:** <mã làn kia> (ghi gì: tóm tắt một dòng; agent **không đọc, không sửa**).
- **Được ghi** (`allow`): <danh sách mẫu đường dẫn>.
- **Tệp dùng chung mà làn này là chủ:** <danh sách> / **Tệp dùng chung của làn kia (chỉ đọc):** <danh sách>.
- Mười luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng nguyên văn. Nhắc lại ba luật dễ vi phạm nhất: pytest chỉ trên thư mục test của làn mình (L2); `pip` chỉ khi là chủ `requirements` (L3); không dọn dẹp cả kho (L4).

## Ràng buộc
> Điều cấm nhắc lại trong mọi plan, cộng ràng buộc riêng.

## Việc 0 — Đọc tài liệu
> Tệp và thứ tự đọc; xác nhận phiên bản hợp đồng.

## Việc cần làm, theo thứ tự
> Mỗi việc: làm gì, ràng buộc từ hợp đồng, không làm gì, xong khi nào (lệnh kiểm lại được).

## Bàn giao giữa làn
> Chỉ có khi chạy song song. Việc nào của làn này cần tệp ngoài `allow` thì **không làm**, ghi vào NOTES "Cần từ làn khác" theo khuôn: `tệp | thay đổi chính xác | lý do | chặn việc nào`.

## Điểm dễ sai
> Bẫy đã biết và nguồn.

## Dừng và báo khi
> Các tình huống phải dừng (thêm: cần ghi ngoài `allow` mà không thể bàn giao).

## Tiêu chí hoàn tất
> Danh sách kiểm lại được, kể cả số lượt chạy ổn định. Với làn: bộ test **của làn** chạy 3 lần; không chạy cả bộ.

## Ghi chú bàn giao
> Khối nào phải ghi hoặc sửa, cách lấy thời điểm. Mỗi làn một `last_updated_by` riêng (`...#<NNN>`).

## Báo cáo
> Khuôn báo cáo agent gửi lại (thêm: **danh sách tệp đã tạo/sửa/xóa**, mục "Cần từ làn khác").
