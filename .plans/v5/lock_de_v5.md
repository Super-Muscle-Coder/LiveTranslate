# Khóa tiếng Đức với ghép câu (N5), khóa 25/11/2026, **trước** B-022

**Bộ dữ liệu:** `v5chk-de-longform-v3` (S-028). 40 clip, chỉ giọng nam, dựng từ phần test của FLEURS-de. Bộ này đã dùng để chọn mô hình ASR ở S-021, nhưng tham số ghép câu chưa từng chỉnh trên de.

**Tham số ghép câu giữ nguyên như đã chốt sau bộ test:** K = 2, θ = 0,7, `Y_max` = 3000 ms, N = 60, W = 64, V2 bật, M = 4. **Không chỉnh gì cho de.**

**Cấu hình đo:**
- một làn de, đích dịch en và vi (vi qua en, như bản phát hành);
- gói từ `packs_release_v5`;
- cờ tắt và cờ bật, mỗi bên 1 lượt.

**Cách tính:** đúng mã S-025b, F1 mức chữ.

| Cổng | Ngưỡng |
|---|---|
| D1: F1 ranh giới mức chữ | bật ≥ tắt + 0,10 |
| D2: cắt vụn (định nghĩa B-015) | bật ≤ tắt |
| D3: chrF++ mức clip so với FLORES | de→en và de→vi, mỗi chiều: bật ≥ tắt − 1,0 |
| D4: độ trễ chốt câu, bật | nói liền (lặng < 450 ms): p50 ≤ 2,6 s, p95 ≤ 6,5 s; có lặng (≥ 450 ms): p50 ≤ 1,2 s, p95 ≤ 4,5 s |
| D5: kỹ thuật | không crash, `source_ended`, `chunks_dropped` 0, có `pack_loaded` của gói `punct` và có `punct_applied` |

**Kết luận:**
- **Đạt cả 5:** giữ `de` trong gói `punct`; ghép câu bật cho de như các ngôn ngữ khác.
- **Trượt bất kỳ cổng nào:** bỏ `de` khỏi danh sách ngôn ngữ của gói `punct` (sửa dữ liệu gói, dựng lại gói). Làn de chạy đường 4.0.x qua `punct_pack = null`. Không viết nhánh riêng cho de trong code. Ghi vào ghi chú phát hành.
- **Không đo lại để cố cho đạt.**

## Bổ sung ngày 26/11/2026 (sau B-022, **trước** khi chấm D1–D4)

**Vấn đề:** B-022 cho thấy `replay_order` chỉ nhận **một hướng dịch mỗi lượt**. Hai lượt đã chạy là de→vi (qua en). Nhật ký không ghi chữ en trung gian, nên D3 de→en chưa đo được. Lỗi nằm ở khóa: Orchestrator giả định một làn có hai đích song song.

**Quyết định, chốt trước khi xem bất kỳ số mức chữ nào:**
1. **D1, D2, D4 và D3 de→vi** chấm trên hai lượt B-022 (de→vi), đúng như đã chạy.
2. **D3 de→en** chấm trên **hai lượt mới** của B-022b (de→en, cờ tắt và cờ bật, cùng gói, cùng bộ, máy yên).
3. **D5** phải đạt ở **cả bốn** lượt.
4. Hai lượt de→en **không** dùng để tính lại D1, D2, D4, và không được chọn lượt nào tốt hơn. Số D1, D2, D4 của de→en chỉ ghi để tham khảo, như độ biến thiên giữa các lượt.
