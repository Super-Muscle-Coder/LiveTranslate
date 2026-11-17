# S-018 — Báo cáo khảo sát B0 (tiếng Nga) · 17/11/2026

**Kết luận một dòng:** số đo tự động, sơ bộ, chưa người bản ngữ kiểm; không kết luận làm/cân nhắc/không làm (việc của Orchestrator đối chiếu `.plans/v4/lock_b0.md`). Ghi nhận: G2 (Golos) **không đo được** vì nguồn chính thức có chứng chỉ TLS hết hạn.

Máy: i5-12450HX (8 nhân / 12 luồng), 32 GB, Windows, chỉ CPU. sherpa-onnx 1.13.8, CTranslate2 4.8.3, `num_threads 1` (ASR), dịch `intra_threads 2`, `inter_threads 1`, `beam_size 1`. Không giả lập giới hạn nhân. Không import torch trong tiến trình đo (`torch_imported` ghi trong số thô). CPU nền trước phép đo R1: 8,8 % (không nhiễu).

## 1. ASR (FLEURS ru test, 300 câu, hạt `20261117`)
Mỗi câu là một đoạn (không VAD), 3 lần lặp, bỏ lần đầu, lấy trung vị các lần còn lại. Câu FLEURS dài (trung vị 11 s); G3 ở đây là thời gian giải mã **cả câu**, không phải từng đoạn VAD ngắn. WER/CER gộp (tổng lỗi / tổng từ), sau chuẩn hóa ru.

| Mô hình | WER % | CER % | Giải mã trung vị ms | p95 ms | RTF | Chữ không Kirin | Đầu ra có dấu câu | Chữ số trong đầu ra (trong tham chiếu) | RAM sau nạp MB | Đỉnh RAM MB | Kích thước MB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R1 GigaAM v2 RNN-T | 7,69 | 5,29 | 1616 | 2822 | 0,146 | 0 | 0/300 | 0 (72) | 319 | 1170 | 230 |
| R2 Parakeet TDT 0.6B v3 | 8,30 | 2,65 | 1422 | 2481 | 0,129 | 0 | 300/300 | 61 (72) | 739 | 1601 | 640 |
| R3 Vosk Zipformer ru | 10,00 | 5,79 | 228 | 429 | 0,021 | 0 | 20/300 | 0 (72) | 186 | 660 | 70 |

- Golos (G2): **không đo**. Máy chủ duy nhất README liệt kê (`cdn.chatwm.opensmodel.sberdevices.ru`) báo `SEC_E_CERT_EXPIRED`; không tắt kiểm chứng chỉ (quy ước 16). Giấy phép Golos đã đọc (mục 5): không có điều khoản phi thương mại ở phần đã đọc; lý do bỏ G2 là nguồn, không phải giấy phép.
- Chữ số: 72/300 tham chiếu có chữ số. R1 và R3 đọc số thành chữ (0 chữ số trong đầu ra), R2 giữ dạng chữ số ở 61 câu. Chuẩn hóa chỉ giữ chữ số nguyên dạng (theo plan) nên các khác biệt này tính là lỗi từ; WER của R1, R3 vì thế có thể cao hơn mức "đúng nghĩa".
- R2: 0/300 câu ra chữ không phải Kirin (không thấy nhận nhầm ngôn ngữ).
- R3 (Vosk): nạp được bằng sherpa-onnx (zipformer transducer int8 của `alphacep/vosk-model-ru`).
- Đỉnh RAM: working set cực đại của tiến trình đo từng mô hình (gồm dữ liệu âm thanh nạp sẵn).

## 2. Dịch (FLORES-200 devtest, 1012 câu)
chrF++ (`sacrebleu` 2.6.0, `word_order 2`). Thời gian: một lượt, mỗi câu một lần dịch (sau 1 câu khởi động), trung vị / p95. Chiều pivot = tổng thời gian hai chặng.

| Chiều | Mô hình | chrF++ | Trung vị ms | p95 ms | Đúng ngôn ngữ đích / 1012 |
|---|---|---|---|---|---|
| en→ru | tc-big en-zle, thẻ `>>rus<<` | 56,24 | 181 | 313 | 1012 |
| ru→en | tc-big zle-en | 60,41 | 173 | 298 | 1011 |
| vi→ru thẳng | opus-mt-vi-ru | 34,58 | 77 | 140 | 1011 |
| vi→ru qua tiếng Anh | envit5 + tc-big | 46,28 | 362 | 656 | 1012 |
| ru→vi thẳng | opus-mt-ru-vi | 40,37 | 89 | 155 | 1012 |
| ru→vi qua tiếng Anh | tc-big + envit5 | 51,26 | 384 | 650 | 1012 |
| (chặng) vi→en | envit5 | 60,25 | 176 | 389 | 1003 |
| (chặng) en→vi | envit5 | 59,67 | 204 | 340 | 1012 |

