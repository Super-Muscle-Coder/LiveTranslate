# Plan phiên 002 — bench (B-002: `validate_dataset` + `run_replay`)

Mã trong roadmap: B-002 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức; **rà lại sau audit B-001** · Căn cứ: hợp đồng `data_schema` 1.1.0 (mô tả `validate_dataset` sửa 1.1.0: người nói ở cả hai phần là cảnh báo) và `api_contract` 1.1.0; audit E-001 F3 (bench gọi engine bằng `--mode cli`); tài liệu 03 Phần 3 (Bảng 3.2), 4, 5.1-5.2, 5.6; kế hoạch D-1 mục 11 (một người nói, chia theo câu); công cụ thu `scripts/dataset_tools/dt.py` (định dạng manifest và WAV thật của D-1a).

## Bối cảnh và phạm vi

Đợt 2, chạy **song song** với E-005 (engine). B-001 đã dựng khung bench (`bench/main.py`, cấu hình, venv) và `build_pack`. Phiên này thêm hai workflow:

1. **`validate_dataset`** (`bench validate-dataset`): kiểm một thư mục bộ dữ liệu thử; chỉ báo cáo, không sửa.
2. **`run_replay`** (`bench run`, và `read_run_manifest` trong tiến trình): dựng thư mục dữ liệu engine riêng cho mỗi lần chạy, nhập gói bằng `engine import-pack`, ghép các đoạn thành một dòng âm thanh, chạy `engine replay` với `tuning` tường minh (tùy chọn giới hạn nhân), lấy mẫu CPU/RAM tiến trình engine mỗi giây, chép nhật ký phiên, ghi `run_manifest`; lặp `repeat_count` lần.

`engine replay` **chưa có** (thuộc E-006, đợt 3). Phiên này viết `run_replay` theo hợp đồng và kiểm bằng **engine giả** (tiến trình con giả lập đúng giao diện dòng lệnh của hợp đồng). Kiểm với engine thật là phép thử bật tay sau E-006 (Việc 6). Dữ liệu D-1a có thể chưa có khi phiên chạy: mọi test dùng bộ dữ liệu nhỏ do test dựng (âm thanh **tổng hợp bằng mã**: im lặng, sóng sin — không phải giọng nói; không giả làm dữ liệu thật) hoặc `test_wavs` của nhà phát hành.

## Làn và phạm vi ghi

