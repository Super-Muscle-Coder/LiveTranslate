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

---

## Kết quả nghiệm thu phần A (máy chủ dự án, 27/11/2026)

| # | Kết quả |
|---|---|
| Bộ cài | tiếng Anh, chạy đúng. **Góp ý:** vẫn dùng biểu tượng mặc định của Inno. Chủ dự án muốn dùng logo tự thiết kế làm biểu tượng bộ cài và ứng dụng → việc mới **N19** |
| 2, 3 | Mặc định Theo Windows (máy đang tối, nên app tối); đổi sang Sáng, tắt rồi mở lại vẫn giữ. Cỡ chữ đổi 90 % → 180 %, mở lại vẫn giữ. **Đạt** |
| 4, 5 | Mở Cài đặt › Nâng cao thấy các gói đã ở trạng thái Intact, đã tự kiểm. **Đạt** |
| 6, 7 | Nạp gói khi mở phiên mất dưới 1 phút. Chất lượng chốt câu, dấu câu và bản dịch tốt hơn rõ mọi bản trước: không còn mất đuôi câu. Chậm hơn v4 thấy rõ, nhưng chủ dự án đánh giá **đáng đổi**. **Đạt** |
| 9 | Bốn màu thương hiệu dễ nhìn ở cả hai chế độ. **Đạt**, trừ lỗi dưới |
| **Lỗi** | **Chế độ sáng, Hội thoại:** thẻ làn đang chọn có nền lapis, mã ngôn ngữ đổi sang trắng, nhưng **số phím tắt vẫn màu xám đậm**, chìm vào nền lapis (ảnh chụp: "RU 1") → **N20** |
| 8, 10 | chưa báo |

**Ghi chú về câu hỏi nạp gói:** cả bản web lẫn app desktop đều nạp mô hình khi mở phiên và nhả khi dừng phiên. Cảm giác bản web nhanh hơn nhiều khả năng do Windows còn giữ tệp mô hình trong bộ nhớ đệm đĩa từ lần chạy trước. Lần mở đầu tiên sau khi cài mới (đọc từ đĩa) luôn chậm hơn các lần sau. Không phải khác biệt giữa web và desktop.

## Việc mới
- **N20:** sửa màu số phím tắt trong thẻ đang chọn → U-023.
- **N19:** logo riêng cho bộ cài và ứng dụng. **Cần chủ dự án gửi tệp logo.** Làm cùng đợt dọn dẹp, trước khi đóng gói lại.
- **Đợt dọn dẹp toàn kho**, theo đề xuất của chủ dự án: mã chết, log rác, nhật ký không còn dùng. Soạn sau U-023. Đóng gói lại sau đợt này (P-011).

## Kết quả bổ sung trên bản web (27/11/2026, sau U-023)

| # | Kiểm | Kết quả |
|---|---|---|
| U-023 | Số phím tắt trong thẻ làn đang chọn, cả hai chế độ | **Đạt** |
| A8 | Khối gập khi mở và dừng phiên | **Đạt**: êm, không chớp |
| A10 | Số phiên bản hiển thị trong app | **Không hiển thị ở đâu** (xem N21) |
| — | Hộp thoại: lớp phủ, bóng đổ | **Đạt** |
| — | Đổi sáng/tối của Windows khi app đang mở | **Đạt** cả bản cài lẫn bản web |
| — | Cửa sổ hẹp: thanh điều hướng tự thu, mở ra có lớp phủ tối | **Đạt** |
| — | Đổi làn bằng phím Space | **Đạt** |
| — | Micro thật, một chiều | **Đạt**. Chủ dự án nhận xét: người nói chuẩn bị câu trước thì hiệu quả càng rõ |

**Phần A của nghiệm thu đã xong.** Còn phần B (máy ITM, máy Lễ tân), làm với bộ cài đóng lại sau đợt dọn dẹp.

## Việc mới
- **N19:** logo đã có ở `.plans/v5/brand/` (PNG 1024 và ICO 9 cỡ). Đưa vào bộ cài, tệp chạy, lối tắt, cửa sổ desktop và biểu tượng tab của bản web.
- **N21:** app không hiển thị số phiên bản. Hợp đồng không có trường nào đưa `app_version` lên giao diện. Phương án không cần đổi hợp đồng: tiêu đề cửa sổ desktop ghi "Live Translate 5.0.0" (packaging); mục Ứng dụng của Windows đã có số phiên bản từ Inno. **Chờ chủ dự án quyết.**


## Kết quả nghiệm thu cuối (30/11/2026, bộ cài P-015 `a96f555`)

- **Trên web** (engine từ mã nguồn, `ui/dist` build lại): W1–W11 đều **đạt**. Gồm favicon, logo trên thanh điều hướng, giao diện Sáng / Tối / Theo Windows, tự kiểm gói, số phím tắt, thử micro, đồng hồ phiên, đổi làn sớm và muộn (bộ đệm trước), tiếng Đức, thu gọn thanh điều hướng.
- **Trên app đã cài** (máy chủ dự án): A1–A8 đều **đạt**. Gồm logo trên trình cài, câu chào đủ bốn ngôn ngữ, biểu tượng ở lối tắt, tìm kiếm, Settings, cửa sổ và thanh tác vụ, cùng các mục W.
- **Phần B (máy ITM, các máy Lễ tân):** chủ dự án đưa bộ cài lên Google Drive để ITM cài. Chủ dự án quyết **không ghi số liệu cấu hình hay RAM** của từng máy. Chỉ đo khi có máy chạy bất ổn hoặc có phản hồi không tốt.
- Hai việc mở trước đây đã khép: N19 (logo) hoàn tất qua U-024, P-011, U-026, P-014 và P-015; N21 (hiển thị phiên bản) theo quyết định ngày 27/11 là không cần hiển thị.
