# Báo cáo phiên S-001 (scripts/survey) — tốc độ, bộ nhớ, thời gian nạp, giấy phép

Agent: coding-agent@2026-10-20#001 · Ngày đo: 20/10/2026. Mọi số bên dưới truy được tới một dòng JSONL trong `results/survey/`; số `[n]` là số dòng (đếm từ 1) trong tệp nêu ở tiêu đề bảng. Bảng đầy đủ do `make_report.py` sinh ở `s001_report_tables.md`. **Không có kết luận chọn mô hình** (thuộc Orchestrator theo quy tắc 7.1). **Không có số nào dùng để kết luận chất lượng**: âm thanh là `test_wavs` của nhà phát hành (`audio_source: vendor_test_wavs`), câu dịch do agent viết (`text_source: agent_written_speed_only`).

## 1. Cần chú ý trước

### 1.1 Giấy phép (chi tiết ở `s001_license_check.md`)

| Mục | Tình trạng |
|---|---|
| Zipformer-vi 20/04/2025 | **Không đọc được** văn bản giấy phép gốc: kho HF nguồn chỉ có thẻ `license: apache-2.0` (README 31 byte), không có tệp LICENSE |
| envit5-translation | **Không đọc được** văn bản OpenRAIL: kho HF chỉ có thẻ `license: openrail`; không có văn bản hay danh sách hạn chế sử dụng để chép. Yêu cầu "chép nguyên mục hạn chế sử dụng" của plan chưa làm được |
| Mục "không khớp" | Không có |
| Các thành phần còn lại đã tải (sherpa-onnx, CTranslate2, Silero, Parakeet, OPUS-MT ×2, PhoWhisper, Moonshine tiny/base) | Khớp Bảng 6.1 (OPUS-MT khớp ở mức thẻ model card; văn bản Apache chuẩn từ apache.org) |

### 1.2 Mô hình không nạp được / ID phải thay

Không có. 15 mô hình có bản ghi trong `s001_models.jsonl`; không dòng nào `load_failed` trong `s001_asr_speed.jsonl` (300 dòng), `s001_mt_speed.jsonl` (24), `s001_concurrent.jsonl` (12). Mọi ID trong plan mở lại được; commit HF đều trùng giá trị đã ghim (`revision_match: true`).

### 1.3 Lệch so với thông tin đã chốt

