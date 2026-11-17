# Audit B-014 — gói tiếng Nga

Ngày: 17/11/2026. Người audit: Orchestrator. Làn `wave50` (song song E-023). Kết luận: **Pass**, chấp nhận một lệch plan có bằng chứng.

## Đã tự kiểm
- Phạm vi: chỉ `bench/orders/{asr-ru-vosk,mt-opus-en-ru,mt-opus-ru-en}.json`, `bench/configs/shared_values.toml` (dòng `max_lanes`), hai test ghim phiên bản (theo sửa đổi plan 17/11), `results/bench/b014_*`, tệp giấy phép mới trong thư mục S-018.
- Ba zip ở `packs_v4`: kích thước khớp báo cáo; manifest 15 khóa; `asr-ru-vosk` `needs_punctuation` true, Apache-2.0, bốn tệp đúng `pack_file_layouts` cộng văn bản giấy phép; hai gói dịch CC-BY-4.0, `ct2_options` rỗng, có `model.bin`, `config.json`, `shared_vocabulary.json`, `source.spm`, `target.spm`.

## Lệch plan được chấp nhận
- **Không đặt thẻ `>>rus<<`** ở gói en→ru: với thẻ, SentencePiece không coi thẻ là một token nên 17/100 bản dịch có rác `⁇ rus ⁇`; không thẻ thì 0/100 rác, 100/100 ra chữ Kirin, chrF++ 56,45 so với 56,62 của S-018. Đúng với B0 (thẻ không bắt buộc).

## Lời khai chưa tự kiểm
- chrF++ thử khói (en→ru −0,17, ru→en 0,00, vi→ru qua tiếng Anh +0,20 so với S-018); WER ASR 30 câu 11,28 % so với 8,21 % (+3,08, trong ±5); test bench 222 passed ×3.
- Ghi việc D: `convert_ct2.py` không đọc `vocab.json` của Marian (dựng từ vựng từ SentencePiece).
