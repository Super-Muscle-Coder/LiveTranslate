# Plan phiên 039: engine, TRÊN MÁY (E-029: chốt ở chỗ cắt cưỡng bức có mô hình xác nhận, và số từ tối thiểu cho quy tắc nghĩa)

Mã: E-029 (v5, A2, chỉnh trên bộ dev) · Soạn: Orchestrator, 23/11/2026 · Hợp đồng **2.7.0** · Làn E-029 (`.plans/lanes/wave77.toml`).

Phiên nhỏ. Cài đúng cấu hình **V2 + V4 (M = 4)** đã chọn bằng mô phỏng S-026 (`.reviews/audits/scripts/audit_scripts_s026.md`).

## Đọc trước

- `CLAUDE.md`;
- skill `wca-implementation` (`07`, `08`);
- `results/survey/s026_report.md`: định nghĩa V2 và V4, cùng mã mô phỏng `scripts/punct_survey/s026_*.py`. **Engine phải làm đúng như mô phỏng**;
- `results/engine/e027_report.md` và checkpoint `recognize_speech`;
- `.plans/v5/lock_a2_v5.md`.

## Việc

Cả hai quy tắc chỉ chạy khi cờ `sentence_assembly` bật. Khi cờ tắt, engine giữ **y hệt** 4.0.x như E-027 đã chứng minh, kể cả test golden.

1. **V2, xác nhận bằng mô hình ở chỗ cắt cưỡng bức.** Khi ASR chốt một đoạn vì cắt cưỡng bức (`forced_cut`), áp đúng quy tắc "lặng có mô hình xác nhận" hiện có: chạy mô hình trên cuối sổ; nếu từ cuối mang `. ? !` với xác suất ≥ θ thì chốt.
   - Khác quy tắc lặng ở một điểm: **không có nhánh `Y_max`**, vì người nói vẫn đang nói.
   - Bật hoặc tắt bằng khóa trong `configs.toml`, mặc định bật.
2. **V4, số từ tối thiểu cho quy tắc nghĩa.** Không chốt theo quy tắc nghĩa (quy tắc 1) khi câu có ít hơn M từ. M đặt trong `configs.toml`, mặc định 4.
   - Lặng có mô hình xác nhận, V2, độ dài và xả **vẫn chốt như cũ**, không bị M chặn.
3. **Sự kiện.** `sentence_committed` giữ đúng định dạng đã làm rõ.
   - Lần chốt theo V2 cần một giá trị `reason`. Nếu hợp đồng chưa có giá trị nào hợp, **dừng và báo**, không tự thêm. Có thể ghi là `model` hoặc `pause`, đúng như cách S-026 đếm; ghi rõ chọn cái nào và vì sao.
4. **Tham số khác giữ nguyên:** K = 2, θ = 0,7, `Y_max` = 3000 ms, N = 60, W = 64.

### Test

- **Test đơn vị:**
  - V2 chốt khi xác suất ≥ θ và không chốt khi < θ;
  - V2 không bao giờ đi nhánh `Y_max`;
  - V4 chặn quy tắc nghĩa khi câu dưới M từ, nhưng không chặn lặng, V2, độ dài hay xả;
  - tắt V2 bằng cấu hình thì engine quay về hành vi E-027.
- **Ít nhất 3 phép cắn:**
  - V2 bỏ kiểm θ;
  - V4 chặn cả quy tắc lặng;
  - V2 đi nhánh `Y_max`.
- **Đối chiếu với mô phỏng:** dùng clip `vi-dev-001` và clip en đầu tiên như E-027. Ranh giới engine chốt phải trùng ranh giới `s026` với cấu hình V2 + V4 (M = 4). Ghi rõ mức lệch.
- **Golden cờ tắt:** vẫn xanh.
- **Chạy:** `recognize_speech`, `translate_live`, `contract`, `main` ×3. Sau đó chạy toàn bộ engine một lần, với `LT_PACKS_DIR=E:\LiveTranslate_models\packs` và `LT_MODELS_DIR=E:\LiveTranslate_models`.

## Giao

`results/engine/e029_report.md`, gồm:
- thay đổi;
- giá trị `reason` của V2;
- số test và phép cắn;
- kết quả đối chiếu mô phỏng;
- mục **chưa kiểm**.

Cập nhật checkpoint `recognize_speech`.

## Không làm

- Chỉ ghi `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và `results/engine/e029_*`.
- Không đổi hợp đồng. Không sửa `ui/`, `bench/`, `scripts/`.
- Không cài V1 (dấu câu trong chữ tạm), V3 hay V5.
- Không đo cổng: B-019b làm việc đó.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Engine không biết một đoạn ASR được chốt vì cắt cưỡng bức hay vì lặng.
- V2 cần một giá trị `reason` mới cho `sentence_committed`.
- Đối chiếu mô phỏng lệch nhiều hơn vài ranh giới.