- `deviations` trong `s001_env.jsonl` (hai dòng, 14:05 và 18:22): **rỗng**. Cắm sạc, lớp phủ nguồn AC = `ded574b5-…` (Best performance) ở cả hai lần. `powercfg /getactivescheme` vẫn in "Balanced" vì Best performance là overlay của Windows 11, không phải scheme.
- Hash: tarball Zipformer-vi và Moonshine-base trùng SHA-256 Orchestrator đã ghi (`s001_models.jsonl` dòng 2 và 16). Plan không cho giá trị của Parakeet và Moonshine-tiny, Silero nên không đối chiếu được; đã ghi hash thực, kích thước trùng plan (482.468.385 / 107.600.538 / 643.854 byte).
- **Phần mềm diệt virus chặn TLS** (AVG Web/Mail Shield Root re-sign HTTPS): pip, urllib, huggingface_hub báo `CERTIFICATE_VERIFY_FAILED`. Plan không nêu. Đã xử lý bằng bộ chứng chỉ xuất từ kho tin cậy của Windows (`make_ca_bundle.py`, `SSL_CERT_FILE`) — vẫn xác minh chứng chỉ đầy đủ; không tắt diệt virus, không thêm ngoại lệ, không `--trusted-host`.
- Mạng ban đầu rất chậm (vài chục KB/s, có lúc đứng); sau đó tốc độ bình thường. Không ảnh hưởng số đo (tải xong trước khi đo).
- **Chuyển đổi envit5**: `ct2-transformers-converter` thất bại với `transformers` 5.20.2 (không dựng được tokenizer T5 từ `tokenizer.json`; dòng 9 của `s001_models.jsonl`, `returncode: 1`). Đã chuyển lại bằng `convert_envit5.py`: dùng `TransformersConverter` của CTranslate2 với một tokenizer thay thế dựng từ chính `spiece.model` của repo (chỉ cung cấp từ vựng và token đặc biệt); trọng số không đổi. Kiểm nhanh 3 câu mỗi chiều dịch ra đúng nghĩa (chưa chấm điểm). Cảnh báo `tie_word_embeddings` của transformers xuất hiện khi chuyển; chưa điều tra tác động chất lượng.
- **Phép đo bị ngắt giữa chừng**: theo yêu cầu của chủ dự án (tắt máy). `s001_mt_speed.jsonl` dòng 1-13 đo lúc 16:4x; dòng 14-24 và toàn bộ `s001_concurrent.jsonl` đo sau khi mở lại máy (18:2x-19:0x). Đã sửa `bench_mt.py` và `bench_concurrent.py` để bỏ qua cấu hình đã ghi `ok` (không có dòng trùng).
- **`noisy_baseline`**: ASR 0/300 (tải nền lớn nhất 13,63%). MT **5/24**: các dòng **14, 20, 21, 22, 23** (tải nền 17,7-28,3%, đều sau khi mở lại máy; dòng 24 là 12,96%). Concurrent 0/12 (nhưng tải nền 5-14%, xem 5). `baseline_cpu_pct` là CPU hệ thống trên 12 luồng logic, nên 26% tương đương khoảng 3 luồng bận; Claude Code, Avast/AVG, dịch vụ nền vẫn chạy.
- `audio_loop_count` (số lượt qua bộ `test_wavs`, đã tính cả khoảng lặng 0,3 s): Zipformer-vi và PhoWhisper (dùng chung `test_wavs` của Zipformer-vi) 1,164 (10 s) và 3,492 (30 s); Parakeet (chỉ có `0.wav`) 1,293 và 3,878; Moonshine tiny/base 0,418 và 1,253, tức đoạn 10 s là **cắt ngắn** từ âm thanh của nhà phát hành (không lặp), đoạn 30 s lặp hơn một lượt.
- Kiểm bẫy sherpa-onnx: tải được mô hình từ đường dẫn có dấu (`…\_test_Nghĩa_đường_dẫn\…`) với sherpa-onnx 1.13.8 (`s001_unicode_path.json`: `ok: true`). Thư mục thử đã xóa.
- Log-mel numpy cho PhoWhisper (tiến trình đo không import torch vì `import transformers` kéo torch vào `sys.modules`): sai số tuyệt đối tối đa 1,14e-5 so với `WhisperFeatureExtractor` (`s001_logmel_check.json`, ngưỡng 1e-3).

## 2. Môi trường đo

LENOVO 83GS, Windows 11 Home SL 10.0.26300, Core i5-12450HX (8 nhân vật lý, 12 luồng, lai 4P+4E), 2×16 GB DDR5-4800 hai kênh, Python 3.11.9, sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 2.4.6 (`s001_env.jsonl`, dòng 1-2). Cắm sạc, Best performance, Avast/AVG chạy (`av_present: true`). Chỉ số nhân P/E đo bằng `GetSystemCpuSetInformation` khớp bảng của plan (`topology_verified: true`):

| `affinity_set` | Nhân logic | Ghi chú |
|---|---|---|
| `E4` | 8,9,10,11 | 4 nhân E. **Giả lập** bằng `cpu_affinity`, `core_limit_simulated: true` |
| `P4` | 0,2,4,6 | 4 nhân P, một luồng mỗi nhân. **Giả lập** |
| `full` | 0..11 | nguyên máy, `core_limit_simulated: false` |

Số `E4` và `P4` là chặn trên và chặn dưới **mô phỏng**, không thay được phép đo trên máy 4-6 nhân thật (cache, băng thông bộ nhớ, xung khác; máy này lại có hai kênh RAM). "Nạp lạnh" = lần nạp đầu trong tiến trình mới; cache tệp của hệ điều hành không xóa được (cần admin), nên chênh lệch lạnh-ấm nhỏ và **không cho thấy** ảnh hưởng của quét virus.

