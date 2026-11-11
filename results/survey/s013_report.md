# S-013: sàng lọc lõi dịch (MADLAD-400-3B-MT, NLLB-200-distilled-1.3B) trên bộ phát triển v3

11/11/2026, coding agent scripts, máy của chủ dự án (i5-12450HX, 8 nhân vật lý / 12 luồng, 32 GB, Windows 10.0.26300, Python 3.11.9; ctranslate2 4.8.3, transformers 5.20.2, torch 2.14.1+cpu, sentencepiece 0.2.2, huggingface_hub 2.2.0; `s013_env.txt`). CPU, int8, từng câu một, offline lúc chạy, `max_decoding_length` 256, câu khởi động nguội bỏ đi. **Không diễn giải, không áp luật chọn lõi** (việc của Orchestrator).

## Kết luận ngắn
C1 (MADLAD-3B) và C2 (NLLB-1.3B) đã tải (ghim commit, SHA-256), chuyển int8, chạy cả hai chiều (beam 1 và 4 ở 2 luồng; beam 4 ở 4 luồng vì p95 beam 4/2 luồng > 1000 ms ở mọi chiều) và chấm bằng `bench text-score` không sửa (12/12 mã thoát 0). C3 (NLLB-3.3B, tùy chọn) **không chạy**. 21 test xanh ×3, ba phép cắn đỏ rồi xanh. `check_scope.py`: `ok: true`, 10 tệp, ngoài `allow` rỗng.

## Cảnh báo số đo thời gian (quan trọng)
Thời gian **không nhất quán giữa các cấu hình** (vd. NLLB-1.3B vi→en beam 4/2 luồng median 641 ms nhanh hơn beam 1/2 luồng 953 ms; beam 4/4 luồng 1454 ms chậm hơn 2 luồng; MADLAD en→vi beam 4/2 luồng 2984 ms so với 4 luồng 1422 ms). Tôi **không xác nhận được máy yên** trong suốt lượt chạy (chạy không giám sát, có tiến trình theo dõi nền của chính phiên). Coi cột thời gian là **nhiễu, chưa dùng được để so**; điểm chrF++/COMET/thuật ngữ là tất định nên không bị ảnh hưởng. Cần chạy lại thời gian trên máy yên (Orchestrator đã dự kiến chạy lại một cấu hình của lõi được chọn). Độ phân giải đồng hồ Windows ~15,6 ms (như M1).

## Phiên bản ghim, băm, giấy phép (như ghi trong thẻ model card, không chặn)
| Mô hình | Repo | Commit | Giấy phép (thẻ) | Tệp lớn | SHA-256 |
|---|---|---|---|---|---|
| C1 | `google/madlad400-3b-mt` | `fa184c675da0b5c9e1c8694fccd4e12e2d422094` | apache-2.0 | `model.safetensors` 11 761 587 872 B | `66ff5f8fcaf92291da486fdfbd4d5233cec90e1359348a56e3172c978b3a76d4` |
| C2 | `facebook/nllb-200-distilled-1.3B` | `7be3e24664b38ce1cac29b8aeed6911aa0cf0576` | cc-by-nc-4.0 | `pytorch_model.bin` 5 482 882 236 B | `7e40f838a5aad3d60e9254632ab876bda44340386ca7ebad3e099db7432b04e1` |

