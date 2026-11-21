# S-020b — answer_key.json theo hợp đồng 2.4.0

## Kết quả
- Lỗi: `v5dev-en-l2vi-longform/answer_key.json` có `speaker` thay cho `gender` ở mọi clip (40/40). Bốn bộ FLEURS dev trước đó đã đúng năm trường; bộ FLEURS đã đúng.
- `scripts/a0_data/a0_build.py`: thêm `CLIP_FIELDS`, `contract_clip()` (đúng `clip_id, speaker_id, gender, utterances, boundaries`), `normalize_answer_key()`, `normalize_answer_key_file()` (chỉ nhận `v5dev-*`), cờ `--normalize-keys`. `write_dataset` dùng `contract_clip`.
- L2-ARCTIC: `gender` = null. Không tìm thấy tệp nào nêu giới tính (thư mục nguồn chỉ có annotation/textgrid/transcript/wav, LICENSE, _extract_log.json), nên không đoán.
- `speaker` bỏ vì đã nằm trong `speaker_id`: cả 40 clip có `speaker.lower() == speaker_id` (HQTV→hqtv, PNV→pnv, THV→thv, TLV→tlv). Khác biệt duy nhất là hoa/thường. Hàm dừng (`SystemExit`) nếu hai giá trị không khớp không phân biệt hoa thường.

## SHA-256
- 160 wav + 4 manifest + 4 README của `v5dev-*`: băm trước và sau trùng nhau từng dòng (`cmp` OK).
- answer_key.json:
  - l2vi: `c61ea3d7…baf` → `b07e07b9…1b9` (đổi, đúng ý)
  - en: `f6a990e6…c191` (không đổi, byte-identical)
  - ru: `1bb31c41…89` (không đổi)
  - vi: `86913d97…49` (không đổi)

## Test
- `tests/test_answer_key_contract.py`: lấy tập trường và kiểu từ `.contracts/data_schema.yaml` (longform_answer_key → clip → utterance → boundary); kiểm đúng khóa, không thừa không thiếu, kiểu từng trường, cho 4 bộ dev. Có bite: clip dạng cũ (`speaker`, thiếu `gender`) và `gender` sai kiểu đều bị bắt; normalizer chuyển dạng cũ sang đúng; bộ `v5test-*` bị từ chối.
- `pytest scripts/a0_data` ×3 (venv `scripts/survey/.venv`): 13 passed, 13 passed, 13 passed.

## Không làm / chưa kiểm
- Không mở, không in, không ghi `v5test-*` (key của chúng không được kiểm bằng test; cùng đường code FLEURS với bộ dev đã đúng).
- Không git add/commit/push, không pip install.

## Checkpoint
- Ghi: `scripts/a0_data/a0_build.py`, `scripts/a0_data/tests/test_answer_key_contract.py`, `results/survey/s020b_report.md`, `E:\LiveTranslateData\datasets\v5dev-en-l2vi-longform\answer_key.json`.
- Trạng thái: xong, đã tự chạy lệnh kiểm.
