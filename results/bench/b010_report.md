# B-010 — mt-envit5 1.1.0 (bộ thuật ngữ v3 trong gói), phiên bench 010, 15/11/2026

**Kết luận:** gói `mt-envit5-1.1.0` dựng được; tệp mô hình trùng byte với 1.0.0; với kho người dùng trống, bốn phép so tương đương đạt 73/73, 80/80, 170/170, 174/174.

## Cách đã dựng 1.0.0
Đơn `bench/orders/mt-envit5.json` (17 trường; nguồn `E:\LiveTranslate_models\envit5_translation_hf`, `convert_from=ctranslate2_from_hf`, int8, `glossary_source_file=null`), lệnh `bench\.venv\Scripts\python bench\main.py build-pack --input ...` (README_dev.md mục `build-pack`). Zip 1.0.0 `E:\LiveTranslate_models\packs\mt-envit5-1.0.0.zip` (277 709 435 B, SHA-256 502c83e1...3c5) không bị động tới.

## Gói 1.1.0
Đơn: `results/bench/b010_order_mt-envit5-1.1.0.json` = đơn 1.0.0 với `version` 1.1.0, `output_dir` packs_v3, `glossary_source_file` = `E:\LiveTranslate_work\engine_data_v3\glossary.json` (list[glossary_table], hai chiều vi→en và en→vi, mỗi chiều 34 mục, khớp `directions`).
- Đường dẫn: `E:\LiveTranslate_models\packs_v3\mt-envit5-1.1.0.zip`
- Kích thước: 277 710 856 B
- SHA-256: `12016a8324d5cf992c2c2f8743c40de5e512ca95a6144b8a38ce2101ccfb7ce2`
- Chép nguyên vào packs_v3: vad-silero, asr-vi-zipformer, asr-en-parakeet 1.0.0 (SHA-256 trùng nguồn).

## Kiểm byte (`b010_bytecheck.txt`)
| Tệp | 1.0.0 vs 1.1.0 |
|---|---|
| model.bin (276 586 816 B) | SAME e8a3d9be... |
| shared_vocabulary.json | SAME |
| source.spm, target.spm | SAME |
| config.json, ct2_options.json | SAME |
| README.md (giấy phép) | SAME |
| manifest.json | DIFF: chỉ `version`, `files`, `glossary_file` |
| glossary.json | chỉ có ở 1.1.0 (7 224 B) |

## Tương đương (engine_data_b010 mới, không có glossary.json; `b010_compare_output.txt`)
| Bộ | Chiều | So với | Kết quả |
|---|---|---|---|
| kiểm tra | vi→en | s5v3-vi | 73/73 |
| kiểm tra | en→vi | s5v3-en | 80/80 |
| phát triển | vi→en | v3c-vi-1 | 170/170 |
| phát triển | en→vi | v3c-en-1 | 174/174 |
Bộ kiểm tra có 73 + 80 = 153 câu (đúng 153/153). So khớp chính xác chuỗi `translation` theo `index` (`b010_compare.py`). Không mở nội dung bộ kiểm tra ngoài việc chạy.

## Thứ tự ưu tiên bộ thuật ngữ (đọc `engine/workflows/translate_text/entities.py:288`, `services.py:402`)
Với một chặng dịch trực tiếp, `merge_terms(mặc_định_của_gói, người_dùng)`: trùng `source_term` (casefold) thì bộ của người dùng thắng; thuật ngữ không trùng của gói vẫn áp. Ở đường dịch hai chặng (qua tiếng Anh) mã chỉ dùng bộ người dùng theo cặp đầu-cuối, bộ mặc định của gói không được áp; không ảnh hưởng chiều en↔vi trực tiếp.

## Chưa kiểm
Nhập gói 1.1.0 vào engine qua giao diện/bộ cài thật; kết quả khi người dùng có bộ riêng trùng mục; tính tái lập của build (chỉ dựng một lần, chưa dựng lần hai để so SHA); chạy engine toàn bộ test. Không `git add/commit/push`; chưa chạy `check_scope.py check` (việc của người vận hành).

## Checkpoint (giao thức 07)
Làn: B-010 / wave42. Đã ghi: `results/bench/b010_*`, `E:\LiveTranslate_models\packs_v3\`, `E:\LiveTranslate_work\engine_data_b010\`, `E:\LiveTranslate_work\out_b010\`. Không sửa mã. Không dừng bước nào; không lệch câu.
