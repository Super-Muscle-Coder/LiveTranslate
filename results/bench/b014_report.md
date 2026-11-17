# B-014 — báo cáo (17/11/2026, làm theo plan đã sửa)

**Kết luận:** ba gói tiếng Nga dựng và nhập được; thử khói dịch lệch <= 0,2 điểm chrF++ so với S-018, thử khói ASR lệch +3,1 điểm WER (trong +-5). Một chỗ lệch plan có chủ ý: gói en->ru **không** đặt thẻ `>>rus<<` (xem dưới).

## Giấy phép
Thêm vào `results/survey/licenses/<tên>/2026-11-17/`: `apache-2.0.txt` (Vosk ru; thẻ HF `alphacep/vosk-model-ru` @ df6a54a4: apache-2.0), `cc-by-4.0.txt` (legalcode.txt từ creativecommons.org cho `opus_mt_tc_big_en_zle_hf` @ 708be1d3 và `opus_mt_tc_big_zle_en_hf` @ 09a40f72; thẻ HF cc-by-4.0), kèm `source_license_text.txt` (URL, ngày, SHA-256). Không có mâu thuẫn giữa nguồn.

## Gói (`E:\LiveTranslate_models\packs_v4\`)
| Gói | Kích thước (B) | SHA-256 |
|---|---|---|
| `asr-ru-vosk-1.0.0.zip` | 72 470 657 | `99236127dcec4af0fdfd47e8425eb103274cfba6cabe2bb8f1300411fa53b500` |
| `mt-opus-en-ru-1.0.0.zip` | 243 718 576 | `cbfadad82d23ca70069f603e6a31b92e7bd510d1744b3fe54bc2bd24cd41381d` |
| `mt-opus-ru-en-1.0.0.zip` | 243 140 235 | `c426a289774d8ba155e8662779bc9452a09aeca9c736417fdc30fe39d7ba72d9` |

Ánh xạ ASR (S-018 nạp đúng các tệp này): `am-onnx/encoder.int8.onnx`->encoder.onnx, `am-onnx/decoder.int8.onnx`->decoder.onnx, `am-onnx/joiner.int8.onnx`->joiner.onnx, `lang/tokens.txt`->tokens.txt (bpe.model, unigram_500.vocab không vào gói). `needs_punctuation` true, `segment_redecode`.

