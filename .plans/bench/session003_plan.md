# Plan phiên 003 — bench (B-003: `score_run` + `summarize_runs`)

Mã trong roadmap: B-003 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức; **bản 1.1 (23/10, rà sau audit B-002: thêm Việc 0b)** · Căn cứ: hợp đồng `data_schema` 1.1.0 và `api_contract` 1.1.0; tài liệu 03 Phần 5 (cách đo), 7.1 (quy tắc chọn), 9 (bảng kết quả); tài liệu 02 Bảng 7.2; plan E-004 R8/R14, E-005 T7, E-006 P4 (ý nghĩa `value_ms`/`count`/`detail` của các sự kiện nhật ký dùng để tính độ trễ); plan B-002 R8 (`run_manifest` và thư mục lần chạy).

## Bối cảnh và phạm vi

Đợt 3, chạy **song song** với E-006 (engine). B-002 đã có `validate_dataset` và `run_replay` (kể cả `read_run_manifest`). Phiên này thêm:

1. **`score_run`** (trong tiến trình, `called_by: summarize_runs`): chấm điểm một lần chạy — WER/CER, chrF++, COMET, thuật ngữ, độ trễ từ mốc nhật ký, độ nhấp nháy, phụ đề tự sinh, tài nguyên. Không ghi gì ra ngoài kết quả trả về.
2. **`summarize_runs`** (`bench summarize`): gom các lần chạy theo cấu hình, so với cấu hình nền bằng bootstrap ghép cặp, ghi báo cáo, đề xuất theo bước 3-5 của quy tắc 7.1.

**Chặng 1 chưa có giao diện**, nên chưa có mốc `ui_rendered`. Ba đại lượng `first_text_ms`, `finalize_ms`, `translation_ms` được tính từ **mốc trong engine** (bảng M dưới) và báo cáo **phải** ghi rõ nguồn mốc ("engine" hoặc "ui"). Khi có `ui_rendered` (B-004) thì dùng mốc giao diện.

## Làn và phạm vi ghi

