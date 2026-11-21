# Plan phiên 023: scripts, TRÊN MÁY (S-023: thử ngưỡng VAD ngoại tuyến cho tiếng Việt)

Mã: S-023 (v5, trục A) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.4.0 · Làn S-023 (`.plans/lanes/wave66.toml`).

**Đọc trước:**
- `results/survey/s022_report.md`: phần chẩn đoán tiếng Việt và mã VAD replay của S-022;
- `engine/workflows/recognize_speech/configs.toml`: tham số VAD hiện tại là `vad_threshold 0.5`, `vad_min_silence_ms 450`, `vad_min_speech_ms 250`. **Chỉ đọc.**

## Mục tiêu

Ở tiếng Việt, Silero VAD coi những chỗ chưa im hẳn là lặng, nên engine ngắt 716 lần trong khi chỉ có 215 câu gốc. Phiên này đo xem **chỉnh tham số VAD** giảm được bao nhiêu chỗ ngắt sai mà không làm mất những chỗ ngắt đúng. Kết quả dùng để quyết định:
- có thêm ngưỡng VAD riêng theo ngôn ngữ vào cấu hình engine hay không;
- A2 còn phải cải thiện bao nhiêu.

## Việc

1. **Dùng lại cách VAD replay của S-022:** Silero ONNX qua sherpa-onnx, cùng cửa sổ và luồng như engine. Chạy trên 4 bộ dev `-v3`. Không đọc `v5test-*`.
2. **Lưới tham số:**
   - `vad_threshold` ∈ {0,40; 0,50; 0,60; 0,70};
   - `vad_min_silence_ms` ∈ {450; 600; 800};
   - các tham số khác giữ nguyên.
3. **Với mỗi cấu hình, mỗi bộ, ghi:**
   - số chỗ ngắt mỗi phút;
   - F1 ranh giới mức thời gian, dung sai ±500 ms, tính chung và theo từng mức lặng chèn;
   - tỉ lệ cắt vụn (đoạn < 1,5 s);
   - **số chỗ ngắt nằm giữa câu gốc**;
   - độ trễ phát hiện hết câu ước tính bằng `min_silence`.
4. **Bảng so sánh:** cấu hình hiện tại (0,50 / 450) với các cấu hình còn lại. Đánh dấu cấu hình tốt nhất cho vi, và xem cấu hình đó có làm hỏng en/ru không.
5. **Test** 3 lần, có phép cắn cho bộ đếm chỗ ngắt giữa câu.

## Giao

`results/survey/s023_report.md`:
- các bảng so sánh;
- cấu hình đề xuất cho từng ngôn ngữ;
- mục **chưa kiểm**.

Lưu ý: kết quả là VAD đo ngoại tuyến, không phải engine đầy đủ, nên báo cáo không kết luận gì về độ trễ chốt câu thật. Kèm khối checkpoint.

## Không làm

- Chỉ ghi `scripts/punct_survey/**` (dùng chung mã VAD replay của S-022) và `results/survey/s023_*`.
- Không sửa `engine/`.
- Không `pip install`, không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.
