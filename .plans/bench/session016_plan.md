# Plan phiên B-015: bench, TRÊN MÁY (A0 đo nền: chốt câu và dấu câu trên lời nói dài, chỉ bộ phát triển)

Mã: B-015 (v5, trục A, bậc A0) · Soạn: Orchestrator, 20/11/2026 · Hợp đồng 2.3.0 · Làn B-015 (`.plans/lanes/wave61.toml`).
Chạy trên máy với gói thật. Bước đo thời gian cần máy yên. Nếu S-021b đang đo thời gian, chạy sau hoặc ghi rõ tải nền.

**Đọc trước:**
- `CLAUDE.md`;
- skill `wca-implementation` (`SKILL.md`, `07`, `08`);
- hai tệp hợp đồng (các workflow bench: `run_replay`, `score_run`, `summarize_runs`);
- `.plans/v5_scope.md` (mục 3 và 8);
- `results/survey/s020_report.md`;
- `bench/README_dev.md`.

## Mục tiêu

Lấy **số nền** về cách engine hiện tại (4.0.1, gói `packs_release_v4`) xử lý lời nói dài, nói liền. Đo trên **4 bộ dev**:
- `v5dev-vi-longform`;
- `v5dev-en-longform`;
- `v5dev-ru-longform`;
- `v5dev-en-l2vi-longform`.

**Không chạy bộ `v5test-*`**: bộ test chỉ dùng một lần, ở cuối trục A.

## Chỉ số

Số đáp án lấy từ `answer_key.json` của S-020.

1. **Độ dài câu phụ đề đã chốt:**
   - phân bố theo giây và theo số từ: trung vị, p90, p99, lớn nhất;
   - tỉ lệ câu dài hơn 15 s và tỉ lệ câu dài hơn 30 từ.
2. **F1 ranh giới câu:** ranh giới chốt câu của engine so với ranh giới câu gốc, dung sai ±500 ms. Tách riêng theo từng mức khoảng lặng đã chèn (150, 250, 350, 600, 900 ms).
3. **F1 dấu câu** theo từng loại (`.`, `,`, `?`, `!`), so với `raw_transcription` sau khi gióng hàng từ. Nếu ASR của một ngôn ngữ không sinh dấu câu thì ghi "không có dấu", không tính F1.
4. **Độ trễ chốt câu** p50/p95, đo như các phiên bench trước.
5. **Tỉ lệ câu bị cắt vụn:** câu ngắn hơn 1,5 s mà không trùng ranh giới gốc.

## Phase 1: kiểm hợp đồng trước khi viết mã (dừng và báo)

Xác định cách tính các chỉ số trên mà **không đổi hợp đồng**:
- dùng `run_replay` để chạy engine như hiện có;
- phần chấm điểm thì kiểm xem `score_run` và `summarize_runs` có chứa được các chỉ số này mà không thêm trường, không thêm điểm giao tiếp hay không.

Nếu chứa được: viết rõ cách làm rồi đi tiếp.

Nếu phải thêm vào hợp đồng (kiểu dữ liệu đầu ra, workflow chấm mới): **dừng và báo**, kèm đề xuất cụ thể là thêm trường hay kiểu nào, ở workflow nào. Đề xuất phải là **mở rộng**, không phá vỡ. Orchestrator sẽ duyệt hợp đồng 2.4.0 trước khi bạn viết mã.

## Phase 2: sau khi đường đi đã rõ

1. Chạy 4 bộ dev, mỗi bộ chạy 2 lần để thấy độ dao động.
2. Tính các chỉ số.
3. Test có phép cắn cho phần chấm mới:
   - gióng hàng từ;
   - đếm ranh giới trong dung sai;
   - không bao giờ đọc bộ `v5test-*`.
4. Chạy bộ test bench ×3. Mốc: contract + build_pack 228, toàn bộ 861 + 11 skipped.

## Giao

Báo cáo `results/bench/b015_report.md`:
- bảng chỉ số theo từng bộ;
- 5 ví dụ câu dài nhất, trích **tối đa 30 từ** mỗi câu, **chỉ từ bộ dev**;
- mục **chưa kiểm**.

Số đo thô để ở `results/bench/b015_*`. Kèm khối checkpoint.

## Không làm

- Chỉ ghi vào `bench/**` và `results/bench/b015_*`.
- Không sửa `engine/`, không sửa hợp đồng.
- Không chạy `v5test-*`.
- Không `pip install`, không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Cần đổi hợp đồng (Phase 1).
- Engine trả lỗi trên lời nói dài, ví dụ lỗi 422 hai chặng hoặc crash. Ghi lại log, không tự sửa engine.
