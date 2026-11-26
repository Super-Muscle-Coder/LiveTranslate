# Audit P-010 (bộ cài 5.0.0), 26/11/2026

**Kết luận: PASS phần tự động. Chờ chủ dự án nghiệm thu cửa sổ app** (agent bị từ chối quyền truy cập cửa sổ).

## Bộ cài
- **Tệp:** `E:\LiveTranslate_build\p010\LiveTranslate-Setup-d4c3ac1-20261126.exe`, dựng từ commit `d4c3ac1`.
- **Kích thước:** 2 205 874 345 B (2,21 GB), dưới trần 2,5 GB.
- **SHA-256:** `63beda47c4c570407a25d269375fc8cde678f5b77d6c086d16732b6a0cb7b8d1`.
- **Kiểm sạch:** không có `torch`; có `onnxruntime` và `tokenizers`.
- **Notices:** `unresolved` rỗng; so với 4.0.1 thêm 9 mục, bớt 0.

## Đã đạt
- **Cài ×5:** 5/5, mỗi lần 82 OK, kể cả lần chạy ngay sau khi dựng. N4 vẫn không tái hiện.
- **Engine đã cài, một chiều vi→en:** 8/8 đoạn được dịch, có `punct` và `sentence_committed`, phụ đề có dấu câu.
- **Hội thoại 3 làn có de:** 20/20 đoạn được dịch. RAM đỉnh: working set 2304 MB, commit 4895 MB. Ở lượt đầu làn de không chạy, vì agent tự ghép âm thanh de sai; agent sửa bằng lệnh chuyển làn của hợp đồng. Không phải lỗi sản phẩm.
- **Gói ASR hỏng:** mở phiên trả 422 `ERR_PACK_INVALID`.
- **Gói `punct` hỏng:** phiên vẫn mở, ghi `pack_load_failed`, phụ đề không có dấu câu (E-031).
- **Cài đè từ 4.0.1:**
  - giữ đủ 12 cài đặt cũ, thêm `ui_theme: "system"`;
  - gói cũ còn nguyên, có thêm gói de và gói `punct`;
  - phiên vi→en và phiên de chạy được trên dữ liệu cũ.
- **Gỡ cài:** xóa app, registry và lối tắt.
- **`packaging/tests`:** 159 ×3.

## Ghi chú
- Agent tự nhận lỗi: Git Bash đổi `/VERYSILENT` thành đường dẫn, nên Setup mở trình hướng dẫn. Agent dừng đúng tiến trình mình đã mở rồi chạy lại từ PowerShell. Chấp nhận.
- Lượt gỡ cài tay không có `/KEEPDATA` nên xóa luôn dữ liệu thử. Smoke đã phủ trường hợp `/KEEPDATA`.

## Chưa kiểm, chuyển sang nghiệm thu của chủ dự án (đợt 93)
- cửa sổ desktop;
- Sáng / Tối / Theo Windows;
- tự kiểm gói khi mở app;
- nút "Mở trang Gói ngôn ngữ" sau `ERR_PACK_INVALID`;
- số phiên bản hiển thị;
- micro thật.
