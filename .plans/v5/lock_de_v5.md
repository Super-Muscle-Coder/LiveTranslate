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
