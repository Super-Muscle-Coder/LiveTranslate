# Plan phiên 020c: scripts, TRÊN MÁY (S-020c: dựng lại bộ A0 sau khi cắt lặng đầu và cuối mỗi câu)

Mã: S-020c (v5, A0) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.4.0 · Làn S-020c (`.plans/lanes/wave62.toml`).
Chạy trên máy. Không cần mạng: dùng lại dữ liệu đã tải.

**Đọc trước:**
- `.reviews/audits/bench/audit_bench_b015.md` (phần "Phát hiện của Orchestrator");
- `scripts/a0_data/` (S-020 và S-020b);
- `longform_*` trong `.contracts/data_schema.yaml`.

## Lý do

Mỗi câu FLEURS có sẵn khoảng lặng ở cuối tệp. Trung vị đo được: ru 870 ms, vi 600 ms, en 280 ms. Vì vậy:
- ranh giới đáp án nằm ở cuối tệp chứ không ở chỗ hết tiếng nói;
- khoảng lặng thật giữa hai câu lớn hơn nhiều so với `gap_ms`;
- bộ dữ liệu chưa mô phỏng được lời nói liền.

## Việc

1. **Cắt lặng đầu và cuối của từng câu gốc trước khi nối.**
   - Dùng Silero VAD bản ONNX qua sherpa-onnx (mô hình `E:\LiveTranslate_models\silero_vad`). Giữ đệm 50 ms ở mỗi đầu. Ghi tham số đã dùng.
   - Nếu VAD bỏ mất tiếng ở một câu (câu ngắn hơn 1 s sau khi cắt), bỏ câu đó và ghi lý do.
2. **Nối lại với khoảng lặng như S-020:** hạt `20261120`, chọn từ {150, 250, 350, 600, 900} ms, kèm tạp âm nền nhẹ cắt từ chính phần lặng đã cắt ra.
   - `gap_ms` trong đáp án lúc này là khoảng lặng thật giữa hai câu.
   - `position_ms` là chỗ hết tiếng nói của câu trước.
3. **Dựng lại cả 7 bộ** (`v5dev-*` và `v5test-*`):
   - đặt tên mới có hậu tố `-v2`, ví dụ `v5dev-vi-longform-v2`;
   - **giữ nguyên bộ cũ**, không xóa;
   - bộ test: không mở, không in chữ.
   - `answer_key.json` phải khớp đúng kiểu `longform_answer_key`; dùng test của S-020b.
4. **Kiểm lại bằng chính phép đo của audit.** Đo năng lượng (ngưỡng 5 % đỉnh, khung 20 ms) quanh mỗi ranh giới trên các bộ dev mới. Lặng thật giữa hai câu phải nằm trong khoảng `gap_ms` ± 100 ms ở ít nhất 90 % ranh giới. Ghi bảng trước và sau theo từng ngôn ngữ.
5. **Test** ×3, có phép cắn: cắt lặng không làm mất tiếng; `position_ms` trùng chỗ hết tiếng nói; không dùng câu nào của t7.

## Giao

`results/survey/s020c_report.md`:
- bảng các bộ;
- số câu bị loại;
- bảng lặng thật trước và sau;
- hash của các tệp;
- mục **chưa kiểm**.

Kèm khối checkpoint.

## Không làm

- Chỉ ghi `scripts/a0_data/**` và `results/survey/s020c_*`. Ngoài kho chỉ ghi `E:\LiveTranslateData\datasets\v5*-v2`.
- Không xóa hay sửa các bộ cũ.
- Không `pip install`, không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Bước 4 không đạt 90 %.
- Số câu bị loại vượt 10 % ở một bộ.