## 3. Kết quả

### 3.1 Tốc độ nhận dạng (RTF = giải mã / độ dài âm thanh), `s001_asr_speed.jsonl`

Trung vị / p95 của 10 lượt (bỏ 1 lượt làm nóng), âm thanh 10 s; số trong ngoặc là dòng. Chọn các ô đại diện (đủ 60 cấu hình × 2 độ dài ở `s001_report_tables.md`):

| Mô hình | E4, 1 luồng | E4, 2 luồng | P4, 2 luồng | full, 4 luồng |
|---|---|---|---|---|
| zipformer_vi | 0,054 / 0,055 [1] | 0,036 / 0,045 [9] | 0,015 / 0,015 [41] | 0,013 / 0,014 [89] |
| parakeet_tdt_0.6b_v2 | 0,410 / 0,414 [97] | 0,225 / 0,231 [105] | 0,089 / 0,118 [137] | 0,085 / 0,093 [185] |
| moonshine_tiny_en | 0,052 / 0,054 [193] | 0,048 / 0,050 [196] | 0,038 / 0,039 [208] | 0,024 / 0,025 [226] |
| moonshine_base_en | 0,103 / 0,105 [229] | 0,083 / 0,084 [232] | 0,056 / 0,065 [244] | 0,040 / 0,040 [262] |
| phowhisper_small_ct2 (cả câu, cửa sổ 30 s) | 0,956 / 0,976 [265] | 0,515 / 0,534 [268] | 0,225 / 0,254 [280] | 0,164 / 0,172 [298] |

Quan sát:
- RTF < 1 ở **mọi** cấu hình, mọi mô hình. Cấu hình sát 1 nhất: PhoWhisper-small, E4, 1 luồng, 0,956 [265] (p95 0,976).
- `E4` chậm hơn `P4` khoảng 2,6-2,9 lần ở 1 luồng (Zipformer-vi 0,054 [1] so 0,021 [33]; Parakeet 0,410 [97] so 0,139 [129]).
- Trên bộ 4 nhân, 3-4 luồng thường **chậm hơn** 2 luồng (Zipformer-vi E4: 0,036 [9] ở 2 luồng, 0,126 [25] ở 4 luồng; P4: 0,015 [41] so 0,046 [57]; Moonshine tiny P4: 0,038 [208] so 0,092 [214]); trên `full` không bị. Chưa điều tra nguyên nhân (có thể do luồng chính của Python tranh nhân với 4 luồng tính toán trong cùng bộ affinity); đây là quan sát, không phải kết luận.
- Bộ nhớ (peak working set trước lần nạp lại): Zipformer-vi 633-635 MB, Parakeet 1154-1157 MB, Moonshine tiny 495-500 MB, base 728-734 MB, PhoWhisper 531-532 MB; `s001_asr_speed.jsonl` dòng `kind: load` (ví dụ [8], [104], [195], [231], [267]).
- Nạp mô hình (E4/P4/full, 1 luồng): Zipformer-vi lạnh 2,106 s [8] / 1,158 s [40] / 1,169 s [72]; Parakeet 2,906 s [104] / 1,871 s [136] / 1,925 s [168]; nạp ấm cùng cỡ (ví dụ 2,701 s [104]).

Giải mã lại cửa sổ tăng dần (chữ tạm), thời gian một lần giải mã, giây, trung vị / p95 (`kind: incremental`):

