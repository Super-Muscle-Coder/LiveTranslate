# Audit B-015 (A0 baseline), S-020b, S-021b, wave 61, 21/11/2026

## S-021b: PASS
- Đã đo lại D2 khi máy yên. Đối chiếu với khóa: **Làm** (`.plans/v5/b0_de_results.md`), chờ chủ dự án xác nhận.
- Kroko không nạp được. D5 và D6 không rõ giấy phép. Không có `pip install`.

## S-020b: PASS
- Chỉ `answer_key.json` của L2-ARCTIC có thay đổi.
- `speaker` trùng `speaker_id`, chỉ khác chữ hoa/thường. Chấp nhận bỏ `speaker`.
- 160 tệp wav giữ nguyên SHA-256.
- Có test đối chiếu với hợp đồng và có phép cắn.

## B-015: mã PASS, nhưng **số nền A0 chưa dùng được**
- Mã `score_longform` khớp hợp đồng 2.4.0.
- Test bench 894 + 11 skipped ×3; contract + build_pack 235.
- Ba test cũ được sửa có lý do: hai test ghim phiên bản hợp đồng lên 2.4.0, một test thêm lệnh `longform-score` vào bảng lệnh Main.
- Agent tự bắt được lỗi tính độ dài câu sau lần cắt cưỡng bức. Log chạy trước khi sửa vẫn được giữ.

**Phát hiện của Orchestrator khi kiểm lại (21/11)**

Mỗi câu FLEURS có sẵn **khoảng lặng ở cuối tệp**. Đo năng lượng trên 8 đoạn dev đầu tiên, ngưỡng 5 % đỉnh, khung 20 ms:

| Bộ | Lặng cuối câu, trung vị | p90 |
|---|---|---|
| ru | 870 ms | 1540 ms |
| vi | 600 ms | 1420 ms |
| en | 280 ms | 1420 ms |

Hệ quả:
1. **Ranh giới đáp án đặt ở cuối tệp, không ở chỗ hết tiếng nói.** Engine chốt câu ở chỗ hết tiếng nói cộng 450 ms, nên sớm hơn đáp án 0,4–1,5 s và nằm ngoài dung sai ±500 ms. Điều này giải thích F1 ranh giới của ru chỉ 0,11 (câu 2 của agent).
2. **Khoảng lặng thật lớn hơn nhiều so với `gap_ms` ghi trong đáp án**: khoảng lặng chèn thêm cộng lặng cuối câu trước cộng lặng đầu câu sau. Vì vậy bảng theo từng mức khoảng lặng không phản ánh đúng, và bộ dữ liệu **chưa mô phỏng được lời nói liền** như mục tiêu A0.
3. Không phải lỗi thang thời gian: `end_ms` của câu cuối khớp đúng độ dài wav ở cả ba bộ (16 kHz).

**Hệ quả:** phải dựng lại dữ liệu trước khi chốt số nền. Cụ thể là **S-020c**: cắt lặng đầu và cuối của từng câu bằng VAD trước khi nối, ghi lại khoảng lặng thật, dựng lại cả dev lẫn test (không mở chữ của test). Sau đó chạy lại B-015.

**Quyết định về dấu câu (câu 1 của agent):** `punctuation` để null khi chữ của ASR **hoặc** đáp án không có dấu câu. Đây là làm rõ mô tả trong hợp đồng 2.4.0, không đổi hình dạng kiểu.

**Phát hiện phụ quan trọng (vẫn đúng sau khi dựng lại dữ liệu):**
- Engine cắt cưỡng bức khoảng mỗi 8 s, nên không câu nào dài quá 9 s. Vấn đề là **cắt sai chỗ**, không phải câu quá dài. Đây là đích của A2.
- Dấu `?` và `!` không xuất hiện ở bất kỳ ngôn ngữ nào.
