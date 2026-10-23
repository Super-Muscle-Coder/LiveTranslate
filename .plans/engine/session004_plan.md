# Plan phiên 004 — engine (E-004: `recognize_speech`)

Mã trong roadmap: E-004 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: hợp đồng `data_schema` **1.1.0** và `api_contract` **1.1.0** (approved; thay đổi mở rộng 23/10: `shared_values.pack_file_layouts`, kiểu `recognition_failure`, điểm `translate_live.on_recognition_failure`); tài liệu 02 mục 3.3, 4.2-4.5, Bảng 4.9; tài liệu 03 mục 5.1-5.2, 5.5; audit S-001b (R1-R6); audit E-003 (`capture_audio` gọi đầu nhận khối từ luồng nền của nó); **phép thử của Orchestrator 23/10 với sherpa-onnx 1.13.8** (mục "Sự thật đã kiểm" dưới đây).

## Bối cảnh và phạm vi

Đã có: `prepare_runtime` (nhật ký), `manage_packs` (gói, `pack_runtime_info`), `capture_audio` (khối 30 ms qua đầu nhận khối). Phiên này dựng workflow **`recognize_speech`**: nhận khối âm thanh, lọc tiếng nói (Silero VAD trong sherpa-onnx), mở/đóng đoạn nói, chữ tạm bằng chạy lại mô hình trên đoạn đang nói, chốt câu, cắt cưỡng bức câu quá dài, dấu câu và chữ hoa theo quy tắc của gói, đẩy chữ tạm/câu chốt/lỗi cho `translate_live` qua ba đầu nhận do bên ráp nối trao.

Không có `translate_live` (E-006) và chưa ráp ở Main (chưa có nơi gọi): workflow chỉ được dùng trong test. Phiên chạy **song song** với B-001 (layer bench).

### Sự thật đã kiểm (Orchestrator, 23/10, Linux, Python 3.11, sherpa-onnx 1.13.8, numpy 1.26.4)

1. `import sherpa_onnx` chạy với numpy 1.26.4 (ghim hiện có của engine) — vẫn phải kiểm lại trên Windows.
2. `OfflineRecognizer.from_transducer(...)` **mặc định `model_type='transducer'`**: với Parakeet (NeMo) lỗi `'vocab_size' does not exist in the metadata` và **tiến trình bị hủy ở C++** (không phải ngoại lệ Python, không bắt được). Truyền **`model_type=""` tường minh** thì sherpa-onnx tự nhận đúng cả Zipformer-vi lẫn Parakeet, theo mọi thứ tự nạp trong cùng tiến trình. Đây là lý do hợp đồng 1.1.0 không khai kiểu mô hình trong gói.
3. Thiếu tệp mô hình → `RuntimeError` bắt được (`Load model ... failed. File doesn't exist`).
4. Bố cục tên chuẩn (`encoder.onnx`, `decoder.onnx`, `joiner.onnx`, `tokens.txt`, đổi tên từ tệp nhà phát hành) nạp và nhận dạng đúng.
5. Kết quả trên `test_wavs` của nhà phát hành (16 kHz, 1 kênh, 16 bit), greedy, 2 luồng: Zipformer `0.wav` → `'RỒI CŨNG HỖ TRỢ CHO LÂU LÂU CŨNG CHO GẠO CHO NÀY KIA'`; `1.wav` → `'NHỮNG NƠI ĐÃ KHỐNG CHẾ ĐƯỢC CĂN BỆNH'`; `2.wav` → `'ÂM LƯỢNG TIVI GIẢM'` (chữ hoa toàn bộ, không dấu câu). Parakeet `0.wav` → `"Well, I don't wish to see it any more, observed Phebe, turning away her eyes. It is certainly very like the old portrait."`.
6. `VoiceActivityDetector` (Silero, `window_size` 512 mẫu) nhận khối 480 mẫu bình thường (tự đệm). Với `min_silence_duration=0.45`, `min_speech_duration=0.25`: `is_speech_detected()` bật khoảng 0,3 s sau khi bắt đầu nói; đoạn hoàn tất (`front`) xuất hiện khoảng 0,43 s sau điểm dứt; `front.start` + `len(front.samples)` là điểm dứt (đầu khoảng lặng); `current_segment` cho đoạn đang nói. **`max_speech_duration` không cắt cứng** (đặt 2,0 s mà đoạn 3,5 s vẫn ra một đoạn) → cắt cưỡng bức phải do workflow tự làm.

