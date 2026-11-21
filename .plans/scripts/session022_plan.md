# Plan phiên 022: scripts, TRÊN MÁY (S-022 = A1: khảo sát mô hình khôi phục dấu câu và tách câu theo nghĩa; kiểm vì sao tiếng Việt bị ngắt quá nhiều)

Mã: S-022 (v5, trục A) · Soạn: Orchestrator, 21/11/2026 · Hợp đồng 2.4.0 · Làn S-022 (`.plans/lanes/wave65.toml`).

Chạy trên máy, **cần mạng**. Bước đo thời gian cần máy yên.

**Đọc trước:**
- **`.plans/v5/lock_a1_v5.md`**: ngưỡng đã khóa. Bạn chỉ đo, **không** kết luận;
- `.reviews/audits/bench/audit_bench_b015v3.md`;
- `results/bench/b015v3_report.md`;
- `scripts/de_survey/` (mẫu đo của S-021).

## Nguồn được phép tải

Mô hình lưu vào `E:\LiveTranslate_models\punct_<tên>\`. Ghi URL, kích thước và SHA-256 vào `results/survey/s022_models.jsonl`.

- **P-A:** `1-800-BAD-CODE/xlm-roberta_punctuation_fullstop_truecase` trên Hugging Face (có bản ONNX, nhiều ngôn ngữ). Kiểm xem mô hình có vi, ru, de hay không.
- **P-B:** các mô hình dấu câu chính thức trong GitHub release `k2-fsa/sherpa-onnx` (`punctuation-models`). Ghi rõ từng mô hình hỗ trợ những ngôn ngữ nào. Mô hình chỉ có zh/en thì vẫn đo cho en.
- **P-C:** các mô hình dấu câu nhiều ngôn ngữ khác trên Hugging Face có bản ONNX hoặc chuyển được sang ONNX hay CTranslate2 **mà không cần PyTorch lúc chạy**. Tối đa 2 mô hình. Ghi lý do chọn.

**Giấy phép:** lưu vào `results/survey/licenses/punct_<tên>/2026-11-21/`.

**Thư viện:**
- Được dùng `onnxruntime` **chỉ trong venv `scripts\survey`**: kiểm xem đã có chưa; nếu chưa có thì được cài một lần, ghi phiên bản. Venv này chỉ làn S-022 dùng trong đợt này.
- Không cài gì vào engine.

## Việc

1. **Mã** đặt ở `scripts/punct_survey/`.
2. **Chuẩn bị chữ:**
   - đọc `final_emitted.text` từ nhật ký của 4 lượt B-015 trên bộ `-v3` (đường dẫn trong `results/bench/b015v3_runs_*.json`);
   - ghép theo từng đoạn, bỏ dấu câu và chữ hoa.

   Đáp án lấy từ `answer_key.json` của 4 bộ dev `-v3`. Không đọc `v5test-*`.
3. **Số nền:** ranh giới tại chỗ engine chốt câu, gióng hàng từ với câu gốc, tính F1.
4. **Với mỗi ứng viên**, tính P1 đến P7 theo khóa.
   - Cửa sổ trượt 64 từ, bước 32. Ghi rõ cách gộp các cửa sổ chồng nhau.
   - P5 đo 3 lần lặp, bỏ lần đầu, `num_threads` 1, máy yên. Ghi tải nền.
   - P9: chạy FLEURS de, 50 câu đã có ở `public\fleurs_de`.
5. **Kiểm vì sao tiếng Việt bị ngắt quá nhiều (716 so với 215):**
   - Trên `v5dev-vi-longform-v3`, đo các quãng lặng **bên trong câu gốc** (không phải ranh giới), dùng phép đo năng lượng như S-020d, và tỉ lệ quãng lặng ≥ 450 ms.
   - Đối chiếu với vị trí engine chốt câu.
   - So với en và ru.
   - Kết luận là "do quãng nghỉ giữa câu" hoặc "do tạp âm sau khuếch đại", kèm số đo.
6. **Test** ×3, có phép cắn cho:
   - gióng hàng từ;
   - tách câu tại dấu;
   - không đọc `v5test-*`.

## Giao

**Báo cáo** `results/survey/s022_report.md` gồm:
- bảng số nền;
- bảng ứng viên theo P1 đến P9;
- phần chẩn đoán tiếng Việt;
- giấy phép;
- nếu ứng viên tốt nhất cần thêm thư viện vào engine (P8): ghi tên, phiên bản, kích thước;
- mục **chưa kiểm**.

**Không ghi kết luận.** Số thô để ở `results/survey/s022_*`. Kèm khối checkpoint.

## Không làm

- Chỉ ghi vào:
  - `scripts/punct_survey/**`;
  - `results/survey/s022_*`;
  - `results/survey/licenses/punct_*/**`.

  Ngoài kho chỉ ghi `E:\LiveTranslate_models\punct_*`.
- Không sửa `engine/`, `bench/` hay hợp đồng.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

- Không ứng viên nào chạy được mà không cần PyTorch lúc chạy.
- Không ứng viên nào hỗ trợ tiếng Việt.
- Nhật ký B-015 không có `final_emitted.text`.