- **Làn:** B-002 · **Làn song song:** E-005 (ghi `engine/workflows/translate_text/**`, `manage_glossary/**`, test của chúng, `engine/requirements*.txt`; không đọc, không sửa).
- **Được ghi** (`allow`, `.plans/lanes/wave2.toml`): `bench/**`. Bạn là chủ `bench/main.py`, `bench/requirements*.txt`, `bench\.venv`.
- **Chỉ đọc:** `engine/` (được **chạy** `engine import-pack` thật trong test có đánh dấu), `scripts/dataset_tools/` (đọc để biết định dạng), `E:\LiveTranslateData\` (nếu đã có D-1a: chỉ đọc, chỉ cho phép thử Việc 6).
- Luật L1-L9 của `.plans/lanes.md`.

## Ràng buộc

- Điều cấm CLAUDE.md mục 6. **Cấm 4 (cứng):** không tạo âm thanh "mô phỏng giọng nói" hay số đo giả để thay dữ liệu thật. Âm thanh tổng hợp chỉ để kiểm mã (độ dài, vị trí, định dạng) và phải đặt tên rõ (`synthetic_*`); engine giả chỉ sống trong `bench/tests/`, không bao giờ được `bench/main.py` chọn ngoài test, và không có kết quả nào của nó ghi vào `results/`.
- Không âm thanh nào vào kho mã hay vào `out_dir`: dòng âm thanh ghép nằm trong thư mục tạm và bị xóa sau mỗi lần chạy (kể cả khi lỗi).
- Quy ước 3: `run_replay` không import `validate_dataset` (tự kiểm phần tối thiểu, xem V và R dưới); `score_run` (B-003) sẽ dùng `read_run_manifest`.
- Quy ước 7, 8: thời gian bằng đồng hồ đơn điệu; giới hạn nhân là **giả lập** và được ghi vào `run_manifest.cpu_core_limit`.
- Gọi engine **luôn** có `--mode cli` (F3).

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2.
2. Skill WCA (`SKILL.md`, `04`, `05` — tác vụ nền: lấy mẫu tài nguyên, `06`, `07`).
3. Hợp đồng 1.1.0: `api_contract.yaml` (`clause_c_bench.validate_dataset`, `run_replay`; `manage_packs.import_pack_cli`, `translate_live.run_file_session` — phía bị gọi; `endpoint_forms.cli`); `data_schema.yaml` (`dataset_*`, `term_reference`, `dataset_issue`, `dataset_report`, `replay_order`, `run_query`, `run_manifest`, `clip_offset`, `resource_sample`, `file_session_request`, `audio_source`, `session_summary`, `session_tuning`, `log_event`, `formats.id`; mô tả `validate_dataset`, `run_replay`; luật "thư mục dữ liệu gốc riêng cho mỗi lần chạy").
4. `.docs/LiveTranslate_03_QuyTrinh.md` Phần 3 (Bảng 3.2), 4, 5.1-5.2, 5.6; `.plans/owner/d001_data_collection.md` mục 11.
5. `scripts/dataset_tools/README.md` mục 6, 8 và `dt.py` (`CLIP_KEYS`, `MANIFEST_KEYS`, cách ghi WAV: PCM 16 bit, 1 kênh, tần số gốc của micro).
6. Mã B-001: `bench/main.py`, `bench/workflows/build_pack/`, NOTES của checkpoint.

## Việc cần làm, theo thứ tự

### Việc 1 — Thư viện và Main

- Thêm vào `bench/requirements.txt` (ghim chính xác, cài theo quy ước 16): `psutil` (lấy mẫu tài nguyên, đặt affinity), `soxr` và `numpy` (ghép và đổi tần số; dùng cùng phiên bản đã ghim ở engine nếu tương thích với torch của bench).
- `bench/main.py`: thêm lệnh con `validate-dataset` và `run`; `bench.toml` `[environment_config]` thêm `engine_executable` (chuỗi lệnh chạy engine, tương đối so với gốc kho, mặc định `engine/.venv/Scripts/python.exe engine/main.py`; Main tách bằng `shlex.split(posix=False)` và luôn chèn `--mode cli`).

### Việc 2 — Quyết định của plan

**Khuôn Routers** như B-001. `validate_cli` có 400/404; `run_cli` có 400/404/422/502; `read_run` có 404 (không 400 → `ValueError`).

| # | Điểm | Quyết định |
|---|---|---|
| V1 | Mã vấn đề | `dataset_issue.code` có tiền tố `E_` (lỗi) hoặc `W_` (cảnh báo). `dataset_report.ok = true` khi không có `E_`. Danh sách mã là hằng trong configs của workflow, ghi vào README |
| V2 | Manifest | `<dataset_dir>\dataset_manifest.json`; không có → 404 (lệnh), còn đọc được mà sai → `E_MANIFEST_SHAPE` (khóa thừa/thiếu, sai kiểu, sai enum `dataset_kind`/`split`), `E_ID_FORMAT` (`dataset_id`, `clip_id`, `speaker_id` theo `formats.id`), `E_DUPLICATE_CLIP_ID`, `E_LANGUAGE_FORMAT` (`^[a-z]{2}$`), `E_CONSENT_MISSING` (`consent_ref` rỗng) |
| V3 | Âm thanh | `audio_file` tương đối, không tuyệt đối, không `..` (`E_AUDIO_PATH`); không tồn tại (`E_AUDIO_MISSING`); không mở được bằng `wave` hoặc không phải PCM 16 bit 1 kênh (`E_AUDIO_FORMAT`; tần số bất kỳ); độ dài thật lệch `duration_ms` quá `duration_tolerance_ms` (configs, 50) → `E_DURATION_MISMATCH` |
| V4 | Đáp án | `expect_silence=true` mà `reference_text` hoặc `reference_translation` khác null → `E_SILENCE_HAS_REFERENCE`; `kind` là `scripted_speech`/`terminology`/`mic_variants`/`natural_speech` và đoạn không im lặng mà `reference_text` null → `E_REFERENCE_MISSING`; `reference_translation` khác null mà `translation_target_lang` null hoặc bằng `language` → `E_TRANSLATION_LANG`; `kind='terminology'` mà `terms` rỗng → `W_NO_TERMS`; `kind='silence_noise'` mà có đoạn `expect_silence=false` → `E_SILENCE_FLAG` |
| V5 | Phần chia | `split` thuộc `selection`/`test`/`none`; một người nói có đoạn ở cả `selection` và `test` → **`W_SPEAKER_IN_BOTH_SPLITS`** (cảnh báo, hợp đồng 1.1.0; bộ D-1a chia theo câu); `kind` cần chia (`scripted_speech`, `terminology`, `mic_variants`) mà có `split='none'` → `W_SPLIT_NONE` |
| V6 | Đếm | `clip_count` = số đoạn; `speaker_count` = số `speaker_id` khác nhau trừ `none` (đoạn nhiễu của công cụ thu) |
| R1 | Kiểm order | Đúng 10 khóa `replay_order`; `label` theo `formats.id`; `repeat_count ≥ 1`; `cpu_core_limit` null hoặc 1..số CPU logic; `tuning` đủ 5 khóa đúng kiểu; mọi `clip_ids` có trong manifest (không → 404 `details` = mã đầu tiên thiếu); `dataset_dir`, `pack_archives[*]` tồn tại (không → 404) |
| R2 | Kiểm dữ liệu tối thiểu | Trước khi chạy: manifest đọc được và đúng hình dạng, mọi đoạn đã chọn có WAV PCM 16 bit 1 kênh đọc được → không thì 422 `ERR_DATASET_INVALID` (`details` = mã vấn đề đầu tiên). Không gọi `validate_dataset` (quy ước 3) |
| R3 | Ghép âm thanh | Đoạn đã chọn (`clip_ids` rỗng = mọi đoạn, giữ thứ tự manifest) đổi về 16 kHz (`soxr`, theo `shared_values.audio_pcm_format`), ghép: `lead_silence_ms` (configs, 1000) số 0, rồi mỗi đoạn tiếp `gap_ms` (configs, 2000 — dài hơn khoảng lặng chốt câu của VAD) số 0. `clip_offsets[i]` = vị trí bắt đầu/kết thúc của đoạn trong dòng ghép (ms, nguyên). Ghi một WAV 16 kHz 1 kênh 16 bit vào thư mục tạm của lần chạy; **xóa** sau lần chạy (cả khi lỗi) |
| R4 | Mỗi lần lặp | `run_id` = `<label>-r<repeat_index>-<yyyymmddThhmmss UTC>` (chữ thường, theo `formats.id`); `data_root` = `<engine_data_root>\<run_id>` (mới, phải chưa tồn tại); nhập từng `pack_archives` bằng `engine --mode cli --data-root <data_root> import-pack --archive_path <zip>`; một lần thất bại → 502 `ERR_ENGINE_FAILED` (`details` = mã lỗi của engine và tên zip); rồi `engine --mode cli --data-root <data_root> replay --input <tệp file_session_request>` với `source = {kind: file, device_name: null, host_api: null, file_path: <WAV ghép>, realtime_factor: 1.0}`, `direction`, `log_text: true` (chế độ đo — bench cần chữ để chấm), `tuning` |
| R5 | Giới hạn nhân | `cpu_core_limit` khác null: ngay sau khi tiến trình engine khởi động, `psutil.Process(pid).cpu_affinity(<N CPU logic đầu tiên>)`; ghi stderr dòng "giả lập N nhân". Danh sách CPU chọn theo thứ tự chỉ số (đơn giản, ghi hạn chế: trên CPU lai P/E không chọn được loại nhân) |
| R6 | Lấy mẫu tài nguyên | Luồng nền, mỗi `sample_interval_ms` (configs, 1000): `resource_sample` = `wall_ms`, `cpu_percent` = `Process.cpu_percent()` **chia số CPU logic của máy** (phần trăm của cả máy, đúng ngưỡng Bảng 7.2), `rss_mb`. Ghi `resource_samples.jsonl` trong thư mục lần chạy. Lần đọc đầu của `cpu_percent` (luôn 0) bị bỏ |
| R7 | Thời hạn | Hết hạn = độ dài dòng ghép × `timeout_factor` (configs, 3) + `timeout_margin_s` (configs, 120) → giết tiến trình, 502. Mã thoát khác 0 → 502 với `details` = `code` trong dòng JSON của engine (nếu đọc được) |
| R8 | Kết quả mỗi lần | `out_dir\<run_id>\`: `run_manifest.json` (đúng 13 khóa), `log_events.jsonl` (chép từ `session_summary.log_path`), `resource_samples.jsonl`. `log_events_path`, `resource_samples_path` ghi **tương đối** so với thư mục lần chạy. `engine_version`: lấy từ `detail` của sự kiện `session_start` trong nhật ký đã chép, dạng `engine_version=<x>` (E-006 sẽ ghi đúng dạng này); không có → chuỗi `"unknown"` và cảnh báo stderr. `started_wall_ms` = lúc khởi động tiến trình replay. `session` = `session_summary` engine trả |
| R9 | Trả về | `list[run_manifest]` theo thứ tự lặp. Lỗi ở lần lặp k → trả lỗi, các lần đã xong vẫn còn trên đĩa (ghi stderr) |
| R10 | `read_run_manifest` | `run_dir\run_manifest.json` không có → 404; có mà sai hình dạng → `ValueError`; trả `run_manifest` |
| R11 | Không có lượt khởi động | Mọi lần lặp đều được ghi. Việc bỏ lượt đầu (tài liệu 03 Bảng 3.2) là quyết định của người chạy (đặt `repeat_count` thừa một và loại khi tổng hợp), ghi vào README |

### Việc 3 — Hai workflow (năm lớp mỗi workflow)

- `validate_dataset`: V1-V6. Không sửa tệp nào của bộ dữ liệu (test khẳng định hash thư mục trước/sau như nhau).
- `run_replay`: R1-R11. Adapters: tiến trình con (khởi động, đặt affinity, chờ có hạn, đọc một dòng JSON), lấy mẫu `psutil`, ghép âm thanh, hệ tệp.

### Việc 4 — Engine giả cho test

`bench/tests/fakes/fake_engine.py`: nhận đúng dòng lệnh `--mode cli --data-root <d> import-pack --archive_path <z>` / `replay --input <f>`; `import-pack` in `pack_import_result` hợp lệ; `replay` đọc WAV ghép, với mỗi khoảng khác 0 ghi vào `<d>\logs\<tệp>.jsonl` các sự kiện `session_start` (`detail` `engine_version=0.0.0-fake`), `speech_start`, `speech_end`, `final_emitted` (`text` = `"synthetic"`), `translate_done`, `session_end` đúng hình dạng `log_event`, ngủ theo thời gian thực có hệ số rút ngắn qua biến môi trường của test, rồi in `session_summary` có `log_path`. Có chế độ lỗi (mã thoát khác 0 kèm `error_body`; treo quá hạn) để kiểm R7. Đây là **dụng cụ test**, ghi rõ trong docstring; không có đầu ra nào của nó được lưu ngoài thư mục tạm của pytest.

### Việc 5 — Test

- `validate_dataset`: từng mã V1-V5 có một bộ dữ liệu tối thiểu gây ra nó (WAV tổng hợp); một bộ dựng theo đúng định dạng `dt.py` (chép khóa từ `CLIP_KEYS`/`MANIFEST_KEYS` trong test, không import `dt.py`) một người nói ở cả hai phần → `ok: true` kèm `W_SPEAKER_IN_BOTH_SPLITS`; thư mục không đổi sau khi kiểm.
- `run_replay` với engine giả: `clip_offsets` khớp vị trí khoảng khác 0 trong WAV ghép (đọc lại WAV trước khi bị xóa bằng móc của test); WAV ghép bị xóa sau lần chạy kể cả khi engine lỗi; mỗi lần lặp một `data_root` mới; `--mode cli` có trong mọi dòng lệnh (khóa F3); `cpu_core_limit` đặt affinity (kiểm bằng `psutil` trong engine giả: nó tự ghi affinity của mình vào nhật ký giả); `cpu_percent` đã chia số CPU; R7 hết hạn và mã thoát lỗi → 502; R8 đường dẫn tương đối, `engine_version` đọc từ nhật ký; R10.
- Có đánh dấu `@pytest.mark.engine`: `engine import-pack` **thật** với gói `vad-silero` của B-001 (`LT_PACKS_DIR`) vào `data_root` của lần chạy → mã thoát 0 (kiểm phần nhập gói của R4 với engine thật).
- Test hợp đồng: khóa `dataset_report`, `replay_order`, `run_manifest`, `clip_offset`, `resource_sample` từ `data_schema.yaml`; nhãn từ `api_contract.yaml`.

### Việc 6 — Phép thử bật tay sau E-006 (không bắt buộc trong phiên)

Viết sẵn test `@pytest.mark.e2e` (bỏ qua mặc định; bật bằng `LT_E2E=1`, `LT_PACKS_DIR`, `LT_MODELS_DIR`): dựng bộ dữ liệu `kind='calibration'` trong thư mục tạm từ ba `test_wavs` của Zipformer (đáp án null), chạy `bench run` thật với gói `vad-silero`, `asr-vi-zipformer`, `mt-envit5`, chiều `vi→en`, `repeat_count=1`, rồi khẳng định nhật ký có 3 `final_emitted`. Trong phiên này nó sẽ bị bỏ qua (chưa có `engine replay`); Orchestrator bật khi audit E-006.

### Việc 7 — Ghi chú bàn giao

README: hai lệnh mới, mã vấn đề, cách bỏ lượt đầu (R11), giới hạn nhân là giả lập. Khối checkpoint ở đầu `services.py` của hai workflow, cập nhật khối của `bench/main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#002`. NOTES: V1-V6, R1-R11, "Cần từ làn khác" (E-006: `engine replay` theo hợp đồng; `session_start.detail` dạng `engine_version=<x>`).