## Làn và phạm vi ghi

- **Làn:** E-004 · **Làn song song:** B-001 (ghi `bench/**`; không đọc, không sửa).
- **Được ghi** (`allow`, chép từ `.plans/lanes/wave1.toml`): `engine/workflows/recognize_speech/**`, `engine/tests/recognize_speech/**`, `engine/tests/contract/test_recognize_speech*.py`, `engine/requirements.txt`, `engine/requirements-dev.txt`, `engine/configs/shared_values.toml`.
- **Tệp dùng chung mà làn này là chủ:** `engine/requirements*.txt` và `pip` vào `engine\.venv`; `engine/configs/shared_values.toml` (cập nhật theo hợp đồng 1.1.0, Việc 1).
- **Chỉ đọc:** mọi phần khác của `engine/` (kể cả `main.py` — Main **không** ráp `recognize_speech` ở phiên này), `bench/`, `scripts/`.
- **Ngoài kho, chỉ đọc:** `E:\LiveTranslate_models\` (mô hình gốc và `test_wavs` cho test có mô hình thật).
- Luật L1-L9 của `.plans/lanes.md` mục 2. Ba luật dễ vi phạm: pytest chỉ trên thư mục test của làn (L2) — **riêng** `tests/contract/test_contract_config.py` được chạy vì bạn sửa `shared_values.toml`; `pip` chỉ cho thư viện của plan này (L3); không dọn cả kho (L4).

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 áp dụng đủ (không bịa trường/mã lỗi; không sửa test cũ cho qua; không `git`; không GPU/`torch`; không tải gì từ mạng ngoài `pip` thư viện của plan).
- **Quy ước 5:** không ghi cứng ngôn ngữ, tên mô hình, tên tệp nhà phát hành. Tên tệp mô hình lấy từ `pack_file_layouts` (cấu hình trao vào), quy tắc dấu câu chạy theo `needs_punctuation` của gói, ngôn ngữ theo `recognition_begin.language`.
- **Quy ước 6:** không ghi âm thanh ra đĩa; trường `text` của nhật ký là `null` trừ khi `log_text` của lần nhận dạng là `true`.
- **Quy ước 7:** độ trễ đo bằng `time.monotonic`/`perf_counter`.
- Quy ước 3: không import `capture_audio`, `manage_packs`, `prepare_runtime`. Nhận `event_log` từ bên ráp nối; nhận `pack_runtime_info` như dữ liệu.
- Ranh giới: `audio_pcm_format` (16000 Hz, 1 kênh, int16_le, 30 ms) và `pack_file_layouts` lấy từ cấu hình truyền vào constructor; test dựng cấu hình bằng cách đọc `engine/configs/shared_values.toml`.
- **Không bao giờ** gọi `from_transducer` mà thiếu `model_type=""` (Sự thật 2); có test khóa (adapter giả ghi lại đối số).

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2, `.plans/ownership.md`.
2. Skill `.claude/skills/wca-implementation/` — `SKILL.md`, `04-implement.md`, `05-edge-cases.md` (tác vụ nền), `06-self-check.md`, `07-checkpoint-protocol.md`.
3. Hợp đồng 1.1.0: `api_contract.yaml` (`recognize_speech`, `translate_live.on_partial_segment`, `on_final_segment`, **`on_recognition_failure`**, `capture_audio`); `data_schema.yaml` (`recognition_begin`, `recognition_end`, `audio_chunk`, `partial_segment`, `final_segment`, **`recognition_failure`**, `pack_runtime_info`, `session_tuning`, `commit_mode`, `engine_type`, `log_event`, `shared_values` gồm **`pack_file_layouts`**, `log_event_names.vad/asr/commit`, `mandatory_rules`).
4. `.docs/LiveTranslate_02_KyThuat.md` mục 3.3, 4.2-4.5, Bảng 4.9; `.docs/LiveTranslate_03_QuyTrinh.md` mục 5.1-5.2, 5.5.
5. Mã mẫu **chỉ đọc**: `engine/workflows/capture_audio/` (khuôn Router có đầu nhận, luồng nền, `stop`/`join`, test với đồng hồ và backend giả), `engine/workflows/manage_packs/entities.py` (hình dạng `pack_runtime_info` engine tạo ra), `engine/tests/contract/contract_types.py`.
6. `scripts/survey/bench_asr.py` (cách S-001 gọi sherpa-onnx — lưu ý S-001 truyền `model_type` theo từng mô hình; ở đây phải dùng `""`).

## Việc cần làm, theo thứ tự

### Việc 1 — Thư viện, `shared_values.toml`

- Cài `sherpa-onnx==1.13.8` (kéo theo `sherpa-onnx-core==1.13.8`) vào `engine\.venv` theo quy ước 16, ghim vào `requirements.txt` (giữ ba ghim cũ). Kiểm `import sherpa_onnx, numpy` với `numpy==1.26.4`; nếu lỗi ABI thì nâng numpy lên bản nhỏ nhất chạy được với **cả** sherpa-onnx, sounddevice, soxr, chạy lại test `capture_audio` + `inspect_audio_input` (ngoại lệ có chủ đích của L2, vì đổi thư viện dùng chung) và ghi lý do. `pip freeze` không có `torch`.
- `engine/configs/shared_values.toml`: thêm đúng mục mới của hợp đồng 1.1.0, nguyên văn giá trị, đổi dòng chú thích đầu thành "(1.1.0)":

```toml
[pack_file_layouts.silero_vad]
required_files = ["silero_vad.onnx"]