- Thiếu thẻ `>>rus<<` (en→ru, 1012 câu): **0/1012** đầu ra sai ngôn ngữ, chrF++ 56,37 (có thẻ: 56,24). Giả thiết của plan ("thiếu thẻ thì sai ngôn ngữ") **không quan sát được**. Thẻ có trong `vocab.json` (kiểm bằng mã).
- Đường vi↔ru: qua tiếng Anh cao hơn đường thẳng ở cả hai chiều (+11,7 và +10,9 điểm), chậm hơn khoảng 4-5 lần.
- Kiểm ngôn ngữ bằng bảng chữ: ru = ≥ 50 % chữ cái Kirin; vi = có chữ/dấu thanh riêng của tiếng Việt; en = không có chữ Kirin và không có dấu tiếng Việt. 9 câu vi→en (envit5) bị đánh dấu "không phải tiếng Anh thuần" (chưa xem tay).

## 3. Dấu câu (G6)
| Phép đo | Kết quả |
|---|---|
| ru→en, nguồn có dấu câu (chrF++) | 60,41 |
| ru→en, nguồn bỏ dấu câu, chữ thường (chrF++) | 55,82 |
| Giảm | 4,60 điểm |
| R2 tự sinh dấu câu | 300/300 câu FLEURS có dấu câu; WER 8,30 % (sau bỏ dấu câu) |
| R1 | 0/300 có dấu câu |
| R3 | 20/300 có dấu câu |

## 4. RAM (G7)
Một tiến trình con nạp cùng lúc: Silero VAD, Zipformer vi, Parakeet v2 en, **R1** (ASR ru tốt nhất theo WER FLEURS), envit5, tc-big en→ru, tc-big ru→en; mỗi mô hình chạy 20 câu. Không nạp mô hình vi↔ru thẳng vì đường qua tiếng Anh tốt hơn (plan: chỉ nạp nếu đường thẳng tốt hơn).

**Đỉnh working set: 2740 MB** (giới hạn khóa 6144 MB). Chi tiết ở `results/survey/s018_ram.json`, `s018_tables.md`.

Hạn chế: (a) ba mô hình dịch được tạo cùng lúc trước khi ghi mốc nên các dòng "loaded" của envit5/tc-big gộp chung; tổng và đỉnh vẫn đúng; (b) recognizer vi và en giải mã 20 câu **tiếng Nga** (chỉ đo bộ nhớ, không đo độ chính xác); (c) Parakeet v2 lấy từ thư mục giải nén của S-017, không giải nén từ gói `packs_v3` (chưa so từng byte).

## 5. Nguồn, băm, giấy phép (G8: văn bản giấy phép gốc ở `results/survey/licenses/<tên>/2026-11-17/`)
| Thành phần | Nguồn | Phiên bản / SHA-256 | Giấy phép |
|---|---|---|---|
| R1 GigaAM v2 RNN-T | GitHub `k2-fsa/sherpa-onnx` asr-models | SHA-256 tệp nén `6c4bec4c4a70961fc4ec583bf5506089480a9a649c1816ef96b6e4fb8338cd71` (172 422 327 B) | MIT (repo GigaAM, đã lưu). Lưu ý: tệp `LICENSE` trong gói tải về (180 KB) là giấy phép của dự án sherpa-onnx, không phải của mô hình; README gói trỏ tới LICENSE của GigaAM |
| R2 Parakeet TDT v3 | S-017 (không tải lại) | xem `s017_models.jsonl` | theo bản ghi S-017 (chưa kiểm lại ở phiên này) |
| R3 Vosk ru | HF `alphacep/vosk-model-ru` | commit `df6a54a4d8e5d43e82675e4f5dba2d507731a0d1` | Apache-2.0 (nhãn HF; README đã lưu) |
| tc-big en-zle | HF `Helsinki-NLP/opus-mt-tc-big-en-zle` | `708be1d372fe4c358a352f404e6dc9ca0126ba48` | CC-BY-4.0 (nhãn HF) |
| tc-big zle-en | HF `Helsinki-NLP/opus-mt-tc-big-zle-en` | `09a40f722d6d8b76aaad6fe51a06c914622a13d1` | CC-BY-4.0 (nhãn HF) |
| opus-mt vi-ru | HF `Helsinki-NLP/opus-mt-vi-ru` | `5bd007581cc73ee52bf6cecae26db62f4e8cee36` | Apache-2.0 (nhãn HF) |
| opus-mt ru-vi | HF `Helsinki-NLP/opus-mt-ru-vi` | `15b6e46084ee348e33bd89153746ca55e38fd991` | Apache-2.0 (nhãn HF) |
| FLEURS ru test | HF `google/fleurs` | commit `70bb2e84b976b7e960aa89f1c648e09c59f894dd` | CC-BY-4.0 |
| FLORES-200 | `dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz` (đường dẫn trong README `facebookresearch/flores`) | SHA-256 `b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6` (25 585 843 B) | CC-BY-SA-4.0 (LICENSE của repo đã lưu) |
| Golos test | không tải được | — | PDF `license/en_us.pdf` đã đọc (giải mã một phần, 5 trang): "Public license with attribution and conditions reserved", làm lại từ CC BY-SA 4.0; không thấy điều khoản phi thương mại ở phần đã đọc |