## Điểm dễ sai

- Coi `W_SPEAKER_IN_BOTH_SPLITS` là lỗi → bộ D-1a không bao giờ chạy được.
- Ghi WAV ghép vào `out_dir` hay quên xóa khi lỗi → âm thanh người nói nằm rải rác.
- `cpu_percent` của `psutil` cho tiến trình có thể vượt 100 (nhiều nhân): phải chia số CPU logic.
- Dùng `cpu_affinity` trước khi tiến trình khởi động (Windows không cho) — đặt ngay sau `Popen`.
- Dùng chung một `data_root` cho các lần lặp → gói/nhật ký lần trước ảnh hưởng lần sau.
- Engine giả lọt vào đường chạy thật.

## Dừng và báo khi

- Định dạng thật của `dt.py` mâu thuẫn hợp đồng `dataset_manifest` (khóa khác).
- Cần trường mới trong `replay_order`/`run_manifest`.
- Không cài được `psutil`/`soxr` vào `bench\.venv` cùng torch.

## Tiêu chí hoàn tất

1. `bench\.venv\Scripts\python -m pytest bench\tests -q` (không bật `models`, `e2e`): xanh **3 lần liên tiếp**, dán số thật (gồm cả test B-001).
2. `bench\.venv\Scripts\python bench\main.py validate-dataset --input <tệp>` trên một bộ test, và nếu `E:\LiveTranslateData\datasets\ds-clean` đã có thì chạy trên bộ thật (chỉ đọc) — dán `dataset_report`.
3. Phép cắn: (1) coi `W_SPEAKER_IN_BOTH_SPLITS` là lỗi → đỏ; (2) bỏ `--mode cli` → đỏ; (3) không chia `cpu_percent` cho số CPU → đỏ; (4) dùng chung `data_root` → đỏ; (5) bỏ xóa WAV ghép trong nhánh lỗi → đỏ; (6) `clip_offsets` không tính `lead_silence_ms` → đỏ.
4. `git status --short` chỉ hiện `bench/`; không tệp `.wav` nào trong kho.

## Báo cáo

Kết luận một dòng; kết quả từng việc kèm lệnh và đầu ra; danh sách tệp tạo/sửa/xóa; bảng phép cắn; quyết định ngoài V1-V6, R1-R11; "Cần từ làn khác", "Cần từ Orchestrator"; điều chưa kiểm. Báo cáo là lời khai.
