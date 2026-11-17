# Plan phiên 014 — bench, TRÊN MÁY (B-014: gói tiếng Nga — `asr-ru-vosk`, `mt-opus-en-ru`, `mt-opus-ru-en`)

Mã: B-014 (v4, nhóm B) · Soạn: Orchestrator, 17/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** · Làn B-014 (`.plans/lanes/wave50.toml`), **song song** E-023 (engine) · Ước 2-3 giờ · Trên máy (Windows); cần mạng chỉ để đọc lại giấy phép.
**Điều kiện mở:** `git status --short` trống; snapshot wave50. `LT_MODELS_DIR=E:\LiveTranslate_models`, không đặt `LT_PACKS_DIR`. Đọc trước: `CLAUDE.md`, skill `wca-implementation` (`SKILL.md`, `07`), `bench/README_dev.md` (`build-pack`, `text-eval`, `text-score`, `run`), `bench/orders/mt-envit5.json`, `bench/orders/asr-vi-zipformer.json` (mẫu), `.plans/v4/b0_results.md`, `results/survey/s018_report.md`, phần `pack_manifest`, `pack_build_order`, `ct2_options`, `pack_file_layouts` của hợp đồng.

## Nguồn gốc
Cổng B0: **Làm**. ASR tiếng Nga Vosk Zipformer ru; dịch OPUS-MT tc-big en→ru và ru→en; vi↔ru qua tiếng Anh (không đóng gói mô hình thẳng). Mô hình đã tải ở S-018 (`E:\LiveTranslate_models\ru_vosk_zipformer\`, `opus_mt_tc_big_en_zle_hf\`, `opus_mt_tc_big_zle_en_hf\`; nguồn và SHA-256 ở `results/survey/s018_models.jsonl`). Cùng `engine_type` có sẵn (`sherpa_offline_transducer`, `ct2_seq2seq`): **không sửa mã**, chỉ đơn dựng.

## Phạm vi ghi
`bench/orders/asr-ru-vosk.json`, `bench/orders/mt-opus-en-ru.json`, `bench/orders/mt-opus-ru-en.json`, `bench/configs/shared_values.toml` (**chỉ** dòng `max_lanes` = 3 theo hợp đồng 2.3.0), `results/bench/b014_*`, tệp **mới** trong `results/survey/licenses/{opus_mt_tc_big_en_zle_hf,opus_mt_tc_big_zle_en_hf,ru_vosk_zipformer}/2026-11-17/` (thư mục S-018 đã tạo; không sửa tệp đã có); ngoài kho `E:\LiveTranslate_models\packs_v4\` (thêm 3 zip), `E:\LiveTranslate_work\*_b014*`, `E:\LiveTranslateData\public\fleurs_ru_b014\`.

## Việc
1. **`max_lanes`.** Sửa `bench/configs/shared_values.toml`; chạy `bench/tests/contract/` cho xanh.
2. **Giấy phép.** Dùng lại thư mục giấy phép của S-018; chỉ thêm tệp còn thiếu. Văn bản gốc cần có: Vosk ru (README/LICENSE của `alphacep/vosk-model-ru`, Apache-2.0), tc-big hai chiều (thẻ HF ghi CC-BY-4.0 → văn bản CC-BY-4.0 legalcode). Lưu kèm `source.txt` (URL, ngày, SHA-256, commit HF từ `s018_models.jsonl`). Hai nguồn chính thức ghi khác nhau → dừng và báo.
3. **Gói ASR `asr-ru-vosk` 1.0.0.** `kind` asr, `languages` [ru], `engine_type` `sherpa_offline_transducer`, `commit_mode` `segment_redecode`, `needs_punctuation` **true** (mô hình không sinh dấu câu; như `asr-vi-zipformer`), `min_tier`/`recommended_threads`/`min_engine_version` như gói vi. Đổi tên tệp nguồn (`am-onnx/`, `lang/`) sang bốn tên của `pack_file_layouts` qua `build-pack`; chọn đúng encoder/decoder/joiner/tokens mà S-018 đã nạp (đọc `scripts/ru_survey/`), ghi rõ.
4. **Gói dịch.** `mt-opus-en-ru` 1.0.0 (`directions` [en→ru], `languages` [en, ru]) và `mt-opus-ru-en` 1.0.0 (ru→en); `engine_type` `ct2_seq2seq`, `convert_from` `ctranslate2_from_hf`, `quantization` int8, `glossary_source_file` null. `ct2_options` theo mẫu gói `mt-envit5` (đọc `ct2_options.json` trong zip 1.1.0): en→ru `source_prefix_template` đặt thẻ `>>rus<<` theo đúng cú pháp mẫu; ru→en không tiền tố. Nếu `build-pack` không dựng được mô hình Marian (từ vựng hoặc tokenizer) → dừng và báo, không sửa mã.
5. **Nhập và thử khói qua engine (không phải phép đo kết luận).**
   - `import-pack` cả ba vào `engine_data_b014` mới: thành công, manifest đúng 15 khóa.
   - **Dịch:** `bench text-eval` + `text-score`, 100 câu FLORES-200 devtest (`random.Random(20261117)`, tệp câu dựng từ `E:\LiveTranslateData\public\` của S-018), hướng en→ru, ru→en, và **vi→ru qua tiếng Anh** (gói `mt-envit5` 1.1.0 + `mt-opus-en-ru`). So chrF++ với số S-018 trên **cùng** 100 câu (tính lại từ `s018_mt.json`): lệch quá ±3 điểm → dừng và báo (nghi gói hoặc tiền tố sai). Kiểm ngôn ngữ đầu ra (Kirin) bằng mã.
   - **ASR:** dựng manifest 30 câu FLEURS ru (tập con của 300 câu S-018, hạt `20261117`) ở `E:\LiveTranslateData\public\fleurs_ru_b014\`, `bench run` hướng ru→en, 1 lần lặp; WER so với R3 của S-018 trên cùng 30 câu: lệch quá ±5 điểm → dừng và báo. Ghi 3 câu chốt đầu (để thấy chữ hoa và dấu câu do engine thêm).
6. **Kiểm.** Test của bench liên quan (`bench/tests/contract/`, `bench/tests/build_pack/`) chạy 3 lần.

## Giao
`results/bench/b014_report.md`: kết luận một dòng; giấy phép; ba gói (đường dẫn, kích thước, SHA-256); ánh xạ tệp ASR; `ct2_options` đã dùng; kết quả nhập; bảng thử khói dịch (chrF++ engine so với S-018) và ASR; test; **chưa kiểm**. Khối checkpoint giao thức 07.

## Không làm
Không sửa mã `bench/`, `engine/`, hợp đồng, đơn cũ; không dựng gói vi↔ru thẳng; không đọc/sửa `engine/` (làn E-023 đang chạy); không `git add/commit/push`; không tải mô hình mới.

## Dừng và báo khi
Giấy phép mâu thuẫn; `build-pack` hay `import-pack` từ chối; chrF++ hoặc WER thử khói lệch quá ngưỡng; cần sửa mã.

## Sửa đổi 17/11 (Orchestrator, sau lần dừng thứ nhất)
1. **Gói dịch dựng từ bản CT2 int8 của S-018** (`convert_from` `none`), không sửa `convert_ct2.py`. Nguồn: `E:\LiveTranslate_models\opus_mt_tc_big_{en_zle,zle_en}_ct2_int8\` (`model.bin`, `config.json`, `shared_vocabulary.json`) cộng `source.spm`, `target.spm` từ thư mục `_hf` tương ứng, cộng `ct2_options.json`; dàn vào thư mục tạm ngoài kho `E:\LiveTranslate_work\stage_b014\<gói>\`. Ghi SHA-256 từng tệp và rằng `model.bin` là đầu ra S-018 (`s018_convert.jsonl`). Thử khói chrF++ ở việc 5 là phép kiểm bắt buộc cho cách này. Lỗi từ vựng Marian của `convert_ct2.py` (dựng từ vựng từ SentencePiece, không đọc `vocab.json`) ghi vào báo cáo làm việc D, không sửa.
2. **Hai test ghim phiên bản hợp đồng** `bench/tests/contract/test_b008_contract.py` và `test_b009_contract.py` (`test_the_contract_is_still_2_2_0`): hợp đồng đã lên 2.3.0 có duyệt, nên sửa **chỉ** giá trị phiên bản mong đợi thành `2.3.0` (đổi cả tên hàm cho đúng), không đổi gì khác. Hai tệp này thêm vào phạm vi ghi.
