# D-2 — báo cáo (17/11/2026)

**Kết luận:** `build-pack` với `convert_from = ctranslate2_from_hf` dựng được Marian/OPUS-MT; cả ba zip dựng lại **trùng byte cả zip** với gói hiện có (envit5 1.0.0, mt-opus-en-ru, mt-opus-ru-en của B-014).

## Thay đổi
- `bench/workflows/build_pack/convert_ct2.py`: đọc `model_type` trong `config.json` của nguồn. `marian` → `convert_marian` (bộ chuyển chuẩn của CTranslate2, từ vựng từ `vocab.json`, không shim); loại khác hoặc thiếu `model_type` → `convert_with_shim` (đường cũ, giữ nguyên mã). Hình dạng đơn (`pack_build_order`), `services.py` (trừ khối checkpoint), `adapters.py`, `configs.toml` không đổi.
- `bench/tests/build_pack/test_convert_branch.py` (6 test mới); `bench/README_dev.md` (một đoạn hai đường chuyển đổi); khối checkpoint `build_pack-EXP-003` ở `build_pack/services.py`.

## So byte (dựng thật bằng `bench main.py build-pack`, ngoài kho `E:\LiveTranslate_work\d2_*`)
| Gói | Đơn | SHA-256 zip dựng lại | So với |
|---|---|---|---|
| mt-envit5 1.0.0 (T5, đường shim) | `bench/orders/mt-envit5.json` chỉ đổi `output_dir` | `502c83e1…d63d3c5` | `E:\LiveTranslate_models\packs\mt-envit5-1.0.0.zip`: **trùng** (nên mọi tệp mô hình, cả manifest, trùng) |
| mt-opus-en-ru 1.0.0 (Marian) | đơn B-014 với `source_dir` = bản sao `_hf` + `ct2_options.json` rỗng, `convert_from = ctranslate2_from_hf` | `cbfadad8…41381d` | `packs_v4\mt-opus-en-ru-1.0.0.zip`: **trùng** |
| mt-opus-ru-en 1.0.0 (Marian) | như trên | `c426a289…ba72d9` | `packs_v4\mt-opus-ru-en-1.0.0.zip`: **trùng** |
Zip trùng nên `model.bin` và `shared_vocabulary.json` trùng byte; phương án dự phòng (dịch 100 câu FLORES) không cần dùng. Nguồn Marian phải có thêm `ct2_options.json` (repo HF không có) và đặt trong bản sao nguồn ở `E:\LiveTranslate_work\d2_opus_src\`.

## Test
- `bench\tests\build_pack` + `bench\tests\contract` ×3: **228 passed** mỗi lần (`d2_tests_{1,2,3}.txt`; trước D-2 là 222).
- Phép cắn (ép mọi mô hình đi đường shim): 2 test đỏ (`test_marian_uses_standard_converter_without_shim`, `test_dispatch_calls_exactly_one_branch`), 140 xanh (`d2_mutation.txt`); khôi phục: 142 passed trong `build_pack`.
- Test dùng `ctranslate2`/`transformers` giả (không nạp mô hình thật); bằng chứng với mô hình thật là ba lần dựng ở trên.

## Chưa kiểm
- Lỗi cũ (`Source vocabulary 0 has size 32000...`) chưa chạy lại trên mã trước sửa trong phiên này (dựa vào b014_report.md). Chưa chạy toàn bộ `bench/tests` (chỉ `build_pack` + `contract`). Chưa dựng thử `vi-ru`/`ru-vi` (hai thư mục `_hf` khác) ngoài hai hướng B-014. Chưa dịch thử bằng gói dựng lại (zip trùng byte nên dùng chung kết quả B-014). Không `git add/commit`.

## Checkpoint (giao thức 07)
STATUS: DONE · LAYER: bench · FILES: bench/workflows/build_pack/convert_ct2.py, bench/workflows/build_pack/services.py (khối checkpoint), bench/tests/build_pack/test_convert_branch.py, bench/README_dev.md, results/bench/d2_* · UNSOLVED: không · EVIDENCE: sha256 ba zip trùng; pytest 228 passed ×3; phép cắn 2 đỏ.
