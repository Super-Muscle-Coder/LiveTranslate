# Phiếu thử tay v4 (chủ dự án) — độ trễ, độ mượt, chất lượng dịch, UI/UX

Soạn: Orchestrator, 17/11/2026. Dùng thư mục dữ liệu thử `E:\LiveTranslate_work\try_ru` (7 gói: vi, en 1.0.0, ru, envit5 1.1.0, opus en↔ru). Không chạy phiên coding hay việc nặng khác trong lúc thử (cảm nhận độ trễ bị sai khi máy bận). Ghi ngắn vào cột "Ghi chú"; một dòng mỗi hiện tượng là đủ. Không cần đúng thứ tự.

Mở: `engine\.venv\Scripts\python engine\main.py --mode web --data-root E:\LiveTranslate_work\try_ru`

## 1. Độ trễ và độ mượt
| # | Thử | Quan sát | Ghi chú |
|---|---|---|---|
| L1 | Câu ngắn (3-5 từ), dừng hẳn | Bao lâu sau khi dứt câu thì câu gốc chốt, rồi bản dịch hiện | |
| L2 | Câu dài (20-30 từ), nói liền | Chữ tạm có chạy theo lời nói không; có bị "giật" (hiện cả cụm một lúc) không | |
| L3 | Nói liền 2-3 câu không ngắt | Có bị gộp thành một câu quá dài, hoặc cắt giữa câu không | |
| L4 | Ngập ngừng ("ờ… à…"), dừng nửa giây giữa câu | Câu có bị chốt sớm (cắt đôi) không | |
| L5 | Nói 10-15 phút liên tục (đọc báo, kể chuyện) | Cuối phiên có chậm hơn đầu phiên không; quạt máy, nhiệt | |
| L6 | Hội thoại 3 làn, đổi làn bằng Space giữa chừng | Câu dở của làn cũ có chốt và dịch nốt không; làn mới nghe ngay không | |

## 2. Chất lượng
| # | Thử | Quan sát | Ghi chú |
|---|---|---|---|
| Q1 | vi→en, câu thường ngày | Nghĩa đúng không; câu có tự nhiên không | |
| Q2 | vi→en, câu có thuật ngữ IT/công việc | Thuật ngữ giữ đúng không | |
| Q3 | en→vi (giọng của bạn) | Nhận dạng tiếng Anh đúng tới đâu; bản dịch | |
| Q4 | vi→ru và en→ru | Có ra chữ Nga không; có chèn tiếng Anh hay ký tự lạ không (không cần hiểu nghĩa) | |
| Q5 | Số, ngày giờ, tiền ("ba trăm năm mươi nghìn", "2 giờ 30") | Hiện và dịch có đúng không | |
| Q6 | Tên riêng (người, công ty, sản phẩm) | Bị nhận sai hay dịch sai thế nào | |
| Q7 | Câu rất ngắn ("vâng", "ok", "cảm ơn") | Có dịch giống nguyên câu nguồn không (lỗi tồn đọng) | |
| Q8 | Nói nhỏ, xa micro, có tiếng ồn nền | Bỏ chữ hay sinh chữ lạ | |

## 3. UI/UX
| # | Thử | Quan sát | Ghi chú |
|---|---|---|---|
| U1 | Mở phiên một chiều và hội thoại | Số thao tác tới khi nói được; chỗ nào phải nghĩ | |
| U2 | Đọc phụ đề lâu | Cỡ chữ, tương phản, chữ tạm và chữ chốt có phân biệt rõ không | |
| U3 | Cửa sổ nhỏ / phóng to / màn hình chiếu | Bố cục có vỡ không | |
| U4 | Đổi ngôn ngữ giao diện vi ↔ en | Còn chữ chưa dịch, câu khó hiểu | |
| U5 | Rút micro / tắt quyền micro giữa phiên | Thông báo có dễ hiểu không, có treo không | |
| U6 | Tải lại trang giữa phiên | Phiên còn, phụ đề cũ còn (bản ghi phiên) | |
| U7 | Nút "Mở trang Gói ngôn ngữ" ở trang Mở phiên | Có hiện khi thiếu gói không (lỗi đã biết) | |

## 4. Cảm nhận chung
Ba điều thích nhất, ba điều khó chịu nhất, một điều muốn có ở bản sau.