| Mô hình | Cấu hình | 1 s | 4 s | 8 s |
|---|---|---|---|---|
| zipformer_vi | E4, 2 luồng | 0,042 / 0,052 [11] | 0,139 / 0,153 [13] | 0,275 / 0,316 [15] |
| zipformer_vi | P4, 2 luồng | 0,020 / 0,021 [43] | 0,058 / 0,059 [45] | 0,113 / 0,115 [47] |
| parakeet | E4, 2 luồng | 0,272 / 0,294 [107] | 0,944 / 0,967 [109] | 1,806 / 1,845 [111] |
| parakeet | P4, 2 luồng | 0,110 / 0,119 [139] | 0,389 / 0,488 [141] | 0,674 / 0,775 [143] |

### 3.2 Tốc độ dịch, `s001_mt_speed.jsonl` (greedy, thời gian dịch một câu)

Trung vị / p95 trên 300 lần dịch (30 câu × 10 lượt); † = dòng `noisy_baseline`.

| Mô hình, chiều | E4, 1 luồng | P4, 1 luồng | full, 1 luồng | E4, 2 luồng | RSS đỉnh MB (1 luồng) |
|---|---|---|---|---|---|
| envit5 vi→en | 0,257 / 0,316 [1] | 0,154 / 0,188 [3] | 0,222 / 0,302 [5] | 0,162 / 0,198 [2] | 511,5 [1] |
| envit5 en→vi | 0,300 / 0,401 [7] | 0,201 / 0,285 [9] | 0,244 / 0,344 [11] | 0,191 / 0,262 [8] | 511,7 [7] |
| OPUS-MT vi→en | 0,099 / 0,139 [13] | 0,069 / 0,114 [15] | 0,103 / 0,157 [17] | 0,068 / 0,114† [14] | 163,5 [13] |
| OPUS-MT en→vi | 0,123 / 0,173 [19] | 0,092 / 0,128† [21] | 0,129 / 0,172† [23] | 0,085 / 0,114† [20] | 162,6 [19] |

Không có đầu ra rỗng hay lỗi dịch ở 24 dòng (`empty_outputs` và `errors` đều 0). Nạp lạnh / ấm envit5 (E4, 1 luồng) 1,01 / 0,88 s [1]; OPUS-MT 0,50 / 0,34 s [13]. Dòng `full` 1 luồng chậm hơn `P4` 1 luồng ở cả hai mô hình (envit5 vi→en 0,222 [5] so 0,154 [3]); `full` cho phép lập lịch lên nhân E.

### 3.3 Chạy đồng thời, `s001_concurrent.jsonl` (60 s; ASR Zipformer-vi và MT envit5 cùng tiến trình)

Luồng ASR giải mã liên tục cửa sổ 1,2,4,6,8 s không nghỉ — **tải nặng hơn thực tế** (pipeline thật chỉ giải mã khi có tiếng nói). Tổng luồng lớn hơn 4 trên `E4`/`P4` là cố ý.

| Bộ nhân | ASR+MT luồng | RTF ASR trung vị / p95 | Dịch một câu trung vị / p95 (s) | CPU tiến trình, p95, % cả bộ nhân | RSS đỉnh MB | Dòng |
|---|---|---|---|---|---|---|
| E4 | 2+1 | 0,062 / 0,081 | 0,412 / 0,577 | 100,0 | 654,4 | [1] |
| E4 | 3+1 | 0,109 / 0,141 | 0,635 / 0,814 | 99,6 | 655,4 | [2] |
| E4 | 3+2 | 0,093 / 0,130 | 7,075 / 8,762 | 99,6 | 655,4 | [3] |
| E4 | 4+2 | 0,142 / 0,179 | 12,373 / 15,448 | 100,8 | 656,0 | [4] |
| P4 | 2+1 | 0,034 / 0,063 | 0,208 / 0,390 | 98,5 | 654,4 | [5] |
| P4 | 3+1 | 0,046 / 0,069 | 0,431 / 0,715 | 93,0 | 655,1 | [6] |
| P4 | 3+2 | 0,079 / 0,116 | 2,948 / 6,579 | 93,8 | 655,3 | [7] |
| P4 | 4+2 | 0,068 / 0,102 | 16,129 / 22,333 | 94,9 | 655,8 | [8] |
| full | 2+1 | 0,030 / 0,042 | 0,260 / 0,392 | 41,5 | 654,6 | [9] |
| full | 3+1 | 0,024 / 0,036 | 0,270 / 0,389 | 66,3 | 655,4 | [10] |
| full | 3+2 | 0,024 / 0,037 | 0,187 / 0,341 | 74,6 | 655,7 | [11] |
| full | 4+2 | 0,022 / 0,037 | 0,229 / 0,613 | 94,8 | 655,6 | [12] |

