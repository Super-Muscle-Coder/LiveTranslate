# Plan phiên 015 — bench (D-2: `build_pack` chuyển mô hình Marian/OPUS-MT sang CTranslate2 đúng từ vựng)

Mã: D-2 (v4, nhóm D) · Soạn: Orchestrator, 17/11/2026 · Bản 1.0 · Hợp đồng **2.3.0** (không đổi) · Làn D-2 (`.plans/lanes/wave52.toml`), song song D-1 (engine) · Ước 2-3 giờ · Trên máy (Windows), không cần mạng, không cần máy yên.
**Điều kiện mở:** `git status --short` trống; snapshot wave52. Đọc trước: `CLAUDE.md`, skill `wca-implementation` (`SKILL.md`, `04`, `07`), `bench/README_dev.md` (`build-pack`), `bench/workflows/build_pack/` (mọi tệp, đặc biệt `convert_ct2.py`, `configs.toml`), `results/bench/b014_report.md` (lỗi gặp và cách tránh), `results/survey/s018_convert.jsonl`.

## Nguồn gốc
B-014: `build-pack` với `convert_from = ctranslate2_from_hf` hỏng với OPUS-MT tc-big: `Source vocabulary 0 has size 32000 but the model expected a vocabulary of size 61016`. `convert_ct2.py` dựng từ vựng từ một tệp SentencePiece, còn Marian dùng từ vựng chung `vocab.json` (61 016 mục) với `source.spm`/`target.spm` riêng. B-014 tránh bằng cách dựng từ bản CT2 S-018 đã chuyển (`convert_from = none`). Sửa để lần sau (thêm ngôn ngữ ở v5) dựng thẳng được.

## Phạm vi ghi
`bench/workflows/build_pack/**`, `bench/tests/build_pack/**`, `bench/README_dev.md` (mục `build-pack`), `results/bench/d2_*`; ngoài kho `E:\LiveTranslate_work\d2_*`.

## Việc
1. **Sửa chuyển đổi.** Khi nguồn là mô hình Marian (nhận theo `config.json`: `model_type` = `marian`), dùng bộ chuyển Marian chuẩn của CTranslate2 (từ vựng lấy từ `vocab.json` của mô hình, như `ct2-transformers-converter` đã làm ở S-018); giữ nguyên đường cũ cho T5/envit5. Không đổi hình dạng đơn (`pack_build_order`).
2. **Không hồi quy envit5.** Dựng lại `mt-envit5` từ đơn hiện có vào thư mục tạm `E:\LiveTranslate_work\d2_envit5\`: mọi tệp mô hình phải **trùng byte** với `mt-envit5-1.0.0` (bỏ qua `manifest.json`, giấy phép).
3. **Marian đúng.** Dựng `mt-opus-en-ru` và `mt-opus-ru-en` từ thư mục `_hf` bằng `ctranslate2_from_hf` vào `E:\LiveTranslate_work\d2_opus\`: `model.bin` và `shared_vocabulary.json` phải **trùng byte** với gói B-014 (đầu ra S-018); nếu không trùng byte (khác phiên bản bộ chuyển), dịch 100 câu FLORES của B-014 bằng CTranslate2 trực tiếp và đầu ra phải trùng chuỗi ở ≥ 99/100 câu. Ghi kết quả.
4. **Test** (`bench/tests/build_pack/`): phân nhánh theo `model_type` (Marian / T5) với mô hình giả nhỏ hoặc khung giả bộ chuyển; phép cắn: ép mọi mô hình đi đường cũ → test Marian đỏ. Chạy `bench\tests\build_pack` và `bench\tests\contract` ×3.
5. **README_dev:** một đoạn ngắn về hai đường chuyển đổi.

## Giao
`results/bench/d2_report.md`: kết luận một dòng; thay đổi; so byte envit5 và Marian; test, phép cắn; **chưa kiểm**. Checkpoint ở `build_pack/services.py`.

## Không làm
Không thay gói đang dùng ở `packs_v4`; không sửa đơn trong `bench/orders/`; không sửa engine, hợp đồng; không `pip install` (nếu thiếu thư viện, dừng và báo); không `git add/commit/push`; không đọc/sửa `engine/` (làn D-1).

## Dừng và báo khi
envit5 dựng lại không trùng byte; Marian dựng lại sai đầu ra; cần thư viện mới; cần đổi hình dạng đơn.
