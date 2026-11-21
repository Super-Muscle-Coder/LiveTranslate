# B-016: báo cáo (21/11/2026)

**Kết luận:** ba gói tiếng Đức dựng và nhập được cùng 7 gói `packs_release_v4`; dịch en↔de, vi↔de (qua tiếng Anh) và ASR de chạy đúng trên engine thật, không sửa engine. Bộ cài ước ~1,92 GB, dưới ngưỡng 2,5 GB.

## Gói (`E:\LiveTranslate_models\packs_v5\`; đơn ở `bench/orders/`)
| Gói | Kích thước (B) | SHA-256 |
|---|---|---|
| `asr-de-fastconformer-1.0.0.zip` | 136 488 410 | `a67dfb58a1cd39d3d4cef2dd45e563561de186032e87a283a4b421fd40529ca5` |
| `mt-opus-en-de-1.0.0.zip` | 77 056 576 | `81542c18d744426dabf16d84886e45dd162f24bbe1c188e61fa412bebc70d8b4` |
| `mt-opus-de-en-1.0.0.zip` | 77 055 634 | `8a2c235e28d383d34e7b95ae9607a27bbdef60da4e331e53a16bc9bd485e16e6` |

- ASR: nguồn `de_fastconformer_transducer_int8\...-int8` (int8 `encoder/decoder/joiner` + `tokens.txt`), `sherpa_offline_transducer`, `segment_redecode`, `needs_punctuation=false` (G6: 297/300 câu tự sinh dấu câu), CC-BY-4.0 (model card NVIDIA, revision `f4df00ef...`).
- MT: dựng thẳng từ HF bằng `ctranslate2_from_hf` int8 (đường Marian của D-2), `ct2_options` rỗng, không thẻ đích. Thư mục nguồn tạm `E:\LiveTranslate_work\b016\{en-de,de-en}` (bản sao `_hf` + `ct2_options.json`).
- **Giấy phép khác dự đoán của plan:** en→de CC-BY-4.0; **de→en là Apache-2.0** (thẻ HF của `opus-mt-de-en` ghi apache-2.0, đã lưu ở `licenses/de_opus_mt_de_en`). Manifest ghi đúng từng cái, văn bản giấy phép là model card đã lưu (không có tệp legalcode riêng cho nhóm de; ASR và en→de chỉ có model card). Revision: en→de `6183067f...`, de→en `1a922f3b...`.
- Không đóng gói vi↔de thẳng.

## Nhập qua engine
`import-pack` 10 zip (7 của v4 + 3 mới) vào `E:\LiveTranslate_work\engine_data_b016`: thành công cả 10 (`files_verified` 5/7/7 cho ba gói mới). Không cần sửa mã engine.

## Dịch (`text-eval` + `text-score`, 20 câu FLORES-200 devtest, hạt `Random(20261121)`; chrF++ trung bình câu, COMET wmt22; `results/bench/b016_mt_smoke.json`)
| Hướng | chrF++ | COMET | Có chữ Latin | Có umlaut/ß | Rác (`⁇`,`<unk>`,rỗng) | trung vị / p95 dịch |
|---|---|---|---|---|---|---|
| en→de | 58,69 | 0,806 | 20/20 | 20/20 | 0 | 94 / 109 ms |
| de→en | 58,31 | 0,867 | 20/20 | — | 0 | 79 / 109 ms |
| vi→de (qua en) | 47,04 | 0,789 | 20/20 | 19/20 | 0 | 281 / 422 ms |
| de→vi (qua en) | 50,26 | 0,856 | 20/20 | — | 0 | 305 / 391 ms |
`pack_ids` của vi→de và de→vi là hai gói (đi qua tiếng Anh). S-021 (cả 1012 câu): en→de 60,22, de→en 64,58, vi→de 48,79, de→vi 52,55; mẫu 20 câu lệch 1,5-6 điểm, cùng thứ tự độ lớn (mẫu nhỏ, chưa phải đo ngưỡng).

## ASR (`bench run` de→en, 5 câu FLEURS de ngoài 300 câu S-021; bộ `E:\LiveTranslateData\public\fleurs_de_b016`, câu khác nhau, hạt 20261121)
- WER **5,60 %**, CER 3,85 % (chuẩn hóa NFC, hạ chữ, bỏ dấu câu; số không đổi thành chữ). 10 câu chốt cho 5 đoạn, không đoạn rỗng, 0 câu không gán được. 9/10 câu chốt có dấu câu.
- Chốt câu (`final_emitted.value_ms`): trung vị 813 ms, p95 1812 ms (n = 10, chỉ mô tả); giải mã trung vị 266 ms.
- Lỗi mẫu: "13" đọc thành "dreizehn", "z. B.", "First Lady" thành "Fürst Lady". Chi tiết `b016_asr_smoke.txt`.

## Kích thước bộ cài
- `packs_release_v4` (7 gói) 1 575 970 491 B + 3 gói mới 290 600 620 B = **1 866 571 111 B (1780 MiB)**.
- Bộ cài 4.0.1 hiện tại 1 629 005 342 B ⇒ phần ngoài gói ≈ 53 MB. Ước bộ cài với 10 gói ≈ 1 629 005 342 + 290 600 620 = **1 919 605 962 B ≈ 1,92 GB** (< 2,5 GB). Ước tính, chưa dựng.

## Test
`bench/tests/contract` + `build_pack`: **235 passed** ×3 (`b016_tests_cb_{1,2,3}.txt`). Toàn bộ `bench/tests`: **894 passed, 11 skipped** ×3 (`b016_tests_full_{1,2,3}.txt`). Đúng mốc.

## Chưa kiểm
Người bản ngữ chưa đọc tiếng Đức (mọi số là tự động); ASR chỉ 5 câu, một lần chạy; độ trễ chốt câu trên máy yên và p95 trên số mẫu đủ chưa đo (n = 10); mẫu dịch 20 câu; bộ cài chưa dựng thật (ước tính); ui và 3 làn de+vi+en chưa thử với gói; `text-eval`/`bench run` chạy bằng `packs_release_v4` VAD (không phải v3); danh mục gói còn phải do Orchestrator đưa vào hợp đồng/cài đặt nếu cần.

## Khối checkpoint (giao thức 07)
STATUS: DONE · LAYER: bench · FILES: bench/orders/{asr-de-fastconformer,mt-opus-en-de,mt-opus-de-en}.json, results/bench/b016_* · UNSOLVED: — · EVIDENCE: 3 gói dựng + nhập engine 10/10; chrF++ en→de 58,7, de→en 58,3, vi→de 47,0, de→vi 50,3; WER de 5,60 % (5 câu); pytest 235 ×3, 894+11 skipped ×3; ước bộ cài 1,92 GB.
