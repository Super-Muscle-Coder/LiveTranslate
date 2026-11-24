# Plan phiên 028: scripts, TRÊN MÁY (S-027: chấm cổng A2 trên bộ test, đúng một lần)

Mã: S-027 (v5, A2, bộ test) · Soạn: Orchestrator, 24/11/2026 · Hợp đồng **2.7.0** · Làn S-027 (`.plans/lanes/wave81.toml`).

Chạy sau khi B-020 xong và đã audit. Không cần máy yên.

## Đọc trước

- `.plans/v5/lock_a2_v5.md`, mục bộ test;
- `.plans/scripts/session027_plan.md` và `results/survey/s025b_report.md`: cách chấm;
- `results/bench/b020_report.md` và `b020_log_index.json`.

## Việc

0. **Mở bộ test có kiểm soát.** Bộ bảo vệ hiện chặn `v5test-*`. Thêm **một** cờ tường minh, ví dụ biến môi trường `LT_S025_ALLOW_TEST=1`:
   - chỉ khi có cờ, mã mới được đọc `answer_key` và câu FLORES của bộ test;
   - không có cờ thì vẫn chặn như cũ;
   - test bảo vệ hiện có phải vẫn xanh khi không đặt cờ;
   - thêm một test cho hành vi có cờ, dùng **dữ liệu giả**, không dùng bộ test thật.
0b. **Kiểm sạch của 6 lượt B-020 trước khi chấm.** Chỉ đọc nhật ký, không cần đọc đáp án. Mỗi lượt phải:
   - có `source_ended`, không mã lỗi;
   - có `chunks_dropped` = 0;
   - đủ 40 clip.

   Lượt en cờ bật phải có ít nhất một lần chốt theo V2: `reason=pause` trong vòng 200 ms theo `stream_ms` sau `forced_cut`.

   Thiếu một điều kiện thì **dừng và báo**, không chấm.
1. **Chấm bằng đúng mã S-025/S-025b:**
   - lượt bật và lượt tắt đều lấy từ B-020;
   - B-020 chỉ có 3 bộ vi, en, ru; không có bộ test en-l2vi (sửa 24/11). Không cổng nào của bộ test cần en-l2vi.
   - chạy **một lần**. Chỉ được chạy lại khi mã lỗi kỹ thuật (crash, đường dẫn sai), không phải vì kết quả, và ghi rõ.
2. **Các cổng của bộ test:**
   - G1: F1 gộp vi+en+ru ≥ 0,58;
   - G2: F1 vi ≥ 0,45;
   - G4, G5: ngưỡng như bộ dev, gộp vi+en+ru, kèm số từng bộ;
   - G7: chrF++ gộp không giảm; mỗi chiều dịch giảm không quá 1 điểm.

   Các chỉ số khác (G3, G6, G8, G9) ghi **để tham khảo**, không kết luận.
3. **Đặt cạnh số dev (S-025b)** để thấy độ lệch dev và test. **Không giải thích bằng cách chỉnh gì cả.**

### Test

Chạy `scripts/punct_survey/tests` ×3, phải 0 failed, **sau** lần sửa mã cuối. Lượt chấm thật phải chạy sau 3 lượt test.

## Giao

`results/survey/s027_report.md`, gồm:
- bảng cổng bộ test;
- so sánh dev và test;
- mục **chưa kiểm**.

**Chỉ có số tổng hợp, không trích chữ nào của bộ test.** Cuối báo cáo có khối checkpoint.

## Không làm

- Chỉ ghi `scripts/punct_survey/**` và `results/survey/s027_*`.
- Không sửa `engine/`, `bench/`, hợp đồng.
- Không đổi ngưỡng hay tham số.
- Không in chữ của bộ test.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
