# S-021 (B0-de): báo cáo khảo sát tiếng Đức

Phiên coding-agent-survey, 20/11/2026. Hợp đồng 2.3.0 (không đổi). **Không ghi kết luận**: Orchestrator đối chiếu `.plans/v5/lock_b0_de.md`.
Máy: i5-12450HX, CPU, sherpa-onnx 1.13.8, CTranslate2 4.8.3, ASR `num_threads 1` greedy, dịch `intra_threads 2`, `inter_threads 1`, `beam_size 1`; không giả lập nhân; không import torch trong tiến trình đo. Mọi số đều là tự động, sơ bộ (không có người đọc tiếng Đức). Bảng đầy đủ: `s021_tables.md`; số thô `s021_*.json`.

## ASR (FLEURS de_de test, 300 câu, hạt 20261120, chuẩn hóa de theo khóa)
| Mô hình | WER % | CER % | giải mã trung vị ms | p95 ms | RTF | câu sai ngôn ngữ (chưa xác định) | đầu ra có dấu câu | RAM sau nạp MB | đỉnh RAM MB | kích thước MB |
|---|---|---|---|---|---|---|---|---|---|---|
| D1 Parakeet TDT 0.6B v3 int8 | 6,28 | 2,20 | 1472 | 3247 | 0,132 | 1 (1) | 300/300 | 741 | 1779 | 640 |
| D2 NeMo stt_de_fastconformer_hybrid_large_pc transducer int8 | 6,76 | 4,06 | 620 | 2597 | 0,078 | 0 (1) | 297/300 | 228 | 1064 | 130 |
| D3 Vosk de | không có | | | | | | | | | |

- p95 là p95 của thời gian giải mã từng câu FLEURS (câu dài, trung vị độ dài âm thanh không cắt theo VAD), không phải đoạn VAD. Thời gian = trung vị 2 lần lặp sau khi bỏ lần đầu.
- D2 chọn vì: transducer chuyên tiếng Đức, int8, 108 MB nén, có trong release `asr-models` (các asset khác có `de`: Canary-180m-flash, fast-conformer CTC/transducer đa ngôn ngữ, zipformer streaming Kroko — không đo).
- Kiểm tra nền CPU: D1 12,4 % (yên); **D2 21,0 % (nhiễu, đã chờ 120 s; có thể làm thời gian D2 cao hơn thực)**.
- Kiểm ngôn ngữ đầu ra bằng danh sách từ chức năng de/en/dấu Việt/chữ khác (heuristic, không phải bộ nhận ngôn ngữ).
- D3: `alphacep/vosk-model-de` không tồn tại ở Hugging Face (lỗi 401 RepositoryNotFound) → ghi và bỏ.

## Dịch (FLORES-200 devtest, 1012 câu, chrF++ word_order 2)
| Chiều | Đường | chrF++ | thời gian/câu trung vị ms | p95 ms | đầu ra đúng ngôn ngữ (sai; chưa xác định) |
|---|---|---|---|---|---|
| en→de | opus-mt-en-de | 60,22 | 79 | 135 | 990 (13; 9) |
| de→en | opus-mt-de-en | 64,58 | 74 | 126 | 1001 (11; 0) |
| vi→de | thẳng opus-mt-vi-de | 39,22 | 74 | 131 | 995 (15; 2) |
| vi→de | qua en (envit5 + en-de) | 48,79 | 587 | 1030 | 992 (11; 9) |
| de→vi | thẳng opus-mt-de-vi | 42,90 | 84 | 144 | 1012 (0; 0) |
| de→vi | qua en (de-en + envit5) | 52,55 | 563 | 1011 | 1012 (0; 0) |
Phụ: vi→en envit5 60,25; en→vi envit5 59,67. Bản tc-big en↔de không tồn tại trên Hugging Face (ghi và bỏ).

## Dấu câu (G6)
de→en chrF++ nguồn có dấu 64,58; nguồn bỏ dấu câu và viết thường 54,51; giảm 10,07 điểm. D1 tự sinh dấu câu: 300/300 đầu ra có dấu câu (WER ở trên đã chuẩn hóa bỏ dấu); D2: 297/300.