[pack_file_layouts.sherpa_offline_transducer]
required_files = ["encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt"]

[pack_file_layouts.sherpa_streaming]
required_files = ["encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt"]

[pack_file_layouts.ct2_seq2seq]
required_files = ["model.bin", "config.json", "source.spm", "target.spm", "ct2_options.json"]
```

- Kiểm: `engine\.venv\Scripts\python -m pytest engine\tests\contract\test_contract_config.py -q` xanh (test đối chiếu nguyên văn với `data_schema.yaml`).

### Việc 2 — Quyết định của plan (chốt trước khi viết code)

**Khuôn Routers** như E-002/E-003: phương thức theo khóa endpoint (`begin_recognition`, `accept_audio`, `end_recognition`), nhận dict, trả `(label, body)`. Hợp đồng không có nhãn 400 ở ba điểm này: đầu vào sai hình dạng (thừa/thiếu khóa, sai kiểu, `session_id` sai `formats.id`, `pcm` không phải bytes hay sai độ dài) → `ValueError`. Lỗi không lường trước trong lời gọi → `(500, ERR_INTERNAL)`.

| # | Điểm | Quyết định |
|---|---|---|
| R1 | Dựng | `RecognizeSpeechRouter(config, event_log, partial_sink, final_sink, failure_sink, *, model_factory=..., clock=...)`. Ba đầu nhận là callable nhận đúng một dict (`partial_segment`, `final_segment`, `recognition_failure`); E-006 sẽ trao `TranslateLiveRouter.on_partial_segment`, … Giá trị trả về của đầu nhận (nhãn) được bỏ qua trừ khi là ngoại lệ: ngoại lệ bị bắt, cảnh báo stderr một lần mỗi loại, không làm chết luồng |
| R2 | `begin_recognition` | Một lần nhận dạng một lúc: đang có (kể cả đã lỗi nhưng chưa `end`) → 409. Kiểm gói → 422 `ERR_PACK_INVALID` khi: `vad_pack.kind != 'vad'` hoặc `engine_type != 'silero_vad'`; `asr_pack.kind != 'asr'`; `asr_pack.engine_type` không có adapter (phiên này chỉ có `sherpa_offline_transducer`; `sherpa_streaming` → 422, `details` "engine_type not supported by this engine"); `commit_mode == 'streaming'` với adapter theo đoạn; `language` không thuộc `asr_pack.languages`; thiếu tệp bắt buộc theo `pack_file_layouts` trong `files_dir`; nạp mô hình ném ngoại lệ. Nạp mô hình **đồng bộ** trong lời gọi (lỗi trả ngay), rồi mới chạy luồng nền. `details` không chứa đường dẫn đầy đủ |
| R3 | Bộ nhớ đệm mô hình | Bộ nhận dạng đã nạp được giữ lại theo khóa `(pack_id, version, files_dir, asr_threads)`, tối đa `model_cache_max` (configs, 2), để phiên sau không nạp lại (Parakeet nạp vài giây). VAD tạo mới mỗi lần (rẻ, có trạng thái). Ghi sự kiện `pack_loaded` (khâu `pack`, `detail` = `pack_id@version`, `value_ms` = thời gian nạp) chỉ khi thật sự nạp |
| R4 | `accept_audio` | Không có lần nhận dạng hoặc `session_id` khác → 409. Đã lỗi (R11) → 409. Hợp lệ → đưa vào hàng đợi giới hạn `audio_queue_max_chunks` của luồng nền rồi trả 200 ngay (không giải mã trên luồng của bên gọi — bên gọi là luồng nền của `capture_audio`). Hàng đợi đầy → chờ tối đa `accept_block_timeout_ms`, vẫn đầy → 409 (`details` "recognition backlog full"); `capture_audio` tính đó là khối rơi |
| R5 | Vị trí trong dòng âm thanh | Bộ đệm âm thanh riêng của lần nhận dạng (vòng, giữ `audio_buffer_ms`, configs 60000) đánh chỉ số theo **mẫu tuyệt đối** = `stream_ms × 16`. `seq` nhảy (khối rơi ở `capture_audio`) → chèn số 0 cho các khối thiếu để chỉ số mẫu luôn khớp `stream_ms`; `seq` lùi hoặc lặp → bỏ khối đó (ghi stderr một lần). VAD chỉ dùng để **xác định ranh giới**; mẫu đưa vào mô hình lấy từ bộ đệm riêng theo ranh giới |
| R6 | Mở đoạn | `is_speech_detected()` chuyển sang `True` → mở đoạn, `start_stream_ms` = `current_segment.start` quy ra ms (cộng độ lệch nếu VAD đã được tạo lại). Ghi `speech_start` (khâu `vad`, `stream_ms`). Ngưỡng VAD trong configs: `vad_threshold` 0,5; `vad_min_speech_ms` 250; `vad_min_silence_ms` 450 (tài liệu 02 mục 4.2: 400-500); `vad_max_speech_ms` đặt lớn (30000) vì cắt cưỡng bức do R9 |
| R7 | Chữ tạm | Chỉ khi `tuning.partials_enabled` và `commit_mode == 'segment_redecode'`. Khi đoạn đang mở và âm thanh đã tiến thêm ít nhất `interval` kể từ lần chạy trước, chạy mô hình trên `[start, hiện tại]` của bộ đệm. `interval` = `2 ×` thời gian giải mã lần trước, kẹp trong `[partial_interval_min_ms, partial_interval_max_ms]` của `tuning` (tài liệu 02 Bảng 4.3). Tính khoảng theo **thời gian âm thanh** (phát nhanh hơn thời gian thực vẫn ra cùng số chữ tạm mỗi giây âm thanh). Chữ rỗng → không phát. `stable_prefix_chars` = độ dài tiền tố chung giữa chữ tạm này và chữ tạm trước của cùng đoạn, lùi về ranh giới khoảng trắng gần nhất (không cắt giữa tiếng); lần đầu = 0. `update_index` từ 1. Chữ tạm qua cùng bước chuẩn hóa R10 **trừ** dấu chấm cuối |
| R8 | Chốt câu | `front` của VAD xuất hiện → `end_stream_ms` = điểm dứt (`start + len(samples)` quy ra ms); chạy mô hình trên `[đầu đoạn hiện tại, end]` từ bộ đệm (đầu đoạn hiện tại là điểm cắt cưỡng bức gần nhất nếu có); chuẩn hóa R10; phát `final_segment` (`forced_cut=false`). Ghi `speech_end` (khâu `vad`, `stream_ms` = end, `value_ms` = độ dài đoạn) và `final_emitted` (khâu `asr`, `segment_id`, `stream_ms` = end, `value_ms` = **độ trễ chốt** = thời điểm phát trừ thời điểm khối chứa `end_stream_ms` tới hàng đợi, đồng hồ đơn điệu; `detail` = `decode_ms=<số, 1 chữ số lẻ>`). Đây là số đo "dứt câu → câu gốc chốt" trong engine mà bench dùng ở chặng 1 |
| R9 | Cắt cưỡng bức | Đoạn đang mở dài hơn `max_segment_ms` (configs 9000; tài liệu 02: 8-10 s): tìm khung 30 ms năng lượng thấp nhất trong `forced_cut_search_ms` cuối (configs 1500); chốt `[đầu đoạn, điểm cắt]` với `forced_cut=true`; ghi `forced_cut` (khâu `vad`, `stream_ms` = điểm cắt); phần sau điểm cắt thành đầu đoạn mới (mã câu mới, chữ tạm bắt đầu lại từ `update_index` 1). Khi VAD sau đó trả `front` của cả đoạn dài, chỉ phần sau điểm cắt cuối được chốt |
| R10 | Dấu câu và chữ hoa | `needs_punctuation=true`: bỏ khoảng trắng thừa, viết thường toàn bộ (`str.lower()` — mô hình trả chữ hoa toàn bộ, Sự thật 5), viết hoa ký tự chữ đầu tiên, thêm `.` nếu ký tự cuối không phải `.`, `?`, `!`, `…`. `false`: chỉ bỏ khoảng trắng thừa. Quy tắc là mã chung, không theo ngôn ngữ (quy ước 5) |
| R11 | Mã câu | `segment_id` cấp **khi phát lần đầu** (chữ tạm hoặc câu chốt) của một đoạn, tăng dần từ 1 trong phiên. Đoạn không phát gì (chữ rỗng, không có chữ tạm) không tiêu mã. Đoạn đã có chữ tạm mà câu chốt rỗng → vẫn phát `final_segment` với `text=""` để bên nhận đóng câu |
| R12 | Lỗi luồng nền | Ngoại lệ trong luồng nền (giải mã, VAD) → gọi `failure_sink` **một lần** với `recognition_failure` (`detail` = tên lớp ngoại lệ, `stream_ms` = cuối khối đã xử lý hoặc null), ghi stderr, chuyển trạng thái "đã lỗi": `accept_audio` → 409; `end_recognition` vẫn trả 200 và dọn trạng thái |
| R13 | `end_recognition` | `session_id` không khớp lần hiện có → 404. Khớp: ngừng nhận khối mới, xử lý hết hàng đợi, rồi xả: đoạn còn mở được chốt như R8 với `end_stream_ms` = cuối âm thanh đã nhận (gọi `vad.flush()` rồi xử lý `front`), đợi luồng nền tối đa `end_join_timeout_ms`; trả 200; quên lần nhận dạng (giữ mô hình trong bộ đệm R3) |
| R14 | Nhật ký và chữ | `partial_emitted` (khâu `asr`, `segment_id`, `stream_ms` = `start_stream_ms`, `count` = `update_index`, `value_ms` = thời điểm phát trừ thời điểm khối chứa `start_stream_ms` tới — lần `update_index=1` chính là "thời gian tới chữ tạm đầu tiên" trong engine); `partial_revised` (khâu `commit`, `count` = số ký tự của chữ tạm trước không giữ được trong chữ tạm mới, chỉ ghi khi > 0). `text` của `partial_emitted`/`final_emitted` = chữ khi `log_text`, ngược lại `null`. `session_id` tường minh trên mọi sự kiện. Không ghi mẫu âm thanh |
| R15 | Luồng CPU | Mô hình nhận dạng: `num_threads = tuning.asr_threads`; VAD: `vad_threads` (configs, 1). `decoding_method="greedy_search"`, `model_type=""` (Sự thật 2) |

### Việc 3 — `recognize_speech` (năm lớp)

- Configs (`workflows/recognize_speech/configs.toml`): mọi hằng R3-R15 có tên.
- Entities: `RecognitionBegin`, `AudioChunk`, `PartialSegment`, `FinalSegment`, `RecognitionFailure`, cấu hình; hàm thuần: tiền tố ổn định (R7), chuẩn hóa (R10), tìm điểm cắt (R9).
- Adapters: `SherpaOfflineTransducer` (nạp theo `files_dir` + tên tệp từ `pack_file_layouts`, `decode(samples_float32) -> str`), `SileroVad` (bọc `VoiceActivityDetector`: `accept`, `is_speech`, `current_start`, `pop_completed`, `flush`, `reset`), đồng hồ. **Nhập `sherpa_onnx` lười** trong adapter (test không cần mô hình chạy được với adapter giả).
- Services: máy trạng thái phiên, luồng nền, bộ đệm R5, lập lịch chữ tạm R7, chốt R8, cắt R9, mã câu R11, lỗi R12, xả R13.
- Routers: ba endpoint, kiểm hình dạng đầu vào theo hợp đồng (đọc khóa trong test hợp đồng).

### Việc 4 — Test

**Không cần mô hình** (adapter giả: VAD giả theo kịch bản "nói từ ms a đến ms b", mô hình giả trả chữ theo độ dài đoạn và đếm số lần gọi; đồng hồ giả): đủ R1-R15. Bắt buộc có:

- `seq` nhảy → chỉ số mẫu khớp `stream_ms` (đoạn chốt có `start/end` đúng theo kịch bản); `seq` lặp bị bỏ.
- Chữ tạm: khoảng cách kẹp trong `[min, max]`; mô hình giả chậm → chữ tạm thưa đi; `partials_enabled=false` hoặc `final_only` → không chữ tạm; `stable_prefix_chars` không cắt giữa tiếng; `update_index` liên tục.
- Cắt cưỡng bức ở đoạn 20 s liên tục: hai lần `forced_cut=true`, điểm cắt ở khung năng lượng thấp nhất trong cửa sổ, câu cuối chỉ chứa phần sau điểm cắt cuối, không mẫu nào bị chốt hai lần hay bị mất.
- R10 trên chuỗi chữ hoa tiếng Việt có dấu (`"RỒI CŨNG HỖ TRỢ"` → `"Rồi cũng hỗ trợ."`), chuỗi đã có `?`, chuỗi rỗng; `needs_punctuation=false` giữ nguyên.
- R2: từng trường hợp 422 (kể cả thiếu từng tệp bắt buộc); adapter giả ghi đối số và test khẳng định **`model_type == ""`**.
- R4: hàng đợi đầy → chặn rồi 409; `accept_audio` không bao giờ gọi mô hình trên luồng của bên gọi (đếm luồng trong adapter giả).
- R12: mô hình giả ném ngoại lệ ở lần giải mã thứ n → `failure_sink` gọi đúng một lần, `accept_audio` sau đó 409, `end_recognition` 200.
- R13: đoạn đang mở lúc `end` được chốt; `end` hai lần → 404 lần hai.
- Quy ước 6: `log_text=false` → mọi sự kiện `text` null; thư mục tạm không có tệp mới ngoài nhật ký.
- Test hợp đồng `engine/tests/contract/test_recognize_speech_contract.py`: khóa của bốn kiểu ra/vào đọc từ `data_schema.yaml`, nhãn của ba endpoint từ `api_contract.yaml`, tên sự kiện thuộc `log_event_names`.

**Có mô hình thật** (đánh dấu `@pytest.mark.models`, bỏ qua mặc định; bật bằng biến môi trường `LT_MODELS_DIR=E:\LiveTranslate_models`): fixture phạm vi phiên dựng thư mục gói theo bố cục chuẩn trong thư mục tạm của pytest (liên kết cứng nếu cùng ổ, không thì chép) từ thư mục nhà phát hành (đường dẫn con như bảng của plan B-001), rồi dựng `pack_runtime_info` tương ứng. Âm thanh: `test_wavs` của nhà phát hành ghép thành khối 30 ms (int16) và đưa qua `accept_audio` nhanh nhất có thể (không cần đúng nhịp). Khẳng định:

- Zipformer: ghép `0.wav`, 1 s lặng, `1.wav`, 1 s lặng, `2.wav`, 1 s lặng → đúng **3** câu chốt, theo thứ tự, chữ đúng như Sự thật 5 sau R10 (`"Rồi cũng hỗ trợ cho lâu lâu cũng cho gạo cho này kia."`, `"Những nơi đã khống chế được căn bệnh."`, `"Âm lượng tivi giảm."`); `start/end_stream_ms` nằm trong khoảng nói thật của mỗi tệp (sai số ≤ 400 ms).
- Parakeet: `0.wav` + 1 s lặng → một câu chốt bắt đầu bằng `"Well, I don't wish to see it any more"`; `needs_punctuation=false` giữ nguyên dấu câu của mô hình.
- Nạp Zipformer rồi Parakeet rồi Zipformer trong **cùng tiến trình** không hủy tiến trình (khóa Sự thật 2).
- Chữ tạm có xuất hiện trên câu dài nhất (`partials_enabled=true`, `partial_interval_min_ms=300`, `max=800`), chữ tạm cuối của câu là tiền tố gần đúng của câu chốt.
- Ghi vào NOTES: thời gian giải mã trung vị một câu của mỗi mô hình trên máy này (số tham khảo, **không** phải số đo chính thức — không giới hạn nhân, không tải nền).

### Việc 5 — Ghi chú bàn giao

Khối checkpoint ở đầu `workflows/recognize_speech/services.py` (giao thức 07): `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#004`. NOTES: R1-R15 và lý do; phiên bản sherpa-onnx/numpy thật; các số tham khảo Việc 4; "Cần từ làn khác" (Main ráp ở E-006); "Cần từ Orchestrator" nếu có.