So với đo riêng lẻ: dịch một câu envit5 E4 1 luồng riêng 0,257-0,300 s (p95 0,316-0,401) [1],[7] lên 0,412 s (p95 0,577) khi chạy chung 2+1 [concurrent 1]. Ở `E4`/`P4` với 2 luồng MT cùng ASR chạy liên tục, thời gian dịch tăng thành hàng giây đến hàng chục giây (số câu dịch được trong 60 s chỉ 4-21, cột "số câu" ở `s001_report_tables.md`): luồng ASR chiếm hầu hết CPU. RTF ASR chạy chung (0,062 ở E4 2+1) cao hơn đo riêng 2 luồng (0,036 [9]) nhưng vẫn rất xa 1; lưu ý hai phép đo dùng mẫu cửa sổ khác nhau (chạy chung dùng cửa sổ 1-8 s, đo riêng dùng 10 s).

## 4. So với Bảng 7.2 tài liệu 02, chỉ ở mức tốc độ

Giả lập (`E4`/`P4`) trên CPU lai, không phải máy 4-6 nhân thật; chưa có tải nền mô tả ở Bảng 3.2 (trình duyệt 5 thẻ, ứng dụng gọi video).

| Chỉ số (tối thiểu / khuyến nghị) | Số đo liên quan | Nhận xét về tốc độ |
|---|---|---|
| RTF ASR < 1 (theo kịp) | Mọi cấu hình < 1; lớn nhất 0,956 (PhoWhisper E4, 1 luồng) [265] | Theo kịp ở mọi cấu hình đã đo |
| Thời gian dịch một câu p95 ≤ 0,5 s / 0,3 s | Đo riêng, 1 luồng: envit5 p95 0,188-0,401 s ([3],[7] là giá trị nhỏ nhất và lớn nhất); ≤ 0,3 s chỉ ở P4 (0,188 [3], 0,285 [9]), còn lại 0,302-0,401 (> 0,3). Chạy chung: ≤ 0,5 s ở `full` 2+1, 3+1, 3+2 [9],[10],[11] (0,392; 0,389; 0,341), 0,613 ở `full` 4+2 [12]; > 0,5 ở E4 2+1 (0,577) [1] và vượt hẳn ở các cấu hình còn lại của E4/P4 | Đạt khi đo riêng (≤ 0,5 s); không đạt ở nhiều cấu hình chạy chung trên 4 nhân với ASR giải mã liên tục |
| Bộ nhớ đỉnh ≤ 2 GB / 3 GB | Chạy chung 654-656 MB [concurrent 1-12]; Parakeet một mình 1157 MB [192] (chưa cộng envit5 ~512 MB riêng lẻ) | Dưới 2 GB ở các phép đo; tổng Parakeet + envit5 + giao diện chưa đo |
| CPU tiến trình p95 ≤ 60% / 40% | `full`: 41,5% đến 94,8% theo cấu hình [9]-[12]; E4/P4 bão hòa 93-101% | Phép đo là tải tối đa liên tục, không phải tải thực; không so trực tiếp với ngưỡng |
| Thời gian chốt câu gốc p95 ≤ 1,5 s / 1 s (chỉ phần giải mã, chưa cộng đuôi im lặng của VAD và vẽ) | Zipformer-vi: giải mã lại 8 s ≤ 0,316 s ở E4 2 luồng [15]. Parakeet: 8 s 1,845 s p95 ở E4 2 luồng [111] (> 1,5), 0,775 s ở P4 2 luồng [143] | Parakeet giải mã lại 8 s riêng đã vượt 1,5 s trên bộ E4 giả lập |
| Khởi động lần đầu ≤ 25 s / 20 s | Nạp mô hình lạnh: Zipformer-vi 1,1-2,3 s, Parakeet 1,7-2,9 s, envit5 0,5-1,1 s | Chỉ phần nạp mô hình; chưa đo khởi động toàn ứng dụng |