Không repo nào có tệp `LICENSE*` riêng (`license_file_present: false`). Băm mọi tệp: `s013_models.jsonl`. Bản tải bỏ tệp `.gguf` của MADLAD. Trọng số ở `E:\LiveTranslate_models\` (ngoài kho).

## Chuyển đổi (ctranslate2 4.8.3, transformers 5.20.2, torch 2.14.1+cpu)
- C1: `ct2-transformers-converter --model E:\LiveTranslate_models\madlad400_3b_mt_hf --output_dir E:\LiveTranslate_models\madlad400_3b_mt_ct2_int8 --quantization int8 --copy_files spiece.model tokenizer.json` → 49,0 s, 2 976 998 533 B, `model.bin` SHA-256 `2725586867e4ed59b2d16ecdfb58ed80086c9d60084572e64afd8765d62cac3f`.
- C2: cùng lệnh với `nllb_200_distilled_1.3b_*` và `--copy_files sentencepiece.bpe.model tokenizer.json` → 27,1 s, 1 410 188 047 B, `model.bin` SHA-256 `d02c1ceb6d79dcd3ac06583d4f84060a49d248939ad6f7b00d60853b09c18702`.
- MADLAD: hai token `<2vi>` và `<2en>` được kiểm có trong từ vựng ở mỗi lần nạp (`verify_prefix_tokens`); cả 6 lần chạy MADLAD qua bước đó.

## Bảng tổng hợp (`s013_summary.csv`; hàng `source=m1` chép từ `.plans/v3/m1_text_results_v2.md`)
Thời gian: p50/p95 ms, bỏ câu đầu; **xem cảnh báo nhiễu ở trên**. peak_ws = đỉnh working set của tiến trình (MB).

| Mô hình | Chiều | Beam | Luồng | chrF++ | COMET | Thuật ngữ | p50 / p95 | peak_ws | load_ms |
|---|---|---|---|---|---|---|---|---|---|
| envit5 (m1) | vi→en | greedy | 2 | 52,861 | 0,8439 | 12/27 | 94 / 188 | | |
| envit5 (m1) | en→vi | greedy | 2 | 52,159 | 0,8738 | 18/37 | 109 / 203 | | |
| NLLB-600M (m1) | vi→en | 1 / 4 | 2 | 51,21 / 51,85 | 0,8234 / 0,8271 | 12/27 | 297/547, 422/859 | | |
| NLLB-600M (m1) | en→vi | 1 / 4 | 2 | 49,11 / 50,60 | 0,8542 / 0,8686 | 13/37, 16/37 | 343/703, 422/859 | | |
| MADLAD-3B | vi→en | 1 | 2 | 55,047 | 0,8563 | 13/27 | 859 / 1641 | 5443 | 11016 |
| MADLAD-3B | vi→en | 4 | 2 | 55,618 | 0,8571 | 13/27 | 1078 / 2203 | 5443 | 8625 |
| MADLAD-3B | vi→en | 4 | 4 | 55,618 | 0,8571 | 13/27 | 844 / 1843 | 5444 | 8312 |
| MADLAD-3B | en→vi | 1 | 2 | 49,911 | 0,8740 | 16/37 | 1015 / 2110 | 5443 | 8390 |
| MADLAD-3B | en→vi | 4 | 2 | 51,885 | 0,8778 | 14/37 | 2984 / 7125 | 5444 | 8672 |
| MADLAD-3B | en→vi | 4 | 4 | 51,885 | 0,8778 | 14/37 | 1422 / 3594 | 5444 | 8391 |
| NLLB-1.3B | vi→en | 1 | 2 | 52,952 | 0,8459 | 11/27 | 953 / 2235 | 2699 | 6031 |
| NLLB-1.3B | vi→en | 4 | 2 | 53,947 | 0,8483 | 12/27 | 641 / 1250 | 2698 | 6329 |
| NLLB-1.3B | vi→en | 4 | 4 | 53,947 | 0,8483 | 12/27 | 1454 / 3344 | 2699 | 7437 |
| NLLB-1.3B | en→vi | 1 | 2 | 52,183 | 0,8758 | 24/37 | 1391 / 2906 | 2698 | 14453 |
| NLLB-1.3B | en→vi | 4 | 2 | 52,545 | 0,8764 | 23/37 | 2000 / 4218 | 2698 | 12204 |
| NLLB-1.3B | en→vi | 4 | 4 | 52,545 | 0,8764 | 23/37 | 578 / 1109 | 2699 | 5657 |

Đĩa CT2: MADLAD 2839 MB, NLLB-1.3B 1345 MB. Không lần chạy nào chạm giới hạn 20 phút hay 16 GB RAM. Thư mục lần chạy: `E:\LiveTranslate_models\s013_runs\` (ngoài kho); nhật ký đầy đủ gồm `overall`: `s013_runs.jsonl`. Điểm giống hệt nhau giữa beam 4 hai và bốn luồng (tất định) là bình thường.

## Phép cắn (`s013_mutations.txt`, khôi phục bằng bản sao, `restored: True`)
1. Token hướng dịch MADLAD dùng mã ngôn ngữ nguồn thay vì đích → 1 test đỏ (`test_madlad_family_puts_the_direction_token...`).
2. Câu khởi động nguội lọt vào kết quả → 3 test đỏ.
3. Đổi thứ tự khóa manifest → 8 test đỏ (assert khóa trong `run()` cũng nổ).
Sau khôi phục: 21 passed.

## Chưa kiểm
- Thời gian trên máy yên (xem cảnh báo); mốc tốc độ **không** dùng được.
- C3 NLLB-3.3B: không chạy (tùy chọn).
- Lặp ba lần thời gian: không làm.
- Số đo của hàng `source=m1` là lời khai chép lại, không tự chạy lại.
- Peak RAM đo bằng `psutil` `peak_wset` của tiến trình chạy (đã gồm lúc nạp mô hình).
- Chưa chấm tay mù; chưa áp luật chọn lõi.