- **Làn:** B-003 · **Làn song song:** E-006 (ghi `engine/workflows/translate_live/**`, `publish_subtitles/**`, `engine/main.py`…; không đọc, không sửa).
- **Được ghi** (`.plans/lanes/wave3.toml`): `bench/**`. Chủ `bench/main.py`, `bench/requirements*.txt`, venv của bench.
- **Ngoài kho:** được tải mô hình COMET `Unbabel/wmt22-comet-da` (Hugging Face, ghi commit đã tải) và bộ tách từ nó kéo theo (`xlm-roberta-large`, Hugging Face) vào `E:\LiveTranslate_models\comet\` — đây là nguồn plan nêu (tài liệu 02 Bảng 5.3). Không tải gì khác.
- **Chỉ đọc:** `engine/`, `E:\LiveTranslateData\` (nếu có).

## Ràng buộc

- Điều cấm CLAUDE.md mục 6. **Cấm 4:** thư mục lần chạy dùng trong test là **dụng cụ test do mã dựng** (nhật ký nhỏ có số biết trước để kiểm công thức), đặt tên `synthetic_run_*`, chỉ trong thư mục tạm của pytest; không bao giờ ghi vào `results/` và không được trình bày như số đo.
- Quy ước 3: `score_run` đọc `run_manifest` **chỉ** qua `read_run_manifest` của `run_replay` (callable do bench Main trao), đọc tệp nhật ký theo đường dẫn trong `run_manifest` (tài liệu 04 Phần 5 số 6).
- Tính lại được: mọi điểm theo đoạn nằm trong `clip_scores` (đủ để bootstrap lại); bootstrap có `seed` cố định trong configs.
- Chuẩn hóa chữ áp **như nhau** cho mọi cấu hình (tài liệu 03 mục 5.3).

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2.
2. Skill WCA (`SKILL.md`, `04`, `06`, `07`).
3. Hợp đồng 1.1.0: `clause_c_bench.score_run`, `summarize_runs`, `run_replay.read_run`; kiểu `score_query`, `summary_order`, `run_score`, `clip_score`, `latency_stats`, `percentile_pair`, `resource_stats`, `findings_report`, `suggestion`, `run_manifest`, `clip_offset`, `resource_sample`, `dataset_manifest`, `dataset_clip`, `term_reference`, `log_event`, `log_event_names`.
4. `.docs/LiveTranslate_03_QuyTrinh.md` Phần 5, 7, 9; `.docs/LiveTranslate_02_KyThuat.md` Bảng 7.2.
5. NOTES trong khối checkpoint của `engine/workflows/recognize_speech`, `translate_text`, và plan `.plans/engine/session006_plan.md` P4 (ý nghĩa sự kiện). Mã B-002 trong `bench/`.

## Việc cần làm, theo thứ tự

### Việc 0b — Các sửa nhỏ từ audit B-002 (làm trước, 23/10 chiều)

Audit B-002 (`.reviews/audits/bench/audit_bench_session002.md`) đạt, kèm bốn việc giao phiên này. Bạn được sửa mã và test của `run_replay`, `build_pack`, README trong `bench/` cho riêng bốn việc này (đây là ngoại lệ của điều cấm 11: **đặc tả đổi**, test cũ khóa đặc tả cũ).

1. **`cpu_percent` theo máy được giả lập.** R6 của B-002 chia CPU của cây tiến trình engine cho số CPU logic của máy. Khi `cpu_core_limit = N` thì tiến trình chỉ chạy được trên N nhân, nên con số đó thấp hơn thật (N = 2 trên máy 12 luồng: chạy kín hai nhân chỉ hiện ~17% thay vì 100%) và so với ngưỡng Bảng 7.2 ("Tổng CPU ứng dụng dùng, p95": 60% / 40% của **máy mục tiêu**) sẽ cho kết luận quá lạc quan. Sửa: chia cho `cpu_core_limit` khi khác null, ngược lại cho số CPU logic. `resource_sample.cpu_percent` từ nay nghĩa là "phần trăm của máy (thật hoặc giả lập) mà tiến trình engine dùng". Test đơn vị bằng đối tượng `psutil` giả (không cần nhiều nhân): có giới hạn 2 và cây tiến trình dùng 200% → 100; không giới hạn trên máy 12 luồng và dùng 200% → ~16,7. Cập nhật docstring `ResourceSampler`, `README_dev.md`, NOTES trong khối checkpoint (ghi "R6 sửa theo audit B-002"). `score_run` M3 (`cpu_p95_percent`) giữ nguyên công thức; báo cáo `summarize_runs` ghi dưới bảng CPU: "phần trăm của máy giả lập `cpu_core_limit` nhân" hay "phần trăm của máy đo" tùy `run_manifest`.
2. **Biến môi trường `LT_*`.** `LT_PACKS_DIR` đang có hai nghĩa: ở bench (`tests/models`) là thư mục gói **đã cài** (`<data-root>\packs`), ở engine (`translate_text`, test mô hình thật) là thư mục chứa các **zip**. Bench đã tách riêng `LT_PACK_ARCHIVES_DIR` cho zip, nhưng docstring đầu `bench/tests/engine/test_engine_run_replay.py` vẫn ghi `LT_PACKS_DIR`. Sửa docstring, và thêm vào `README_dev.md` một bảng ngắn: mỗi biến `LT_*` mà test bench đọc (`LT_PACKS_DIR`, `LT_PACK_ARCHIVES_DIR`, `LT_MODELS_DIR`, `LT_E2E`), nghĩa, test nào dùng. Không đổi tên biến nào.
3. **`build_pack` kiểm tệp từ vựng.** Gói `ct2_seq2seq` cần một tệp từ vựng thì CTranslate2 mới nạp được (`shared_vocabulary.*`, hoặc đủ cặp `source_vocabulary.*` và `target_vocabulary.*`), nhưng `required_files` của hợp đồng không liệt kê (E-005 phát hiện, Orchestrator xác nhận bằng gói `mt-envit5`: có `shared_vocabulary.json`, hợp đồng không đòi). Hợp đồng **không đổi**; `build_pack` thêm một kiểm: gói `ct2_seq2seq` sau chuyển đổi/chép nguồn mà không có tệp từ vựng nào đủ điều kiện trên → 400 `ERR_VALIDATION` (nhãn đã có của `build_cli`; không thêm mã), `details` nêu thiếu từ vựng, không tạo zip. Tên mẫu tệp từ vựng là cấu hình của `build_pack` (đã có `extra_patterns`, dùng lại nó). Test: nguồn thiếu từ vựng → 400 và không có zip; nguồn có `shared_vocabulary.json` → vẫn dựng; nguồn chỉ có `source_vocabulary.json` mà thiếu `target_vocabulary.json` → 400.
4. **Khoảng lặng cuối dòng ghép** (phép cắn sống sót ở audit): thêm test khẳng định dòng ghép kết thúc bằng đúng `gap_ms` im lặng sau đoạn cuối, và `audio_duration_ms` của phiên engine giả bằng `lead + Σ(đoạn + gap)`.

### Việc 1 — Thư viện

Thêm và ghim `jiwer`, `sacrebleu`, `unbabel-comet` (theo quy ước 16). Nếu `unbabel-comet` xung đột với `torch`/`transformers` đã ghim cho chuyển đổi ở B-001: **không** đổi ghim của B-001; tạo venv riêng `bench\comet\.venv` (khớp mẫu `**/.venv/` của `.gitignore`; chỉ `unbabel-comet` và phụ thuộc, `bench/comet/requirements.txt` ghim chính xác) và gọi COMET qua tiến trình con (tệp JSON vào/ra). Ghi lựa chọn vào NOTES. Tải `Unbabel/wmt22-comet-da` một lần về `E:\LiveTranslate_models\comet\`, ghi commit, đặt đường dẫn trong `bench.toml` (`environment_config`, khóa `comet_model_dir`). COMET chạy **chỉ CPU**.

### Việc 2 — Quyết định của plan

**Khuôn Routers** như B-001/B-002. `score_in_process` có 404/422 (không 400 → `ValueError`); `summarize_cli` có 400/404/422.

| # | Điểm | Quyết định |
|---|---|---|
| S1 | Gán câu vào đoạn | Câu chốt (`final_emitted`, `stream_ms` = `end_stream_ms`) thuộc đoạn `i` khi `start_i ≤ stream_ms ≤ end_i + gap_assign_ms` (configs, bằng nửa `gap_ms` của B-002); không thuộc đoạn nào → đếm vào `unassigned_segments` của báo cáo. Giả thuyết nhận dạng của đoạn = nối chữ các câu chốt của đoạn theo `segment_id`, cách nhau một khoảng trắng; bản dịch của đoạn = nối `text` của `translate_done` cùng `segment_id` |
| S2 | Cần chữ | Lần chạy không có chữ trong nhật ký (`text` null — không bật `log_text`) → 422 `ERR_DATASET_INVALID` với `details` "run has no text (log_text was off)" |
| S3 | Chuẩn hóa chữ (WER/CER) | NFC → viết thường → thống nhất vị trí dấu thanh tiếng Việt về **kiểu mới** (`hòa`→`hoà`, `thủy`→`thuỷ`, áp cho `oa`, `oe`, `uy`; bảng trong configs) → số: chuỗi chữ số đứng riêng được đọc thành chữ theo ngôn ngữ của đoạn (số nguyên 0-999 999; bảng chữ số và quy tắc đọc là **dữ liệu** trong `workflows/score_run/number_words/<mã ngôn ngữ>.toml`; tiếng Việt thống nhất `ngàn`→`nghìn`, `lẻ`→`linh`, `nhăm`→`lăm`; ngôn ngữ không có tệp thì giữ nguyên chữ số) → bỏ dấu câu (mọi ký tự Unicode loại `P*`, trừ dấu nháy trong từ tiếng Anh như `don't`) → gộp khoảng trắng. Đơn vị: từ tách theo khoảng trắng (tiếng Việt: mỗi tiếng một đơn vị); CER theo ký tự không kể khoảng trắng. Tổng lỗi chia tổng từ của cả bộ, không trung bình câu |
| S4 | chrF++, COMET | Trên **bản dịch của chuỗi xử lý** (ASR → MT) so với `reference_translation`; đoạn không có `reference_translation` → `null`. chrF++: `sacrebleu` `CHRF(word_order=2)`, điểm câu cho `clip_scores`, điểm cả bộ tính corpus-level ở báo cáo. COMET: `wmt22-comet-da`, `src` = `reference_text`, `mt` = bản dịch, `ref` = `reference_translation`, điểm đoạn. Ghi rõ trong báo cáo: điểm dịch trên chữ đúng (cô lập lỗi nhận dạng) là việc của S-002, không phải của `score_run` |
| S5 | Thuật ngữ | Mỗi `term_reference` của đoạn: đúng khi bản dịch (NFC, `casefold`) chứa một trong `acceptable_translations` (NFC, `casefold`); `terms_total`, `terms_correct` |
| S6 | Phụ đề tự sinh | `subtitles_generated` = số `segment_id` khác nhau có `partial_emitted` hoặc `final_emitted` chữ khác rỗng trong khoảng của đoạn. Đoạn `expect_silence=true` mà > 0 là lỗi ở báo cáo |
| M1 | Độ trễ (mốc engine, chặng 1) | `first_text_ms` = `partial_emitted.value_ms` của sự kiện có `count == 1` (lần cập nhật đầu của mỗi câu); `finalize_ms` = `final_emitted.value_ms`; `translation_ms` = `mono_ms(message_sent kind translation của câu) − mono_ms(final_emitted của câu) + final_emitted.value_ms`; `translate_only_ms` = `translate_done.value_ms`; `asr_rtf_median` = trung vị của `decode_ms` (đọc từ `final_emitted.detail` dạng `decode_ms=<x>`) chia `speech_end.value_ms` của cùng câu (khớp `stream_ms`). Có sự kiện `ui_rendered` → ba đại lượng đầu dùng mốc giao diện (B-004 định nghĩa; phiên này chỉ phát hiện và báo "chưa hỗ trợ" bằng `ValueError` nếu gặp) |
| M2 | Phân vị | `median` theo thống kê thường; `p95` theo **thứ hạng gần nhất** (`ceil(0.95·n)`-th nhỏ nhất, như `scripts/survey/survey_common.stats`); `sample_count` = n. n = 0 → `median`, `p95` = 0 và `sample_count` = 0, báo cáo ghi "không có mẫu" |
| M3 | Tài nguyên | `cpu_p95_percent` (thứ hạng gần nhất trên `resource_samples`), `rss_peak_mb` (lớn nhất), `rss_last_mb` (mẫu cuối) |
| M4 | Nhấp nháy | Với mỗi câu: dãy chữ tạm theo `count` rồi chữ chốt; giữa hai lần hiện liên tiếp, số từ của lần trước **không** còn là tiền tố từ của lần sau = số từ bị xóa/sửa. `flicker_ratio` = tổng số từ bị xóa/sửa / tổng số từ câu chốt (cả lần chạy). `mean_revisions_per_segment` = trung bình (trên các câu có chữ tạm) số lần chuyển có ít nhất một từ bị xóa/sửa |
| M5 | Khác | `placeholders_broken` = tổng `count` của `placeholder_broken`; `chunks_dropped` = `run_manifest.session.chunks_dropped`; `reading_speed_over_limit_ratio` = tỷ lệ câu chốt có `số ký tự / (end − start) giây` vượt giới hạn theo ngôn ngữ (configs: `vi` 17, `en` 20 — tài liệu 03 mục 5.5; ngôn ngữ không có giới hạn thì không tính), `null` khi không có câu nào tính được |
| M6 | Lỗi | `run_dir` không có (qua `read_run_manifest` 404) hoặc `dataset_dir` không có manifest → 404; `run_manifest.dataset_id` khác manifest, hoặc `clip_offsets` có mã không có trong manifest → 422 |
| Y1 | Nhóm cấu hình | `summarize_runs` đọc từng lần chạy, nhóm theo `label`. Mọi lần chạy phải cùng `dataset_id` với `dataset_dir` → khác thì 422 |
| Y2 | Gộp lặp lại | Mỗi đại lượng độ trễ: p95 trong từng lần chạy, rồi trung vị của các lần (tài liệu 03 Bảng 3.2). WER/CER: tổng lỗi/tổng từ mỗi lần, trung vị các lần. chrF++ corpus, COMET trung bình, tỷ lệ thuật ngữ: mỗi lần, trung vị các lần |
| Y3 | So với nền | `baseline_run_dirs` rỗng → không so sánh (`comparison_count` = 0). Có: mỗi `label` khác nền so với nhóm nền trên **các đoạn chung** (theo `clip_id`); bootstrap ghép cặp `bootstrap_rounds` vòng (< 1000 → 400), lấy mẫu lại đoạn **trong từng `speaker_id`** giữ số đoạn của mỗi người nói, `seed` cố định (configs); mỗi vòng tính lại WER (gộp), CER, chrF++ (corpus), COMET (trung bình), tỷ lệ thuật ngữ cho cả hai bên, lấy hiệu (cấu hình − nền); khoảng tin cậy 95% = phân vị 2,5 và 97,5. Khác thật khi khoảng không chứa 0 |
| Y4 | Đề xuất | Khâu so sánh xác định từ `session_start.detail` của nhật ký (`asr=`, `mt=`, `asr_threads=`, `mt_threads=`, `partials=`): khác gói nhận dạng → `stage='asr'`, chỉ số chính WER; khác gói dịch → `'mt'`, chỉ số chính COMET; chỉ khác tuning → `'tuning'`, chỉ số chính `finalize_ms` p95. Bước 3: khoảng tin cậy chỉ số chính không chứa 0 → chọn bên tốt hơn (`rule_step=3`). Bước 4: chứa 0 → bên có độ trễ chính thấp hơn (`asr`: `finalize_ms` p95; `mt`: `translate_only_ms` p95; tuning: `translation_ms` p95), `rule_step=4`. Bước 5: vẫn hòa (chênh dưới `tie_ms`, configs 20) → `rss_peak_mb` thấp hơn, `rule_step=5`. **Không bao giờ** đề xuất bước 1-2 (giấy phép, ngưỡng): báo cáo liệt kê ngưỡng Bảng 7.2 bị vượt để người quyết định. `evidence` = câu ngắn có số và khoảng tin cậy |
| Y5 | Báo cáo | `output_dir\findings_<yyyymmddThhmmss>.md` (tiếng Việt, thuật ngữ tiếng Anh): bảng theo cột Bảng 9.1 tài liệu 03 cho từng nhóm (chất lượng có khoảng tin cậy khi có nền, độ trễ trung vị/p95, CPU p95, RAM đỉnh), bảng so sánh, đề xuất, và **dòng cảnh báo bắt buộc** ở đầu: số người nói (ghi "một người nói" khi = 1), có giả lập nhân hay không (`cpu_core_limit`), nguồn mốc độ trễ ("engine" ở chặng 1), "ngọng/cà lăm là mô phỏng" khi `dataset_id` là bộ thử khó. Không ghi gì vào `results/` trừ khi người chạy đặt `output_dir` ở đó |

