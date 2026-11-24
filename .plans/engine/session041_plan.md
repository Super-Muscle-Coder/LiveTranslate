# Plan phiên 041: engine, TRÊN MÁY (E-031: gói punct nạp lỗi thì làn chạy như 4.0.x; ghim hợp đồng 2.8.0)

Mã: E-031 (v5, độ bền) · Soạn: Orchestrator, 24/11/2026 · Hợp đồng **2.8.0** · Làn E-031 (`.plans/lanes/wave83.toml`).

**Phiên nhỏ, không cần máy yên.**

Căn cứ: audit E-030 mục 3. Khi ghép câu đã bật mặc định, một gói `punct` hỏng hoặc `onnxruntime` lỗi trên máy người dùng (diệt virus, thiếu runtime C++, xung đột DLL, CPU cũ) sẽ chặn **mọi phiên**. Chủ dự án duyệt hợp đồng 2.8.0 ngày 24/11.

## Đọc trước

- `CLAUDE.md`;
- skill `wca-implementation` (`07`, `08`);
- hợp đồng 2.8.0: lịch sử phiên bản v2.8.0 ở đầu `data_schema.yaml`, mô tả `recognize_speech`, định dạng `pack.pack_load_failed` (làm rõ 22/11);
- `results/engine/e026_report.md` (đường nạp gói `punct`, số lần thử);
- `results/engine/e030_report.md` mục "Cần Orchestrator quyết";
- `.reviews/audits/engine/audit_engine_e030.md`.

## Việc

1. **Gói `punct` nạp lỗi thì không chặn phiên.** Lỗi gồm:
   - tệp `model.onnx`, `tokenizer.json` hoặc `config.json` hỏng hay thiếu;
   - `onnxruntime` hoặc `tokenizers` không import được;
   - lỗi khi tạo phiên ONNX;
   - lỗi khi chạy mô hình lần đầu.

   Với mọi lỗi trên:
   - giữ đúng số lần thử hiện có, rồi ghi `pack.pack_load_failed` đúng định dạng detail đã làm rõ;
   - làn đó chạy **như `punct_pack = null`**, tức đường 4.0.x **từ đầu phiên**: chữ tạm, câu chốt và bản dịch y như cờ tắt;
   - `begin_recognition` không trả 500 hay 422 vì `punct`;
   - lỗi của VAD hay ASR giữ nguyên 500 và 422 như hiện nay.
2. **Chọn và ghi rõ phạm vi lỗi.**
   - Gói lỗi ở phiên này thì phiên sau có thử nạp lại không? Chọn cách đơn giản nhất có thể kiểm bằng test, ghi rõ trong báo cáo và checkpoint.
   - Lỗi trong lúc **đang chạy**, sau khi đã nạp được: chọn cách xử lý an toàn và ghi rõ. Không được làm sập làn.
3. **`translate_live` phải nhất quán.** Khi làn chạy đường 4.0.x vì `punct` lỗi, `translate_live` xử lý làn đó đúng như khi `punct_pack` null, dù cờ `sentence_assembly` đang bật. Dùng lại đường đã có cho "không có gói `punct` cho ngôn ngữ", không viết đường mới.
4. **Ghim hợp đồng:** đổi mọi ghim 2.7.0 trong `engine/` (`test_contract_config.py`, dòng đầu `shared_values.toml`, chú thích liên quan) sang 2.8.0. Liệt kê từng chỗ.

### Test

- **Tiêm lỗi**, mỗi loại một test, dùng `monkeypatch` hoặc tệp hỏng trong thư mục tạm:
  - `model.onnx` hỏng;
  - thiếu `tokenizer.json`;
  - `import onnxruntime` lỗi;
  - lỗi khi tạo phiên;
  - lỗi lần chạy đầu.

  Mỗi test kiểm: phiên mở, có `pack_load_failed`, không có `sentence_committed`, không có `punct_applied`.
- **Đối chiếu golden:** với một clip ngắn có gói `punct` hỏng và cờ bật, chuỗi `partial_emitted`/`final_emitted` phải **trùng** golden cờ tắt.
- **Hai test phân biệt:** ASR lỗi vẫn trả 500 như cũ; gói `punct` lành vẫn chạy ghép câu như E-030.
- **Ít nhất 3 phép cắn:**
  - lỗi `punct` lại trả 500;
  - quên ghi `pack_load_failed`;
  - làn lỗi vẫn ghép câu dở dang (`translate_live` không nhất quán).
- **Chạy:**
  1. `recognize_speech`, `translate_live`, `contract`, `main` ×3;
  2. toàn bộ engine một lần, với `LT_PACKS_DIR=E:\LiveTranslate_models\packs` và `LT_MODELS_DIR=E:\LiveTranslate_models`;
  3. **sau mọi sửa đổi cuối cùng, kể cả checkpoint và phép cắn**, chạy lại 4 thư mục ở bước 1 một lần nữa.

  Mốc thời gian của log cuối phải sau mtime của mọi tệp đã sửa (bài học audit E-030).

## Giao

`results/engine/e031_report.md`, gồm:
- thay đổi;
- phạm vi lỗi đã chọn;
- các ghim đã đổi;
- số test và phép cắn;
- mtime của tệp sửa cuối và của log cuối;
- mục **chưa kiểm**.

Cập nhật checkpoint `recognize_speech` và `translate_live`.

## Không làm

- Chỉ ghi `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`) và `results/engine/e031_*`.
- Không đổi hợp đồng. Không sửa `ui/`, `bench/`, `scripts/`.
- Không chỉnh tham số ghép câu.
- Không `pip install`.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.

## Dừng và báo khi

- Làn chỉ chuyển sang đường 4.0.x được khi đổi kiểu hay khung WebSocket.
- Golden không trùng được.
