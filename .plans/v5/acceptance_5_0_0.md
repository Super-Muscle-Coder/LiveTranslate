# Nghiệm thu 5.0.0 trên máy thật

**Bộ cài:** `LiveTranslate-Setup-d4c3ac1-20261126.exe`, SHA-256 `63beda47c4c570407a25d269375fc8cde678f5b77d6c086d16732b6a0cb7b8d1`.

Trước khi chạy bộ cài trên mỗi máy, kiểm SHA-256:
```powershell
Get-FileHash .\LiveTranslate-Setup-d4c3ac1-20261126.exe -Algorithm SHA256
```

## A. Máy chủ dự án: cài đè lên 4.0.1 đang dùng, khoảng 20 phút

| # | Kiểm | Đạt? |
|---|---|---|
| 1 | Cài xong, app mở thành cửa sổ desktop, không mở trình duyệt | |
| 2 | Cài đặt cũ còn nguyên; chế độ màu là Theo Windows | |
| 3 | Đổi Sáng → Tối → Theo Windows, đổi ngay; đóng mở lại app vẫn giữ lựa chọn | |
| 4 | Vào Cài đặt › Nâng cao ngay khi mở app: bảng gói tự chuyển "Đang kiểm…" rồi ra kết quả | |
| 5 | Bảng gói có 4 ngôn ngữ, gồm de, và gói dấu câu | |
| 6 | Phiên một chiều vi→en bằng micro thật, khoảng 2 phút: phụ đề có dấu câu, câu chốt hợp lý | |
| 7 | Phiên hội thoại 3 làn có de, đổi làn bằng phím Space | |
| 8 | Mở phiên, khối gập lại không chớp; dừng phiên, khối mở lại bình thường | |
| 9 | Ô đang chọn màu lapis; thanh điều hướng và đường kẻ đúng như đã duyệt | |
| 10 | Số phiên bản hiển thị ở đâu đó trong app là 5.0.0. Không thấy chỗ nào thì ghi "không hiển thị" | |

## B. Máy ITM (máy yếu) và các máy Lễ tân

Ghi cấu hình trước: CPU, số nhân, RAM, bản Windows. Lệnh `msinfo32` hoặc `systeminfo` cho đủ thông tin.

| # | Kiểm | Ghi |
|---|---|---|
| 1 | Cài mới; thời gian cài | |
| 2 | Bước kiểm máy khi mở lần đầu: kết quả | |
| 3 | Phiên một chiều vi→en khoảng 3 phút: phụ đề theo kịp người nói không; độ trễ cảm nhận | |
| 4 | Phiên hội thoại 2 làn: có giật hay mất đoạn không | |
| 5 | Mở Trình quản lý tác vụ: RAM của Live Translate lúc đang chạy | |
| 6 | Lỗi gặp phải: xuất chẩn đoán (Cài đặt › Hỗ trợ) và gửi tệp | |

Gặp lỗi lần cài đầu: đóng mọi cửa sổ bộ cài rồi chạy lại bộ cài, sau đó ghi lại là đã gặp.