## RAM (G7), một tiến trình mỗi tổ hợp, ASR de = D1 (WER thấp nhất)
| Tổ hợp | Thành phần | Đỉnh working set MB |
|---|---|---|
| vi+en+de | VAD, zipformer vi, parakeet v2 en, D1; envit5, en-de, de-en, vi-de, de-vi | 3322 |
| de+ru+en | VAD, D1, GigaAM ru, parakeet v2 en; en-de, de-en, tc-big en-ru, tc-big ru-en (de↔ru qua tiếng Anh, không mô hình thẳng) | 3751 |
Mỗi ASR chạy 20 clip tiếng Đức, mỗi dịch 20 câu; ASR vi/en/ru đọc clip tiếng Đức (chỉ đo bộ nhớ).

## Kích thước (G9), ước tính zip theo luật build_pack (.onnx/.bin lưu nguyên, còn lại deflate; chưa tính manifest/giấy phép vài KB)
ASR D1 639,5 MB; ASR D2 130,2 MB; dịch en-de 73,5 MB; de-en 73,5 MB; vi-de 73,5; de-vi 73,5.
ASR + en-de + de-en: D1 786,5 MB; D2 277,2 MB.

## Giấy phép (`results/survey/licenses/de_*/2026-11-20/`)
- opus-mt-en-de: thẻ `cc-by-4.0`; opus-mt-de-en, vi-de, de-vi: `apache-2.0` (README bản sao). FLEURS: CC-BY-4.0 (README).
- D1: đã có từ S-017/S-018 (không tải lại, giấy phép không ghi lại ở phiên này).
- **D2: archive sherpa-onnx không chứa tệp giấy phép/README; văn bản giấy phép gốc chưa có** (nguồn gốc NVIDIA NeMo nằm ngoài danh sách tải của plan). Ghi nhận cho G8.
- Không thấy mâu thuẫn giữa các nguồn đã có.

## Nguồn và SHA-256
`results/survey/s021_models.jsonl` (URL, kích thước, SHA-256, revision); chuyển CTranslate2 int8: `s021_convert.jsonl` (4 mô hình, returncode 0).

## Chưa kiểm
- Không có người đọc tiếng Đức; chrF++ và WER là số tự động.
- Chưa đo giải mã theo đoạn VAD (G3 đo theo câu FLEURS nguyên); chưa đo D2 trên máy yên (nền 21 %).
- Văn bản giấy phép của D2 và D1 chưa lưu; D3 và tc-big en↔de không có.
- Chưa đo các ASR khác có `de` (Canary, Kroko zipformer, fast-conformer đa ngôn ngữ).
- Bộ kiểm tra ngôn ngữ là heuristic từ chức năng; câu ngắn có thể "chưa xác định".
- G7 dùng clip tiếng Đức cho mọi ASR; RAM chưa đo khi chạy đồng thời nhiều luồng thật.
- Kích thước zip chưa dựng gói thật (không dựng gói theo plan).

## Kiểm
`scripts/survey/.venv/Scripts/python -m pytest scripts/de_survey/tests -q`: 6 passed, 3 lần liền. Ba phép cắn đều làm 1 test đỏ (hạt đổi, NFC→NFD, không bỏ lần lặp đầu), khôi phục lại 6 passed. `check_scope` chưa chạy (cây có thay đổi của làn S-020 song song và `.plans/` chưa sạch từ đầu phiên: `git status` không trống khi mở phiên).

<!-- ===WCA-CHECKPOINT-START===
workflow: de_survey / component: de_runner / agent: coding-agent-survey@2026-11-20#S-021
EVIDENCE: pytest 6 passed x3, 3 mutations red; raw results s021_asr_D1/D2, s021_mt, s021_ram_*, s021_size.
UNSOLVED: D2 timing under noisy CPU; D2/D1 licence text; D3 and tc-big absent.
===WCA-CHECKPOINT-END=== -->
