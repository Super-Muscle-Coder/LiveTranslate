# Audit P-015 (wave 99): bộ cài phát hành 5.0.0

> Orchestrator, 29/11/2026. Kết luận: **đạt**. Đây là bộ cài phát hành: `E:\LiveTranslate_build\p015\LiveTranslate-Setup-a96f555-20261129.exe`, 2 205 968 052 B.

## Tự kiểm

- **SHA-256** tôi tự tính lại: `c49794daf17fdec1e92d5ef7b010574b2bbd0f056a87747de854e4410480e7d6`, khớp với log dựng và báo cáo.
- **Cây làm việc**: chỉ có thêm các tệp `results/packaging/p015_*` (41 tệp), không đổi dòng mã nào. HEAD lúc dựng là `a96f555`, `dirty_tree` false.
- **`packaging/tests` trên HEAD**: 183 OK.

## Kết quả, theo báo cáo và đối chiếu với log

| Mục | Kết quả |
|---|---|
| Dựng | Kiểm sạch đạt (không có `torch`). Notices `unresolved` 0, giống P-012 |
| Trình cài | Logo có ở cả trang chào, trang đang cài và trang hoàn tất. Câu chào nêu đủ bốn ngôn ngữ vi, en, ru, de. Không còn câu "Click Next to install." |
| Biểu tượng | Setup, `LiveTranslate.exe`, `engine.exe`, `unins000.exe` khớp `livetranslate.ico` ở các cỡ 16/32/48/256. Bản đối chứng `d4c3ac1` không khớp, như mong đợi. Lối tắt Start Menu và Desktop (Desktop đang chuyển hướng sang OneDrive) cùng Settings đều trỏ tới `LiveTranslate.exe` |
| Logo trên thanh điều hướng | Có ảnh chụp cả chế độ sáng và tối, lưu ngoài kho |
| Cài ×5 | 5/5 PASSED |
| Kiểm khói app | Một chiều vi→en, ba làn có de, `ERR_PACK_INVALID`, punct hỏng: đều đạt |
| D19 trên bản cài | Bộ đệm trước có hoạt động: `speech_start` của làn 3 rơi vào trước thời điểm mở cổng. Trình điều khiển tạm của agent không đo được Δ chính xác, nên số đo có kiểm soát của E-034 là bằng chứng chính. Phân tích chi tiết ở mục "D19: decision" trong báo cáo |
| Cài đè | Từ 4.0.1: giữ cài đặt, thêm `ui_theme`. Từ 593c16c: giữ cài đặt, biểu tượng mới hiện. Cả hai giữ đủ 11 gói, mở phiên được |
| Gỡ cài | Đều exit 0. `/KEEPDATA` giữ nguyên 93 tệp dữ liệu, byte-identical |

## Ghi nhận

- **RAM phiên ba làn**: cao hơn P-012 khoảng 150 MB, đỉnh commit khoảng 5,0 GB, chưa rõ nguyên nhân. Bộ đệm trước chỉ chiếm khoảng 3 MB (E-034). Sẽ theo dõi ở nghiệm thu phần B trên máy yếu, máy ITM 8 GB.
- **Thư mục dữ liệu khi mở exe trực tiếp**: mở `LiveTranslate.exe` bằng tay thì app luôn dùng `%LOCALAPPDATA%\LiveTranslate`. Thư mục dữ liệu tùy chọn (`/DataRoot` lúc cài) chỉ được truyền qua tham số của lối tắt (`{code:AppParams}`) và được trình gỡ đọc. Ai cài vào thư mục dữ liệu tùy chọn rồi mở exe trực tiếp sẽ không thấy gói. Đây là trường hợp hiếm vì `/DataRoot` chỉ dùng qua dòng lệnh. Ghi vào giới hạn đã biết, đánh số **L10**.
- **Bộ đệm trước 600 ms**: bấm đổi làn chậm hơn khoảng 0,6 s sau lúc người kia bắt đầu nói thì vẫn mất đầu câu. Ghi vào release notes, đánh số **L11**. Mức 1000 ms để bản sau, cần chạy lại G1.
- **Thư mục mồ côi** `E:\LiveTranslate_build\p015\wizard_run\` nằm ngoài kho. Chủ dự án tự xóa, hoặc để nguyên.
- **Chưa kiểm**: biểu tượng của cửa sổ và thanh tác vụ khi mở app bằng tay. Chủ dự án kiểm ở bước V6.
