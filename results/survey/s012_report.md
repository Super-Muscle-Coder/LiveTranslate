# S-012 — báo cáo (mốc so sánh NLLB-200-distilled-600M, v3 S1; hợp đồng 2.2.0 không đổi)

**Kết luận:** đã tải (ghim commit), chuyển CTranslate2 int8, chạy bốn lần (2 chiều × beam 1 / beam 4) trên bộ `v3_dev` (vi→en 170 câu, en→vi 174 câu) và chấm bằng `bench text-score` không sửa (4/4 mã thoát 0). 16 test của `scripts/baseline` xanh ×3, ba phép cắn đều bị bắt. `check_scope.py`: `ok: true`, 7 tệp, ngoài `allow` rỗng. Không tệp trọng số nào trong git.

Ghi công: NLLB-200-distilled-600M (Meta, CC-BY-NC-4.0), commit f8d333a098d19b4fd9a8b18f94170487ad3f821d, dùng chỉ để so sánh.

## Môi trường (`s012_env.txt`)
Máy: i5-12450HX (8 nhân vật lý / 12 logic), 32 475 MB RAM, Windows 11, Python 3.11.9, CPU-only. Venv `scripts\survey` (chỉ chạy, không `pip install`): ctranslate2 4.8.3, transformers 5.20.2, torch 2.14.1+cpu, sentencepiece 0.2.2, huggingface_hub 2.2.0. Chỗ trống `E:\` 685,5 GB.

## Tải và chuyển đổi (`s012_models.jsonl`)
- Kho `facebook/nllb-200-distilled-600M`, commit **f8d333a098d19b4fd9a8b18f94170487ad3f821d**, giấy phép đọc từ thẻ: `cc-by-nc-4.0`. Tải 320,2 s vào `E:\LiveTranslate_models\nllb_200_distilled_600m_hf\`.
- SHA-256: `pytorch_model.bin` (2 460 457 927 B) `c266c2cf…fcc42`; `sentencepiece.bpe.model` `14bb8dfb…b555a`; `tokenizer.json` `e316b82d…ca665`; đủ các tệp còn lại trong `s012_models.jsonl`.
- Lệnh chuyển (49,9 s): `ct2-transformers-converter.exe --model E:\LiveTranslate_models\nllb_200_distilled_600m_hf --output_dir E:\LiveTranslate_models\nllb_200_distilled_600m_ct2_int8 --quantization int8 --copy_files sentencepiece.bpe.model tokenizer.json`. Đầu ra 650 956 951 B; `model.bin` 622 596 105 B, SHA-256 `398726640cc2…e3dd00c`.

## Bốn lần chạy (CPU, 2 luồng, từng câu một, câu khởi động nguội bỏ ngoài kết quả, `max_decoding_length` 256 như `engine/workflows/translate_text/configs.toml`)
Thư mục lần chạy ở `E:\LiveTranslate_models\s012_runs\` (ngoài kho). Bảng `overall` của `text_score.json`, không diễn giải:

| Nhãn | Chiều | Câu | chrF++ | COMET | Thuật ngữ | translate_ms median / p95 | Bỏ câu đầu median / p95 |
|---|---|---|---|---|---|---|---|
| `nllb600-g` (beam 1) | vi→en | 170 | 52,7 | 0,820 | 11/26 | 711,5 / 1250 | 704 / 1250 |
| `nllb600-g` (beam 1) | en→vi | 174 | 49,1 | 0,854 | 12/35 | 945,5 / 1688 | 953 / 1688 |
| `nllb600-b4` (beam 4) | vi→en | 170 | 53,7 | 0,824 | 11/26 | 945,5 / 1766 | 938 / 1766 |
| `nllb600-b4` (beam 4) | en→vi | 174 | 50,6 | 0,869 | 15/35 | 1101,5 / 2203 | 1094 / 2203 |

`comet_model` = `Unbabel/wmt22-comet-da@2760a223ac957f30acfb18c8aa649b01cf1d75f2`. Số thời gian chỉ ghi lại; máy dùng chung với phiên Claude Code nhưng không có tác vụ nặng song song (quy ước 8: một máy, một giọng).

Thời gian: mỗi lần chạy khoảng 2-3 phút (nạp mô hình `load_ms` ~11 s ở lần đầu); mỗi lần chấm 131-146 s.
Lần chạy vi→en `nllb600-g` đầu tiên (`…T110956`) bị bỏ: tôi chuyển thư mục sau khi chạy nên đường dẫn trong manifest trỏ chỗ cũ (bench trả 422 `E_SENTENCES_UNREADABLE`); đã xóa và chạy lại tại chỗ (`…T113115`, số trong bảng).

## Test và phép cắn
- `scripts/baseline/tests/test_nllb_baseline.py`: 16 passed ×3 (0,52 s / 0,52 s / 0,32 s). Phủ: chọn câu theo ngôn ngữ và thứ tự, từ chối đích sai, bản chép tệp câu, manifest đúng mười khóa và thứ tự, `translate_ms` nguyên ≥ 0, `index` 0..n-1, nhãn sai bị từ chối, không ghi đè thư mục, câu khởi động nguội không lọt vào kết quả; một test so tập khóa và tên tệp với `bench/workflows/run_text_eval/entities.py` và `configs.toml` (đọc làm văn bản).
- Phép cắn (`s012_mutations.txt`, khôi phục bằng bản sao, `restored: True`): đảo thứ tự câu, bỏ lọc ngôn ngữ, để câu khởi động nguội lọt vào kết quả → mỗi phép làm `test_only_source_language_sentences_are_translated_in_file_order` đỏ (chạy với `-x`, dừng ở test đầu bị ảnh hưởng).

## Chưa kiểm
- Chạy khi mạng thật sự ngắt: chỉ đặt `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` và nạp từ thư mục cục bộ; chưa thử rút mạng.
- Test so khuôn với bench đọc định nghĩa của bench, không đọc tệp mẫu do `bench text-eval` giả sinh (bench không có sẵn mẫu như vậy trong `results/bench/`; `fake_engine.py` chỉ chạy qua bench đầy đủ).
- Một giọng, một máy, một lần chạy mỗi cấu hình; không đo lặp, không máy tối thiểu thật; 2 luồng là lựa chọn của tôi (plan không nêu).
- `commit8()` đọc commit từ `s012_models.jsonl` trong kho; nếu nhật ký mất thì ghi `unknown`.
- Dịch vi→en có câu "Xin quý vị dành một tràng pháo tay…" ra "round of armor": chỉ ghi nhận, chưa phân tích chất lượng.