Mô hình dịch đã chuyển sang CTranslate2 int8 bằng `ct2-transformers-converter` (torch 2.14.1+cpu chỉ ở bước này) vào `E:\LiveTranslate_models\opus_mt_*_ct2_int8`. Băm từng tệp ở `s018_models.jsonl`.

Ghi chú sự cố: (1) URL FLORES đầu tiên (`.../flores200/...`) trả `AccessDenied`, đổi sang `.../nllb/...` (có dòng `failed` trong `s018_models.jsonl`, giữ nguyên làm vết); (2) lần chuyển đổi đầu tiên chết khi ghi nhật ký sau khi đã chuyển xong tc-big zle-en, nên bản ghi chuyển đổi của mô hình này **không có** trong `s018_convert.jsonl`; (3) mạng GitHub rất chậm, GigaAM tải bằng `ru_fetch_ranges.py` (16 đoạn song song, ghép lại; SHA-256 ở trên tính trên tệp ghép); (4) kiểm ngôn ngữ đầu ra tiếng Anh ban đầu có lỗi mã (báo 0/1012), đã sửa và tính lại từ các bản dịch đã lưu (`language_check_recomputed_after_fix` trong `s018_mt.json`); (5) bộ chọn tệp của bước RAM lỗi lần đầu (decoder vi không có bản int8), đã sửa và chạy lại.

## 6. Kiểm
- `scripts/ru_survey/tests`: 6 test, chạy 3 lần: 6 passed x3. Ba phép cắn (giữ lần lặp đầu; bỏ ё→е; không sắp xếp trước khi chọn mẫu): mỗi phép làm đúng 1 test đỏ; đã khôi phục mã gốc, 6 passed.
- `check_scope.py --lanes-file .plans\lanes\wave49.toml check`: `ok: true`; 41 tệp, tất cả thuộc làn S-018; `outside_lanes`, `forbidden`, `ambiguous`, `orchestrator_zone` đều rỗng.
- Không `git add/commit/push` do tôi. `git status` hiện một số tệp ở trạng thái `A` (intent-to-add), có thể do `check_scope.py`.

## 7. Chưa kiểm
- G2 (Golos): không đo.
- Không có người đọc tiếng Nga: chrF++ và WER là chỉ số tự động; chưa đánh giá độ tự nhiên.
- Chuẩn hóa số: không đổi chữ số ↔ chữ; ảnh hưởng WER chưa tách riêng.
- Thời gian giải mã đo trên câu FLEURS dài nguyên câu, không qua VAD; chưa đo thời gian theo đoạn VAD ngắn.
- Thời gian dịch: một lượt, không lặp 3 lần; chưa có khoảng tin cậy.
- Chưa so byte Parakeet v2 trong `packs_v3` với thư mục S-017; chưa kiểm lại giấy phép Parakeet v3 ở phiên này.
- 9 câu vi→en bị cờ ngôn ngữ chưa xem tay; 1 câu ru→en và 1 câu vi→ru bị cờ ngôn ngữ.
- Giấy phép Golos: PDF chỉ giải mã một phần (khoảng 9000 ký tự đầu), chưa đọc hết 5 trang.
- Không dựng gói, không thử trong engine.

## Khối checkpoint (giao thức 07)
```
# ===WCA-CHECKPOINT-START===
# workflow: ru_survey (scripts, ngoài layer)
# clause: n/a
# component: scripts
# last_updated_by: coding-agent-survey@2026-11-17#S-018
# last_updated_at: 2026-11-17T12:00:00+07:00
#
# EXPERIENCES: [Golos CDN hết hạn chứng chỉ: bỏ G2; GitHub ~10 KB/s mỗi kết nối nhưng tải song song theo đoạn nhanh; tc-big nhận ra tiếng Nga cả khi thiếu thẻ >>rus<<; sherpa-onnx nạp được GigaAM (decoder/joiner fp32) và Vosk ru; hàm kiểm ngôn ngữ en phải loại chữ Kirin chứ không dùng is_non_cyrillic_output]
#
# UNSOLVED_PROBLEMS: [Golos chưa đo; chưa có người đọc tiếng Nga; chưa đo giải mã theo đoạn VAD; thời gian dịch một lượt]
#
# EVIDENCE: [results/survey/s018_asr_R1.json, s018_asr_R2.json, s018_asr_R3.json, s018_mt.json, s018_ram.json, s018_tables.md, s018_models.jsonl, s018_convert.jsonl, licenses/*; pytest 6 passed x3, 3 phép cắn đỏ]
#
# NOTES: [Orchestrator đối chiếu lock_b0.md và kết luận; không đổi ngưỡng]
# ===WCA-CHECKPOINT-END===
```