Gói dịch dựng từ CT2 int8 của S-018 (`convert_from` none, không sửa mã), thư mục tạm `E:\LiveTranslate_work\stage_b014\<gói>\`: `model.bin` là đầu ra S-018 (`s018_convert.jsonl`): en->ru `fbd24e6fdfa27fb69d4bbce7968eccef693b7a6249ec09733269e96cf2d1a319`; ru->en `860d99f70a826652be43f1f79bcb6dd81e936f8cd5b27c67767b326daa1e21a7` (khớp byte với thư mục S-018). `source.spm`/`target.spm` từ thư mục `_hf` (SHA-256 khớp `s018_models.jsonl`: en->ru 3612abfe.../22940e74..., ru->en a982dbb9.../e69faed7...). `shared_vocabulary.json` và `config.json` cũng từ thư mục S-018.

## `ct2_options` đã dùng
- ru->en: `{"source_prefix_template": "", "strip_output_prefix_templates": []}`.
- en->ru: **cùng giá trị rỗng**. Lần dựng đầu theo plan (`">>rus<< "`) làm engine ra `⁇ rus ⁇ ` ở đầu 17/100 bản dịch (SentencePiece không mã hóa `>>rus<<` thành một token; chrF++ chỉ lệch -0,08 nên không chạm ngưỡng dừng, nhưng chữ rác hiện ra phụ đề). B0 đã ghi thẻ không bắt buộc (`en_ru_notag`: 1012/1012 tiếng Nga). Dựng lại không thẻ: 0/100 rác. Bản có thẻ lưu ở `E:\LiveTranslate_work\b014\tagged\` (zip + hai lần chạy). Cần Orchestrator xác nhận bỏ thẻ; muốn giữ thẻ phải sửa cách engine mã hóa tiền tố (ngoài phạm vi).

## Nhập qua engine
`import-pack` cả ba vào `E:\LiveTranslate_work\engine_data_b014`: thành công (`files_verified` 5, 7, 7); manifest mỗi gói đúng 15 khóa.

## Thử khói dịch (100 câu FLORES-200 devtest, `Random(20261117).sample(range(1012), 100)`; `text-eval` + `text-score`; chrF++ trung bình mức câu)
| Hướng | Engine | S-018 (cùng 100 câu, tính lại từ `s018_mt.json`) | Lệch | Tiếng Nga (kiểm bằng mã) |
|---|---|---|---|---|
| en->ru | 56,45 | 56,62 | -0,17 | 100/100 |
| ru->en | 60,98 | 60,98 | 0,00 (100/100 câu trùng) | — |
| vi->ru qua tiếng Anh (envit5 1.1.0 + opus en->ru) | 48,76 | 48,56 (`vi_ru_pivot`) | +0,20 | 100/100 |
Chi tiết (cả chrF++ gộp, số câu trùng S-018): `results/bench/b014_mt_smoke.json`. Chạy engine với gói VAD + ASR nguồn theo ràng buộc bốn gói (en: parakeet 1.0.0 gói v3, vi: zipformer 1.0.0). Bảng này đo bằng zip mt-opus-en-ru trước khi sửa `attribution_text` (chỉ khác văn bản manifest, mô hình giống hệt).

## Thử khói ASR (30 câu FLEURS ru, tập con của 300 câu S-018, hạt 20261117; `bench run` ru->en, 1 lần lặp)
- WER (chuẩn hóa `normalize_ru` của S-018, gộp): **engine 11,28 %** so với **R3 S-018 8,21 %** cùng 30 câu: **+3,08 điểm** (CER 6,16 vs 4,58). Trong +-5. 47 câu chốt cho 30 đoạn, không đoạn nào rỗng.
- Ba đoạn đầu (engine thêm chữ hoa đầu câu và dấu chấm cuối câu chốt, không dấu phẩy; số/chữ viết tắt đọc thành chữ):
  1. `На удалённых островах кредитные карты возможно не будут приниматься хотя британскую и американскую валюту могут принять заранее.` + `Прояснитесь владельцами какой способ оплаты является приемлемым.` (câu dài bị cắt làm hai)
  2. `Он не смог принять препараты необходимые для облегчения боли так как они запрещены в играх.`
  3. `Официальной валютой фолклендских островов является фунт фолклендских островов ф кейпи стоимость которого эквивалентна.` + `Стоимость одного британского фунта стерлингов джи бипи.`
- Chi tiết: `results/bench/b014_asr_smoke.txt`. Bộ dữ liệu: `E:\LiveTranslateData\public\fleurs_ru_b014\` (WAV PCM16 chuyển từ float32 của FLEURS; `validate-dataset` ok). Lần chạy đầu bị loại: WAV chuyển sai (im lặng, 0 câu chốt), lỗi của tôi khi dựng bộ, đã sửa.

## Test
`bench/tests/contract` + `bench/tests/build_pack`: **222 passed** x3 (`results/bench/b014_tests_{1,2,3}.txt`). Hai test ghim `test_b008/b009_contract.py` đã đổi 2.2.0 -> 2.3.0 (tên hàm và giá trị, theo plan sửa). Cũng đã chạy riêng `bench/tests/contract` sau khi đổi `max_lanes`: xanh.

## Việc cho làn D (không sửa)
`convert_ct2.py` không đọc `vocab.json` của Marian (từ vựng chung 61 016 mục, hai SentencePiece khác nhau): `ValueError: Source vocabulary 0 has size 32000 but the model expected a vocabulary of size 61016`.

## Chưa kiểm
Chạy toàn bộ `bench/tests` (chỉ contract + build_pack); phép đo trên máy tối thiểu; người bản ngữ chưa đọc; ngưỡng G2 (Golos) không đo; WER/chrF++ chỉ một lần chạy; ui chưa thử gói; zip `mt-opus-en-ru` hiện hành chưa chạy lại thử khói sau khi chỉ đổi `attribution_text`.

## Khối checkpoint (giao thức 07)
STATUS: DONE (kèm lệch có chủ ý: bỏ thẻ >>rus<< ở en->ru) · LAYER: bench · FILES: bench/configs/shared_values.toml, bench/orders/{asr-ru-vosk,mt-opus-en-ru,mt-opus-ru-en}.json, bench/tests/contract/test_b008_contract.py, test_b009_contract.py, results/bench/b014_*, giấy phép 2026-11-17 · UNSOLVED: lỗi từ vựng Marian của convert_ct2 (làn D); thẻ >>rus<< cần xác nhận · EVIDENCE: pytest 222 passed x3; chrF++ lệch <= 0,2; WER +3,08.