### Việc 3 — Hai workflow (năm lớp mỗi workflow)

- `score_run`: S1-S6, M1-M6. Adapters: đọc JSONL, chấm COMET (trong tiến trình hoặc tiến trình con theo Việc 1), `sacrebleu`, `jiwer`. Entities: hàm thuần chuẩn hóa (S3), gán câu (S1), nhấp nháy (M4), phân vị (M2).
- `summarize_runs`: Y1-Y5; gọi `score_run` qua Router của nó (callable do Main trao).
- `bench/main.py`: lệnh con `summarize` (đầu vào `--input`).

### Việc 4 — Test

Dụng cụ: hàm dựng thư mục `synthetic_run_*` trong thư mục tạm (manifest bộ dữ liệu 4-6 đoạn, `run_manifest`, nhật ký với số biết trước, `resource_samples`). Bắt buộc:

- S3: `"Hòa bình"` = `"hoà bình"`; `"Thủy"` = `"thuỷ"`; `"2026"` (vi) = `"hai nghìn không trăm hai mươi sáu"`, `"ngàn"`→`"nghìn"`, `"lẻ"`→`"linh"`; tiếng Anh `"21"` = `"twenty one"`; dấu câu bị bỏ, `don't` giữ; WER tổng = tổng lỗi/tổng từ (một câu dài sai nhiều không bị "trung bình hóa").
- S1 gán đúng đoạn kể cả câu rơi vào khoảng lặng sau đoạn; S2 → 422; S5; S6 (đoạn im lặng có phụ đề).
- M1 từng công thức với số biết trước (kể cả `translation_ms` qua `mono_ms`); M2 với n = 1, 19, 20, 21; M4 với dãy chữ tạm biết trước (ví dụ `["tôi", "tôi đi", "tôi đến"]` + chốt `"tôi đến trường"` → số từ sửa = 1); M5; M6.
- Y3: hai cấu hình giống hệt → khoảng tin cậy chứa 0 và tâm 0; cấu hình tốt hơn rõ → khoảng không chứa 0; giữ số đoạn theo người nói; cùng `seed` → cùng kết quả. Y4: ba loại khâu và ba bước. Y5: dòng cảnh báo có mặt.
- COMET: test đơn vị với bộ chấm giả; một test `@pytest.mark.models` (bỏ qua mặc định, bật bằng `LT_COMET_DIR`) chấm 3 câu tiếng Anh/Việt do agent viết, điểm trong [0, 1] và câu giống tham chiếu cao hơn câu sai nghĩa.
- Test hợp đồng: khóa `run_score`, `clip_score`, `latency_stats`, `percentile_pair`, `resource_stats`, `findings_report`, `suggestion`, `summary_order`, `score_query` từ `data_schema.yaml`; nhãn từ `api_contract.yaml`.

