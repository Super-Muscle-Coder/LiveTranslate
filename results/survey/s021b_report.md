# S-021b: báo cáo bổ sung B0-de (zipformer/transducer de nhỏ, đo lại D2, giấy phép)

20/11/2026. Hợp đồng 2.3.0, ngưỡng `lock_b0_de.md` không đổi. **Không ghi kết luận.** Máy i5-12450HX, CPU, sherpa-onnx 1.13.8, `num_threads 1` greedy, FLEURS de 300 câu hạt 20261120, 3 lần lặp bỏ lần đầu. Số tự động, sơ bộ. Số thô: `s021b_asr_*.json`, `s021b_ram_*.json`.

## Asset tiếng Đức trong release `asr-models` (đủ danh sách)
| Asset | Xử lý |
|---|---|
| nemo-stt_de_fastconformer_hybrid_large_pc-int8 (transducer) | D2, đã đo ở S-021; đo lại ở đây |
| nemo-stt_de_fastconformer_hybrid_large_pc (+ transducer fp32) | cùng mô hình D2 dạng fp32, không đo riêng |
| streaming-zipformer-de-kroko-2025-08-06 | **D4, không nạp được** (xem dưới) |
| nemo-fast-conformer-transducer-en-de-es-fr-14288-int8 | **D5 đo** (fp32 cùng mô hình: không đo) |
| nemo-fast-conformer-transducer-be-de-en-es-fr-hr-it-pl-ru-uk-20k-int8 | **D6 đo** (fp32: không đo) |
| nemo-fast-conformer-ctc-en-de-es-fr-14288 / ...-20k (cả int8) | bỏ: CTC, không phải transducer |
| nemo-canary-180m-flash-en-es-de-fr (cả int8) | bỏ: không nạp dạng transducer trong khảo sát này |
| de.wav | không phải mô hình |
Whisper không đo. Parakeet v3 (D1) đã đo ở S-021.

## ASR, gộp S-021 và S-021b
| Mô hình | WER % | CER % | trung vị ms | p95 ms | RTF | có dấu câu | nền CPU lúc đo | kích thước MB |
|---|---|---|---|---|---|---|---|---|
| D1 Parakeet v3 (S-021) | 6,28 | 2,20 | 1472 | 3247 | 0,132 | 300/300 | 12,4 % | 640 |
| D2 fastconformer-de (S-021) | 6,76 | 4,06 | 620 | 2597 | 0,078 | 297/300 | 21,0 % (nhiễu) | 130 |
| **D2 đo lại (S-021b), máy yên** | 6,76 | 4,06 | 377 | **838** | 0,034 | 297/300 | 6,1 % (chờ 60 s) | 130 |
| D4 Kroko streaming zipformer de | không nạp được | | | | | | | 70 (encoder) |
| D5 fast-conformer transducer en-de-es-fr int8 | 7,16 | 3,98 | 439 | 987 | 0,041 | 297/300 | 6,3 % | ~104 (tar) |
| D6 fast-conformer transducer 10 ngôn ngữ int8, lần 1 | 8,99 | 4,78 | 443 | 1080 | 0,041 | 295/300 | 20,9 % (nhiễu, do tôi chạy D4 trùng) | ~104 |
| **D6 đo lại, máy yên** | 8,99 | – | 392 | 873 | – | 295/300 | 6,8 % | ~104 |
- D4: sherpa-onnx 1.13.8 thoát tiến trình với "No model_type in the metadata! ... Unknown model type in online transducer!" (nguyên văn `s021b_asr_D4_load.log`). Không `pip install`, nên không thử bản khác; không có số G1/G3 cho Kroko, **bước đo streaming đã viết (`decode_streaming`) nhưng chưa chạy được trên mô hình thật**.
- D2 đo lại: p95 giảm 2597 → 838 ms khi máy yên (nền 6 %); WER không đổi.
- G3 bằng p95 theo câu FLEURS nguyên, không theo đoạn VAD (như S-021).

## G6
D5 297/300, D6 295/300, D2 297/300 câu có dấu câu (như D1 300/300 ở S-021); cả ba đạt G1 ≤ 12 % theo số trên.

## G7 (ASR de = D2, một tiến trình/tổ hợp)
| Tổ hợp | Đỉnh working set MB |
|---|---|
| vi+en+de | 2521 |
| de+ru+en | 2949 |
(S-021 với D1: 3322 / 3751.)

## G9
ASR D2 130,2 MB + en-de 73,5 + de-en 73,5 = **277,2 MB** (ước tính từ S-021, chưa dựng gói thật). D5 không ước tính (không phải ứng viên nhỏ tốt nhất theo G3).

## G8 (`results/survey/licenses/de_*/2026-11-20/`)
| Thành phần | Tình trạng |
|---|---|
| D2 (NVIDIA `stt_de_fastconformer_hybrid_large_pc`) | model card HF: CC-BY-4.0, đã lưu (`de_nemo_stt_de_fastconformer_hybrid_large_pc`); archive sherpa không kèm giấy phép |
| D1 (`nvidia/parakeet-tdt-0.6b-v3`) | model card HF: CC-BY-4.0, đã lưu (`de_parakeet_tdt_0.6b_v3`) |
| D4 Kroko | README: mô hình cộng đồng CC-BY-SA; front-matter `license: other, license_name: test`; **tệp LICENSE trên HF rỗng (0 byte)**; chưa đo được nên không dùng |
| D5, D6 | archive không có giấy phép; **không tìm thấy model card gốc của NVIDIA trên HF; giấy phép KHÔNG RÕ** (`de_nemo_multilingual_fastconformer_transducer`) |
| Opus-MT en-de / de-en, FLEURS | đã có từ S-021 |
Điều kiện "Dừng và báo": giấy phép D5/D6 không rõ — dừng ở mức báo; D5/D6 không phải ứng viên tốt nhất theo G3 nên không ảnh hưởng ứng viên đang xét (D2).

## Chưa kiểm
- Kroko (streaming) chưa đo: không nạp được trên sherpa-onnx 1.13.8.
- Không có người đọc tiếng Đức; G3 theo câu nguyên, không theo đoạn VAD; một lần đo mỗi mô hình.
- G7 dùng clip tiếng Đức cho mọi ASR; G9 chưa dựng gói thật.
- Giấy phép D5/D6 không rõ; LICENSE của Kroko rỗng.
- `check_scope` chưa chạy.
- Lỗi quy trình: lần chạy D6 đầu trùng với lần thử nạp D4 (nền 20,9 %), đã đo lại D6 yên; giữ cả hai tệp.

## Kiểm
`pytest scripts/de_survey/tests -q`: 7 passed ×3; phép cắn (`split_for_streaming` cuối thành `n // step`) làm 1 test đỏ, khôi phục 7 passed.

<!-- ===WCA-CHECKPOINT-START===
workflow: de_survey / component: de_runner / agent: coding-agent-survey@2026-11-20#S-021b
EVIDENCE: pytest 7 passed x3, 1 mutation red; s021b_asr_D2_quiet/D5/D6_quiet, s021b_ram_*_D2.
UNSOLVED: Kroko (D4) load failure on sherpa-onnx 1.13.8; D5/D6 licence unknown; Kroko LICENSE empty.
===WCA-CHECKPOINT-END=== -->
