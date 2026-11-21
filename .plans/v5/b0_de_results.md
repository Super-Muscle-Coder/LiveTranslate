# B0-de: so S-021 với khóa (`lock_b0_de.md`) — **chưa kết luận**

Orchestrator, 20/11/2026. Mọi số đo ở đây là tự động, sơ bộ.

| # | Ngưỡng | Ứng viên tốt nhất | Kết quả |
|---|---|---|---|
| G1 | WER ≤ 12 % | D1 Parakeet v3 6,28 %; D2 fastconformer-de 6,76 % | ✓ |
| G3 | p95 ≤ 1,0 s | D1 3,2 s; D2 2,6 s (máy nền 21 %) | **✗ cả hai** |
| G4 | en↔de ≥ 50 | 60,22 / 64,58 | ✓ |
| G5 | vi↔de ≥ 40 | qua tiếng Anh: 48,79 / 52,55 (đi thẳng: 39,22 / 42,90) | ✓ |
| G6 | Giảm ≤ 5 điểm, hoặc ASR tự sinh dấu câu và đạt G1 | Giảm 10,07 điểm; nhưng D1 300/300 và D2 297/300 câu tự sinh dấu câu, cả hai đạt G1 | ✓ (qua nhánh "hoặc") |
| G7 | ≤ 6 GB | 3751 MB (de+ru+en) | ✓ |
| G8 | Giấy phép đủ | D2: archive không kèm tệp giấy phép. D1: chưa lưu ở phiên này | **chưa đủ** |
| G9 | ≤ 850 MB | D1 786,5 MB; D2 277,2 MB | ✓ |

**Đọc kết quả:**
- Với hai ứng viên đã đo, theo khóa thì là **Không làm**, vì trượt G3 và G8 chưa đủ.
- Nhưng khóa áp trên **ứng viên tốt nhất**, mà khảo sát chưa đo hết. Các zipformer de nhỏ trong release sherpa-onnx (ví dụ Kroko) chưa được đo.
- Tiền lệ tiếng Nga: cùng cách đo, mô hình lớn cũng trượt G3 (GigaAM p95 2,8 s; Parakeet v3 2,5 s). Chỉ Vosk zipformer nhỏ đạt (0,43 s), và gói phát hành dùng chính Vosk.
- **Đề xuất: mở S-021b** để đo các zipformer de nhỏ và lưu đủ giấy phép, rồi mới kết luận theo khóa. Khóa không đổi.

## Cập nhật 21/11 sau S-021b: kết luận theo khóa là **Làm** (chờ chủ dự án xác nhận)

| # | Ứng viên chọn: D2 `stt_de_fastconformer` transducer int8 | Kết quả |
|---|---|---|
| G1 | WER 6,76 % | ✓ |
| G3 | p95 838 ms, đo khi máy yên (nền 6 %; lần đo trước là 2597 ms khi nền 21 %) | ✓ |
| G4 / G5 | en↔de 60,22 / 64,58; vi↔de qua tiếng Anh 48,79 / 52,55 | ✓ |
| G6 | 297/300 câu tự sinh dấu câu, và đạt G1 | ✓ |
| G7 | đỉnh 2949 MB (de+ru+en) | ✓ |
| G8 | Giấy phép D2: CC-BY-4.0, model card Hugging Face đã lưu; opus-mt: đã lưu ở S-021 | ✓ |
| G9 | khoảng 277 MB, ước tính, chưa dựng gói thật | ✓ |

**Ghi chú:**
- Đo lại khi máy yên là việc plan S-021b đã giao từ trước, nên không tính là sửa ngưỡng.
- D5 và D6 chưa rõ giấy phép, nhưng không phải ứng viên chọn.
- D4 Kroko không nạp được trên sherpa-onnx 1.13.8.
- Không có người đọc tiếng Đức, nên mọi số đều là tự động, sơ bộ.

**Chủ dự án xác nhận Làm (21/11).**