### Việc 5 — Phép thử bật tay (sau khi E-006 và D-1a có)

Viết sẵn hướng dẫn trong README (không chạy trong phiên nếu chưa có): `bench run` trên `ds-clean` phần `selection` với bốn gói, `repeat_count=4` (bỏ lần đầu), rồi `bench summarize`. Đây là việc Orchestrator/chủ dự án chạy khi chuẩn bị O-3.

### Việc 6 — Ghi chú bàn giao

README: lệnh `summarize`, ý nghĩa từng đại lượng và nguồn mốc, cách đọc báo cáo. Khối checkpoint ở đầu `services.py` của hai workflow, cập nhật khối `bench/main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#003`. NOTES: S1-S6, M1-M6, Y1-Y5, commit COMET đã tải, venv COMET (nếu tách).

## Điểm dễ sai

- WER trung bình theo câu thay vì tổng lỗi/tổng từ.
- p95 bằng nội suy (`numpy.percentile` mặc định) thay vì thứ hạng gần nhất → lệch với khảo sát.
- Bootstrap không ghép cặp (lấy mẫu riêng hai bên) hoặc không giữ tỷ lệ người nói.
- Chấm chrF++/COMET trên chữ đúng ở `score_run` (sai vai, đó là S-002).
- Gọi mốc engine là "độ trễ tới màn hình" trong báo cáo.
- COMET dùng GPU nếu có (phải ép CPU).

