# Plan phiên 019: bench, TRÊN MÁY (B-018: `build_pack` dựng gói `punct` từ `horizon_small`)

Mã: B-018 (v5, A2, việc chuẩn bị) · Soạn: Orchestrator, 22/11/2026 · Hợp đồng **2.6.0** · Làn B-018 (`.plans/lanes/wave70.toml`).

## Đọc trước

- `CLAUDE.md`;
- skill `wca-implementation` (`07`, `08`);
- changelog 2.6.0, các kiểu `pack_kind`, `engine_type`, `pack_build_order`, `pack_manifest`, và `shared_values.pack_file_layouts`;
- `bench/workflows/build_pack/`;
- `bench/configs/shared_values.toml`;
- `results/survey/s022_report.md` (horizon_small, giấy phép);
- `results/bench/b016_report.md` (mẫu dựng gói).

## Việc

1. **Mở rộng `build_pack` cho đúng hợp đồng 2.6.0:**
   - thêm `pack_kinds` `'punct'`;
   - thêm `engine_type` `'onnx_token_classifier'`, chỉ hợp lệ với `punct`;
   - bố cục bắt buộc: `model.onnx`, `tokenizer.json`, `config.json`.
     - Đổi tên tệp nguồn `onnx/model_quantized.onnx` thành `model.onnx` đúng theo luật tên chuẩn.
     - Nếu tệp tokenizer gốc mang tên khác thì ghi rõ cách đổi tên.
   - Ràng buộc với gói `punct`:
     - `languages` không rỗng;
     - `directions` rỗng;
     - `commit_mode` null;
     - `needs_punctuation` false;
     - `glossary_source_file` null;
     - `convert_from` `'none'`.

     Sai ràng buộc nào thì trả 400 `ERR_VALIDATION`.
2. **Cập nhật `bench/configs/shared_values.toml`:** thêm mục `pack_file_layouts.onnx_token_classifier`, phải khớp nguyên văn hợp đồng. Đổi 3 test ghim phiên bản hợp đồng sang 2.6.0.
3. **Dựng gói `punct-horizon-small-1.0.0`** vào `E:\LiveTranslate_models\packs_v5\`:
   - nguồn: `E:\LiveTranslate_models\punct_horizon_small\`;
   - `languages` = `[vi, en, ru, de]`, là các ngôn ngữ đã kiểm ở S-022 và S-024;
   - giấy phép Apache-2.0, kèm NOTICE (mmBERT, MIT), lấy từ `results/survey/licenses/punct_horizon_*`;
   - `min_tier` và `recommended_threads` lấy từ số đo S-024: 1 luồng.

   Ghi SHA-256 và kích thước.
4. **Kiểm gói không cần engine**, vì engine chưa biết loại gói này (E-026 làm sau):
   - giải nén gói;
   - nạp `model.onnx` bằng onnxruntime trong venv `scripts\survey` (chỉ để kiểm, không thêm vào bench);
   - đặt dấu cho 3 câu vi/en/ru, phải ra **trùng** kết quả chạy trên thư mục mô hình gốc.
5. **Test:**
   - Thêm test cho `build_pack` với gói `punct`: hợp lệ, sai ràng buộc, đổi tên tệp.
   - Phép cắn: bỏ ràng buộc `directions` rỗng thì test phải đỏ.
   - contract + build_pack chạy ×3 (mốc 235 cộng số test mới).
   - Toàn bộ bench chạy ×3 (mốc 894 + 11 skipped cộng số test mới).

## Giao

`results/bench/b018_report.md`, gồm:
- phần đã sửa;
- SHA-256 và kích thước gói;
- kết quả kiểm gói;
- số test trước và sau;
- mục **chưa kiểm**.

Kèm khối checkpoint.

## Không làm

- Chỉ ghi `bench/**` và `results/bench/b018_*`. Ngoài kho chỉ ghi `E:\LiveTranslate_models\packs_v5\punct-*`.
- Không sửa `engine/` hay hợp đồng.
- Không `pip install` vào venv bench.
- Không `git add/commit/push`, không `git worktree`, không ghi đè log.
- Không hẹn giờ báo tiến độ.

## Dừng và báo khi

Tokenizer của `horizon_small` cần một tệp ngoài ba tệp bắt buộc để chạy được. Trường hợp này phải đổi `pack_file_layouts` trong hợp đồng.