## Bàn giao giữa làn

Không việc nào cần tệp ngoài `allow`. Main ráp `recognize_speech` (trao `event_log`, ba đầu nhận, `pack_file_layouts`, `audio_pcm_format` đọc từ `shared_values.toml`) thuộc **E-006**: ghi NOTES "Cần từ làn khác" theo khuôn `tệp | thay đổi chính xác | lý do | chặn việc nào`.

## Điểm dễ sai

- Quên `model_type=""` → Parakeet làm **chết cả tiến trình engine** (không bắt được). Test khóa đối số là bắt buộc.
- Giải mã trên luồng của `accept_audio` → luồng nền của `capture_audio` bị chặn, khối rơi hàng loạt.
- Lấy mẫu từ `front.samples` của VAD thay vì bộ đệm riêng → sau cắt cưỡng bức bị chốt trùng âm thanh; chỉ số mẫu lệch khi có khối rơi.
- `end_stream_ms` là **đầu** khoảng lặng, không phải lúc VAD báo (trễ ~0,45 s).
- Tính khoảng chữ tạm theo đồng hồ tường: phát nhanh làm chữ tạm thưa bất thường, test không tái lập.
- `str.title()`/`capitalize()` làm thường cả phần sau (với `capitalize`) — dùng viết hoa riêng ký tự chữ đầu.
- Ghi chữ vào nhật ký khi `log_text=false` (vi phạm quy ước 6).