## Dừng và báo khi

- `unbabel-comet` không cài được cả trong venv riêng.
- Nhật ký E-006 (nếu đã có khi bạn đọc) không có `message_sent` hoặc `decode_ms` đúng như M1 mô tả.
- Cần trường mới trong kiểu kết quả.

## Tiêu chí hoàn tất

1. `bench\.venv\Scripts\python -m pytest bench\tests -q` (không `models`, `e2e`): xanh **3 lần liên tiếp** (gồm test B-001, B-002).
2. `bench summarize` trên ba thư mục `synthetic_run_*` (hai cấu hình, một nền) chạy được, dán `findings_report` và 30 dòng đầu báo cáo (ghi rõ đây là dữ liệu test).
3. Test COMET có mô hình thật xanh (nếu đã tải), dán điểm 3 câu.
4. Phép cắn: (1) WER trung bình theo câu → đỏ; (2) p95 nội suy → đỏ; (3) bootstrap không ghép cặp → test "hai cấu hình giống hệt" đỏ; (4) bỏ thống nhất vị trí dấu thanh → đỏ; (5) bỏ dòng cảnh báo "một người nói" → đỏ; (6) `translation_ms` thiếu `+ final_emitted.value_ms` → đỏ; (7) `cpu_percent` chia lại cho số CPU logic dù có `cpu_core_limit` → đỏ; (8) bỏ kiểm tệp từ vựng của `build_pack` → đỏ; (9) bỏ khoảng lặng sau đoạn cuối → đỏ.
5. `git status --short` chỉ hiện `bench/`.

## Báo cáo

Kết luận một dòng; kết quả từng việc kèm lệnh và đầu ra; danh sách tệp (trong và ngoài kho, kể cả mô hình COMET đã tải và commit); bảng phép cắn; quyết định ngoài S/M/Y; "Cần từ Orchestrator"; điều chưa kiểm. Báo cáo là lời khai.
