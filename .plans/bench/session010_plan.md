# Plan phiên 010 — bench, TRÊN MÁY (B-010: dựng gói `mt-envit5` 1.1.0 kèm bộ thuật ngữ v3, chứng minh tương đương)

Mã: B-010 (v3, phát hành) · Soạn: Orchestrator, 15/11/2026 · Bản 1.0 · Hợp đồng **2.2.0** (không đổi) · Làn B-010 (`.plans/lanes/wave42.toml`) · Ước 1-2 giờ · Trên máy (Windows), máy yên.
**Điều kiện mở:** `git status --short` trống; snapshot wave42. `LT_MODELS_DIR=E:\LiveTranslate_models`, `LT_COMET_DIR=E:\LiveTranslate_models\comet`, không đặt `LT_PACKS_DIR`. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 9), skill `wca-implementation` (`SKILL.md`, `07`, `08`), `bench/README_dev.md`, `bench/workflows/build_pack/`, `.plans/v3/s5_results.md`, phần `pack_manifest`, `glossary_file`, `pack_file_layouts` trong `.contracts/data_schema.yaml`; chỉ đọc `engine/workflows/translate_text/` (cách gộp bộ thuật ngữ của gói với bộ của người dùng).

## Nguồn gốc
v3 = envit5 + E-020 + bộ thuật ngữ nhiều từ. Lúc đo v3, bộ thuật ngữ nằm ở kho thuật ngữ người dùng (`E:\LiveTranslate_work\engine_data_v3\glossary.json`). Máy cài mới có kho người dùng trống, nên bộ thuật ngữ phải đi trong gói dịch làm bộ mặc định (`pack_manifest.glossary_file`, hợp đồng đã có). Mô hình và các tệp khác giữ nguyên.

## Việc
1. **Tìm cách đã dựng 1.0.0:** lệnh/đơn `build-pack` và nguồn đã tạo `E:\LiveTranslate_models\packs\mt-envit5-1.0.0.zip` (báo cáo bench cũ, README trong gói, plan trước). Ghi lại điều tìm thấy. Không tìm ra thì dừng và báo; không đoán nguồn.
2. **Dựng `mt-envit5-1.1.0`** bằng `bench build-pack`, cùng nguồn và tham số với 1.0.0, `version` 1.1.0, `glossary_source_file` = `E:\LiveTranslate_work\engine_data_v3\glossary.json` (đã có dạng `list[glossary_table]`; kiểm hình dạng và hai chiều khớp `directions` của manifest). Đầu ra vào thư mục mới `E:\LiveTranslate_models\packs_v3\`; chép nguyên ba gói 1.0.0 còn lại (vad-silero, asr-vi-zipformer, asr-en-parakeet) sang đó. Không động vào `E:\LiveTranslate_models\packs\`.
3. **Kiểm byte:** mọi tệp mô hình trong 1.1.0 (`model.bin`, từ vựng, spm, config) cùng SHA-256 với 1.0.0; chỉ khác `manifest.json` (version, glossary_file, files) và tệp thuật ngữ. Bảng trong báo cáo.
4. **Tương đương (cổng):** với thư mục dữ liệu **mới, trống** `E:\LiveTranslate_work\engine_data_b010` (không có `glossary.json`), chạy `bench text-eval` nhập bốn gói ở `packs_v3`:
   - bộ kiểm tra `E:\LiveTranslate_work\script_test_build\eval_sentences.jsonl` vi→en và en→vi → phải trùng bản dịch của `E:\LiveTranslate_work\out_s5\s5v3-{vi,en}-r0-*` **153/153**;
   - bộ phát triển `E:\LiveTranslate_work\script\eval_sentences.jsonl` vi→en và en→vi → phải trùng các lần chạy `v3c` (thư mục ra ghi trong `.plans/v3/m1_text_orders/order_v3c_{vi,en}_1.json`) **170/170 và 174/174**.
   So khớp chính xác chuỗi `translation` (script `results/bench/b010_compare.py` hoặc lệnh trực tiếp; dán số đếm). Lệch câu nào thì dừng và báo 5 mã đầu tiên; không sửa engine (làn khác).
5. Ghi 1-2 câu về thứ tự ưu tiên giữa bộ mặc định của gói và kho người dùng, theo mã đã đọc.

## Giao
`results/bench/b010_report.md`: kết luận một dòng; cách đã dựng 1.0.0; đường dẫn, kích thước, SHA-256 của 1.1.0; bảng kiểm byte; bốn dòng tương đương; ghi chú thứ tự ưu tiên; **chưa kiểm**. Nhật ký thô `results/bench/b010_*`. Khối checkpoint theo giao thức 07.

## Không làm
Không ghi ngoài `results/bench/b010_*` và các thư mục ngoài kho đã nêu. Không sửa mã `bench/`, `engine/`, `packaging/` (nếu `build_pack` không thêm được bộ thuật ngữ thì dừng và báo). Không `git add/commit/push`. Không tải gì. Không mở nội dung bộ kiểm tra ngoài việc chạy text-eval.

## Dừng và báo khi
Không rõ nguồn 1.0.0; bộ thuật ngữ sai hình dạng; tệp mô hình khác byte; lệch bất kỳ câu nào ở bước tương đương; `build_pack` từ chối đơn.
