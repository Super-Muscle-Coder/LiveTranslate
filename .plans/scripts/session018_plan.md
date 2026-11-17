# Plan phiên 018 — scripts, TRÊN MÁY (S-018 = B0: khảo sát đo tiếng Nga — ASR, dịch, dấu câu, RAM)

Mã: S-018 (v4, nhóm B, cổng B0) · Soạn: Orchestrator, 17/11/2026 · Bản 1.0 · Hợp đồng **2.2.0** (không đổi) · Làn S-018 (`.plans/lanes/wave49.toml`) · Ước 4-6 giờ · Trên máy (Windows); **cần mạng** (tải mô hình, dữ liệu); bước đo thời gian cần máy yên.
**Điều kiện mở:** `git status --short` trống; snapshot wave49. Đọc trước: `CLAUDE.md` (2, 4, 5, 6, 8, 9), skill `wca-implementation` (`SKILL.md`, `07`, `08`), **`.plans/v4/lock_b0.md`** (ngưỡng đã khóa; bạn không kết luận), `.plans/v4/research/asr_ru_survey_v4.md`, `.plans/v4_scope.md` mục 4, `scripts/asr_survey/` (S-017, mẫu đo ASR: VAD, giải mã từng đoạn, 3 lần lặp bỏ lần đầu), `scripts/survey/s002_common.py` (chuẩn hóa, đếm lỗi).

## Nguồn gốc
Chủ dự án chỉ thêm **tiếng Nga** nếu có mô hình phù hợp (quyết 15/11). Không ai đọc tiếng Nga: chấm bằng dữ liệu công khai có tham chiếu và chỉ số tự động. Phiên này chỉ đo; Orchestrator đối chiếu Khóa B0 và kết luận làm / cân nhắc / không làm.