Các chỉ số chất lượng (WER, chrF++, COMET), độ trễ tới mắt, chạy liên tục 3 giờ: ngoài phạm vi phiên này.

## 5. Chưa kết luận được

- **Toàn bộ chất lượng** (WER vi/en, chrF++/COMET, tác động của int8, kết quả chuyển đổi envit5 qua tokenizer thay thế): cần dữ liệu thử thật (S-002). Chuyển đổi envit5 mới chỉ kiểm bằng 3 câu mỗi chiều; cảnh báo `tie_word_embeddings` chưa điều tra.
- **Máy 4-6 nhân thật** (máy thử i5-12400 một thanh RAM, i3-1115G4...): `E4`/`P4` chỉ giả lập lập lịch; không mô phỏng cache, băng thông bộ nhớ, kênh đơn.
- **Tải nền Bảng 3.2** (trình duyệt 5 thẻ, ứng dụng gọi video) chưa có; máy đo có tải nền riêng 5-28% (xem 1.3).
- **Chạy pin** (chế độ cân bằng) chưa đo: chỉ cắm sạc.
- **Nạp lạnh thật** (cache tệp trống, quét virus lần đầu): chưa tách được; cần khởi động lại máy hoặc quyền admin.
- Nguyên nhân 3-4 luồng chậm hơn 2 luồng trên bộ 4 nhân; nguyên nhân `full` 1 luồng chậm hơn `P4` 1 luồng (nghi do lập lịch lên nhân E): chưa điều tra.
- Phép đo đồng thời dùng ASR giải mã liên tục: chưa mô phỏng nhịp nói thật (VAD, chữ tạm cách quãng) nên không đo được độ trễ tới bản dịch.
- Văn bản gốc envit5 (OpenRAIL) và Zipformer-vi: chưa có (xem 1.1).

## 6. Đề xuất

- **Sửa tài liệu 02 Bảng 4.2** (đã biết từ plan): trang sherpa-onnx không liệt kê "Moonshine streaming small" và "Parakeet 110M"; đã đo Moonshine v1 tiny và base (không streaming) thay thế, cả hai MIT theo văn bản trong tarball và `LICENSE` hiện hành của `moonshine-ai/moonshine` (mô hình tiếng Anh Tiny/Base).
- **Hỏi VietAI hoặc tìm văn bản OpenRAIL áp dụng cho envit5** và văn bản giấy phép của Zipformer-vi từ tác giả `zzasdf` trước cổng chặng 0 (Bảng 6.1: "mọi giấy phép mặc định phải đối chiếu văn bản gốc"); nếu không có thì Bảng 6.1 yêu cầu chuyển sang phương án thay thế của thành phần đó.
- **S-002**: đo WER (Zipformer-vi, PhoWhisper-small; Parakeet, Moonshine tiny/base) và chrF++/COMET (envit5, OPUS-MT) trên bộ dữ liệu thật, trên cùng cấu hình `E4`/`P4`/`full`; nếu có máy thử thật thì chạy lại `bench_asr.py`/`bench_mt.py` trên đó.
- **Mô phỏng nhịp nói thật** cho phép đo đồng thời (ASR chỉ giải mã khi có tiếng, MT chỉ nhận câu đã chốt) thay cho vòng lặp liên tục; xem thời gian dịch p95 ở `E4`/`P4`.
- **Thử Qwen3-ASR hoặc ứng viên khác**: không đo ở phiên này (ngoài danh sách Việc 2).
- Nên có cấu hình `affinity_set` thứ tư trên máy thật (6 nhân) khi có máy.