## Dừng và báo khi

- sherpa-onnx 1.13.8 không cài được hoặc không chạy với numpy hiện có mà nâng numpy làm hỏng `capture_audio`.
- Hành vi VAD trên Windows khác hẳn Sự thật 6 (ví dụ không có `current_segment`).
- Cần trường hay mã lỗi không có trong hợp đồng 1.1.0.

## Tiêu chí hoàn tất

1. `engine\.venv\Scripts\python -m pytest engine\tests\recognize_speech engine\tests\contract\test_recognize_speech_contract.py engine\tests\contract\test_contract_config.py -q`: xanh **3 lần liên tiếp**, dán số thật.
2. Test có mô hình (`set LT_MODELS_DIR=E:\LiveTranslate_models` rồi chạy với `-m models`): xanh, dán đầu ra (kể cả chữ của ba câu Zipformer và câu Parakeet).
3. Phép cắn (bảng): (1) bỏ `model_type=""` (để mặc định) → test khóa đối số đỏ; (2) lấy `start_stream_ms` từ thời điểm VAD báo thay vì `current_segment.start` → test đỏ; (3) không chèn số 0 khi `seq` nhảy → test đỏ; (4) dùng `<` thay `<=` khi kẹp khoảng chữ tạm / bỏ kẹp → test đỏ; (5) giải mã ngay trong `accept_audio` → test đếm luồng đỏ; (6) ghi `text` khi `log_text=false` → test đỏ; (7) cắt cưỡng bức ở cuối cửa sổ thay vì điểm năng lượng thấp nhất → test đỏ. Mỗi lần: đỏ, khôi phục, xanh.
4. `rg "workflows\.(capture_audio|manage_packs|prepare_runtime|inspect_audio_input)" engine\workflows\recognize_speech`: rỗng. `rg "\"vi\"|\"en\"|zipformer|parakeet|encoder-epoch|int8\.onnx" engine\workflows\recognize_speech`: rỗng.
5. `engine\.venv\Scripts\python -m pip freeze`: có `sherpa-onnx==1.13.8`, không `torch`.
6. `git status --short` chỉ hiện tệp trong `allow`.

## Báo cáo

Kết luận một dòng; kết quả từng việc kèm lệnh và đầu ra dán nguyên văn; danh sách tệp tạo/sửa/xóa; bảng phép cắn; quyết định ngoài R1-R15; "Cần từ làn khác", "Cần từ Orchestrator"; điều chưa kiểm. Báo cáo là lời khai: Orchestrator sẽ tự chạy lại test (có và không có mô hình) và phép cắn trước khi chấp nhận.