## Nguồn được phép tải (chỉ những nguồn này)
- **Mô hình** vào `E:\LiveTranslate_models\ru_<tên>\`, ghi URL, kích thước, SHA-256 vào `results/survey/s018_models.jsonl`:
  - R1 GigaAM v2 RNN-T: asset chính thức `sherpa-onnx-nemo-transducer-giga-am-v2-russian-2025-04-19` (GitHub release `k2-fsa/sherpa-onnx`, `asr-models`).
  - R2 Parakeet TDT 0.6B v3: **đã có** `E:\LiveTranslate_models\parakeet_tdt_0.6b_v3_int8\` (S-017), không tải lại.
  - R3 Vosk Zipformer ru: `alphacep/vosk-model-ru` trên Hugging Face, chỉ khi có bản sherpa-onnx nạp được; không nạp được thì ghi và bỏ.
  - Dịch: `Helsinki-NLP/opus-mt-tc-big-en-zle`, `Helsinki-NLP/opus-mt-tc-big-zle-en`, `Helsinki-NLP/opus-mt-vi-ru`, `Helsinki-NLP/opus-mt-ru-vi` (Hugging Face; tên nào không tồn tại thì ghi và bỏ). Chuyển sang CTranslate2 int8 bằng `ct2-transformers-converter` của venv `scripts\survey` (có torch/transformers; chỉ ở khảo sát). Bộ dịch vi↔en dùng gói envit5 đã có (`E:\LiveTranslate_models\envit5_ct2_int8`, tiền tố như engine).
- **Dữ liệu** vào `E:\LiveTranslateData\public\`:
  - FLEURS `ru_ru` phần test (`google/fleurs` trên Hugging Face, CC-BY-4.0).
  - Golos tập test (nguồn chính thức của SberDevices); **đọc giấy phép trước**, giấy phép không cho dùng nghiên cứu phi thương mại hoặc không rõ → bỏ G2, ghi.
  - FLORES-200 devtest: bản gốc của Meta (`facebookresearch/flores`, tệp phát hành `flores200_dataset.tar.gz`, CC-BY-SA-4.0); dùng `eng_Latn`, `vie_Latn`, `rus_Cyrl`. Không dùng bản gated cần đăng nhập.
- Giấy phép mỗi thành phần: lưu văn bản và `source.txt` (URL, ngày, SHA-256) vào `results/survey/licenses/<tên>/2026-11-17/`.

## Việc
1. **Mã** ở `scripts/ru_survey/` (`ru_core.py`, `ru_runner.py`, `config.toml`, `tests/`), venv `scripts\survey\.venv`. Chỉ được cài thêm `sacrebleu` vào venv này nếu thiếu (ghi phiên bản). Không import torch trong tiến trình đo ASR/dịch (torch chỉ ở bước chuyển đổi).
2. **ASR (G1-G3):** R1, R2, R3 trên FLEURS ru (300 câu, `random.Random(20261117)` trên danh sách id đã sắp xếp) và Golos (300 câu, cùng cách). Âm thanh 16 kHz mono; mỗi câu là một đoạn (FLEURS và Golos đã cắt sẵn; không chạy VAD). `num_threads 1`, greedy. Chuẩn hóa ru: NFC, chữ thường, ё→е, bỏ dấu câu, số giữ nguyên dạng (ghi số câu có chữ số). WER/CER tổng lỗi / tổng từ. Giải mã: 3 lần lặp, bỏ lần đầu, trung vị và p95. R2: đếm câu ra chữ không phải Kirin (dấu hiệu nhận nhầm ngôn ngữ).
3. **Dịch (G4, G5):** FLORES-200 devtest 1012 câu; en→ru (tc-big-en-zle với thẻ đích `>>rus<<`; kiểm bằng mã rằng thiếu thẻ thì đầu ra sai ngôn ngữ, ghi số câu), ru→en (tc-big-zle-en), vi→ru và ru→vi theo **hai đường**: thẳng (opus-mt-vi-ru / ru-vi) và qua tiếng Anh (envit5 + tc-big). CTranslate2, `beam_size` 1 như engine, `inter_threads 1`, `intra_threads 2`. chrF++ (`sacrebleu`, `word_order 2`), thời gian dịch mỗi câu trung vị/p95. Kiểm ngôn ngữ đầu ra bằng bảng chữ (tỉ lệ câu ru có chữ Kirin; câu vi có dấu tiếng Việt).
4. **Dấu câu (G6):** ru→en trên FLORES với nguồn đã bỏ dấu câu, chữ thường; so chrF++ với nguồn gốc. Ghi R2 có tự sinh dấu câu hay không (tỉ lệ câu có dấu câu trong đầu ra trên FLEURS).
5. **RAM (G7):** một tiến trình con nạp cùng lúc: Silero VAD, Zipformer vi, Parakeet v2 en (`packs_v3\asr-en-parakeet-1.0.0`), ASR ru tốt nhất theo WER FLEURS, envit5, tc-big hai chiều, và mô hình vi↔ru thẳng nếu đường thẳng tốt hơn; chạy 20 câu qua mỗi mô hình; ghi working set sau nạp và đỉnh (psutil).
6. **Kiểm.** Test (`scripts/ru_survey/tests/`, chạy 3 lần, 3 phép cắn): chọn câu xác định theo hạt; chuẩn hóa ru (ё→е, bỏ dấu); bỏ lần lặp đầu khi tính thời gian. `check_scope ... check` nếu chạy được.

## Giao
`results/survey/s018_report.md`: kết luận một dòng (**không** làm/cân nhắc/không làm); bảng ASR (WER/CER theo bộ, giải mã trung vị/p95, RTF, RAM, kích thước, giấy phép); bảng dịch (chrF++, thời gian, kiểm ngôn ngữ) cho 6 chiều và hai đường vi↔ru; bảng dấu câu; RAM G7; nguồn và SHA-256; giấy phép (ghi mâu thuẫn nếu có); **chưa kiểm**. Số thô `results/survey/s018_*`. Khối checkpoint giao thức 07.

## Không làm
Chỉ ghi `scripts/ru_survey/**`, `results/survey/s018_*`, `results/survey/licenses/**` (thư mục mới của phiên), và ngoài kho `E:\LiveTranslate_models\ru_*`, `E:\LiveTranslate_models\opus_mt_*`, `E:\LiveTranslateData\public\**`. Không sửa `engine/`, `bench/`, hợp đồng, gói. Không dùng `v3test-*`, `v4test-*`. Không dựng gói (việc của B-014 nếu "làm"). Không kết luận. Không `git add/commit/push`. Không tải từ nguồn ngoài danh sách; không dùng bản chuyển đổi của cá nhân trừ R3 nếu chỉ có bản đó (ghi rõ).

## Dừng và báo khi
Một nguồn bắt buộc (R1, FLEURS, FLORES-200, tc-big) không tải được; giấy phép mâu thuẫn giữa hai nguồn chính thức; đo cần sửa mã engine; RAM vượt khả năng máy.
