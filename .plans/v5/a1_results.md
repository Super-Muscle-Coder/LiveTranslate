# A1: so kết quả S-022 với khóa (`lock_a1_v5.md`). Kết luận: **Chọn `horizon_small`**, chờ chủ dự án xác nhận

Orchestrator, 21/11/2026. Mô hình: `Horizon-Labs/multilingual-punctuation-truecase`, bản `small` (140M, ONNX, embedding int8).

| # | Ngưỡng | horizon_small | Kết quả |
|---|---|---|---|
| P1 | gộp vi+en+ru ≥ 0,413 + 0,25 = 0,663; mỗi ngôn ngữ ≥ số nền của nó + 0,15 | gộp 0,785; vi 0,723 (nền 0,339); en 0,824 (nền 0,533); ru 0,792 (nền 0,393) | ✓ |
| P2 | ≥ 0,50 ở chỗ nối có lặng 150–350 ms | 0,568 | ✓ |
| P3 | dấu `.` ≥ 0,60 | 0,822 | ✓ |
| P4 | dấu `,` ≥ 0,40 | 0,767 | ✓ |
| P5 | ≤ 150 ms | p95 106,9 ms (vi 88,6 / en 89,0 / ru 107,2) | ✓ (máy nền 8 % lúc bắt đầu, 24,6 % lúc kết thúc) |
| P6 | RAM thêm ≤ 800 MB | 353 MB | ✓ |
| P7 | zip ≤ 450 MB | 231,6 MB; bộ cài ước khoảng 2,15 GB, dưới ngưỡng 2,5 GB | ✓ |
| P8 | giấy phép, không PyTorch | Apache-2.0 (kèm NOTICE của mmBERT, giấy phép MIT); chạy bằng **onnxruntime**, là thư viện mới cho engine | ✓, nhưng **thư viện mới cần chủ dự án duyệt** |
| P9 | (thêm) dấu `.` tiếng Đức | 0,927 | có hỗ trợ |

**Các ứng viên khác:**
- `horizon_base` trượt P5 (253 ms) và P7 (545 MB).
- `xlmr47` không có tiếng Việt, và trượt P5, P6, P7.
- Hai mô hình sherpa chỉ có tiếng Anh.

**Tiếng Việt bị ngắt quá nhiều: đã tìm ra nguyên nhân chính.**
- Ở tiếng Việt, những chỗ Silero VAD coi là lặng ≥ 450 ms phần lớn **không thật sự im**. Mức âm ở đó trung vị −13,6 dB so với RMS của câu, trong khi en là −22,3 dB, ru là −25,2 dB.
- Nguyên nhân không phải tạp âm do khuếch đại.
- Tách câu theo dấu câu (A2) sẽ gộp lại những đoạn bị ngắt sai này.
