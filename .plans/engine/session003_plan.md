# Plan phiên 003 — engine (E-003: capture_audio + inspect_audio_input + thư viện chạy của engine)

Mã trong roadmap: E-003 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức · Căn cứ: hợp đồng `data_schema` 1.0.0 và `api_contract` 1.0.0 (approved, locked); tài liệu 02 mục 4.1, 5.1-5.2; tài liệu 04 Phần 1-2; `shared_values.audio_pcm_format`; `.plans/lanes.md`, `lanes.toml`, `ownership.md`.

## Bối cảnh và phạm vi

E-001 xong (audit Đạt): Main chế độ `cli`, `prepare_runtime` + `event_log`, khung test (69 test). `requirements.txt` hiện chỉ có dòng chú thích (engine chưa có thư viện ngoài). Phiên này dựng hai workflow nghiệp vụ phía **âm thanh vào**:

1. **`capture_audio`** (Clause B): thu từ micro (sounddevice, WASAPI chia sẻ, mở ở tần số gốc) hoặc đọc tệp WAV theo tốc độ cho trước; chuẩn hóa về 16 kHz một kênh int16 (soxr); cắt khối 30 ms; đẩy khối cho nhận dạng qua *đầu nhận khối* (callable do bên ráp nối trao); báo sự cố qua *đầu nhận thông báo*; tự mở lại khi thiết bị mất; đếm khối rơi; báo cáo cuối.
2. **`inspect_audio_input`** (Clause B): liệt kê thiết bị thu; thu thử ngắn đo độ lớn để phát hiện micro tắt.
3. **Thư viện chạy của engine**: thêm `sounddevice`, `soxr`, `numpy` (ghim chính xác) vào `requirements.txt`; cài vào `engine\.venv`.

Không có `recognize_speech` (E-004), không có `translate_live` (E-006), không có máy chủ HTTP (E-007): hai workflow này **chưa được ráp ở Main** (Main là của làn E-002). Bên trong chúng chỉ dùng đối tượng giả trong test. Phiên chạy **song song** với E-002 (`manage_packs`). Cần micro thật để làm các phép kiểm tùy chọn ở Việc 5, nhưng toàn bộ tiêu chí bắt buộc chạy được không cần phần cứng âm thanh.

## Làn và phạm vi ghi

- **Làn:** E-003 · **Làn song song:** E-002 (ghi `manage_packs`, `prepare_runtime`, `main.py`, `README_dev.md`; agent **không đọc, không sửa**).
- **Được ghi** (`allow`, chép từ `.plans/lanes.toml`):
  - `engine/workflows/capture_audio/**`
  - `engine/workflows/inspect_audio_input/**`
  - `engine/tests/capture_audio/**`
  - `engine/tests/inspect_audio_input/**`
  - `engine/tests/contract/test_capture_audio*.py`
  - `engine/tests/contract/test_inspect_audio_input*.py`
  - `engine/requirements.txt`
  - `engine/requirements-dev.txt`
- **Tệp dùng chung mà làn này là chủ:** `engine/requirements.txt`, `engine/requirements-dev.txt`, việc `pip install` vào `engine\.venv`.
- **Tệp dùng chung của làn kia (chỉ đọc):** `engine/main.py`, `engine/tests/main/**`, `engine/README_dev.md`, `engine/workflows/prepare_runtime/**`. Cần Main ráp gì → ghi NOTES "Cần từ làn khác", không sửa.
- **Chỉ đọc với mọi làn:** `engine/configs/engine.toml`, `engine/configs/shared_values.toml`, `engine/tests/conftest.py`, `engine/tests/contract/` (khung dùng chung), `engine/pytest.ini`.
- Mười luật L1-L9 của `.plans/lanes.md` mục 2 áp dụng nguyên văn. Ba luật dễ vi phạm nhất: pytest chỉ trên thư mục test của làn mình (L2); `pip` chỉ vào `engine\.venv` và chỉ cho thư viện của plan này (L3, bạn là chủ); không dọn dẹp cả kho, **kể cả xóa `__pycache__` toàn cục** (L4).

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 áp dụng đủ. Nhắc: không tự bịa trường/mã lỗi/điểm giao tiếp (cấm 3); không sửa test hay ngưỡng cho qua (cấm 11); không `git add/commit/push` (cấm 9); không gửi gì ra ngoài máy (cấm 12); cài thư viện **chỉ** vào `engine\.venv` bằng lệnh của quy ước 16 (cấm 7); không `torch`, không GPU (cấm 6).
- **Quy ước 6 (cứng):** không ghi âm thanh ra đĩa, không đưa mẫu âm thanh vào nhật ký. Có test khẳng định: sau một phiên thu, thư mục dữ liệu tạm không có tệp mới ngoài nhật ký, và nhật ký không chứa dữ liệu âm thanh.
- Quy ước 3: hai workflow **không import nhau**, không import `prepare_runtime`. Mỗi workflow có adapter riêng bọc `sounddevice`; trùng một ít mã giữa hai bên là chấp nhận được.
- Quy ước 2: giá trị chung của ranh giới (`sample_rate_hz`, `channels`, `sample_format`, `chunk_ms`) **không ghi cứng** trong `workflows/*/configs.toml` hay mã; lấy từ cấu hình truyền vào constructor (Main sẽ đọc từ `shared_values.toml` khi ráp). Test dựng cấu hình từ chính `engine/configs/shared_values.toml` (đọc bằng `tomllib`). Con số nội bộ của workflow đặt tên trong `workflows/<tên>/configs.toml`.
- Quy ước 7: thời gian bằng `time.monotonic`/`perf_counter`, không dùng đồng hồ hệ thống để canh nhịp.
- Quy ước 5: không có logic theo ngôn ngữ ở đây (âm thanh không biết ngôn ngữ).

## Việc 0 — Đọc tài liệu

Theo thứ tự:

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và `.plans/lanes.md` mục 2, `.plans/ownership.md` mục 2-3.
2. Skill `.claude/skills/wca-implementation/` — `SKILL.md`, `04-implement.md`, `05-edge-cases.md` (tác vụ bất đồng bộ: thu âm chạy nền), `06-self-check.md`, `07-checkpoint-protocol.md` (đọc trước khi viết code).
3. Hợp đồng: `api_contract.yaml` (workflow `capture_audio`, `inspect_audio_input`, điểm `recognize_speech.accept_audio`, `translate_live.on_capture_notice`, `error_codes`, `mandatory_rules`); `data_schema.yaml` (`audio_source`, `audio_chunk`, `capture_start`, `capture_stop`, `capture_notice`, `capture_report`, `audio_device`, `probe_request`, `mic_probe_result`, `notice_code`, `formats.id`, `shared_values.audio_pcm_format`, `log_event_names.capture`).
4. `.docs/LiveTranslate_02_KyThuat.md` mục 4.1 (thu âm).
5. Mã E-001 làm mẫu **chỉ đọc**: `engine/main.py` (cách dựng `EngineConfig`, `EventLog` giao diện), `engine/workflows/prepare_runtime/services.py` (chỉ để biết *giao diện* `emit(stage, event, *, session_id, stream_ms, value_ms, count, detail, ...)`, **không import**), `engine/tests/conftest.py`, `engine/tests/contract/contract_types.py`.
6. Tham khảo (chỉ đọc, không import): `scripts/dataset_tools/dt.py` — cách `level-check` và `record` mở micro bằng sounddevice trên máy Windows của chủ dự án (đã chạy thật).

## Việc cần làm, theo thứ tự

### Việc 1 — Thư viện và môi trường

- Cài vào `engine\.venv` theo quy ước 16: `py -3.11 -m pip --python engine\.venv\Scripts\python.exe install sounddevice soxr numpy` (sau khi chọn phiên bản, ghim vào `requirements.txt` rồi cài lại bằng `-r engine\requirements.txt` để chứng minh tệp đủ).
- Phiên bản: sounddevice `0.5.x` (doc 02); soxr bản ổn định hiện hành; numpy bản tương thích Python 3.11 ưu tiên dòng `1.26.x` **nếu** soxr và sounddevice cài và chạy được với nó, nếu không dùng dòng 2.x và ghi lý do. Ghi vào NOTES: đây chưa kiểm tương thích với `sherpa-onnx` và `ctranslate2` (E-004/E-005 kiểm; Orchestrator sẽ đổi ghim nếu cần).
- `requirements.txt`: ba dòng ghim chính xác (`==`), thay dòng chú thích cũ bằng chú thích ngắn nói tệp này chứa thư viện chạy. **Không** thêm thư viện nào khác. `requirements-dev.txt`: không đổi nếu không cần (nếu phát sinh thư viện test, ghim và nêu lý do).
- Kiểm: `engine\.venv\Scripts\python -m pip freeze` (dán kết quả, không có `torch`); `engine\.venv\Scripts\python -c "import sounddevice, soxr, numpy; print(sounddevice.__version__, soxr.__version__, numpy.__version__)"`. Không chạy lại 69 test của E-001 (L2): Orchestrator làm ở bước tích hợp. Chạy riêng `engine\.venv\Scripts\python -c "import importlib.util as u; print([n for n in ('torch','faster_whisper','whisper') if u.find_spec(n)])"` phải in `[]`.

### Việc 2 — Quyết định của plan (chốt trước khi viết code)

Hợp đồng không nói chi tiết các điểm dưới; plan chốt để khớp với E-004/E-006 sau này. Ghi từng điểm vào khối checkpoint (mục "Quyết định nội bộ") kèm lý do. Điểm nào thật sự đụng hợp đồng thì dừng và báo.

**Khuôn Routers** (dùng chung cho cả hai workflow, cùng khuôn với `manage_packs` của E-002): mỗi điểm giao tiếp là một phương thức của lớp Routers, nhận **dict** đầu vào, trả `(label: int, body)` — `label` là nhãn hợp đồng (200, 404, 409, 424...), `body` là đối tượng đúng `type` (200) hoặc `error_body` `{code, message, details}` (nhãn lỗi) hoặc `None` khi `ref: none`. Tên phương thức = **khóa** endpoint trong hợp đồng. Đầu vào thừa/thiếu trường hoặc sai kiểu ở điểm mà hợp đồng **không có nhãn 400** (`start_capture`, `stop_capture`): ném `ValueError` (lỗi lập trình của bên gọi nội bộ), không bịa nhãn. Ở điểm HTTP có 400 (`probe_device`): trả `(400, ERR_VALIDATION)`. Ngoại lệ không lường trước bên trong: `(500, error_body ERR_INTERNAL)`; riêng thread nền không để ngoại lệ chết lặng (xem 3.5).

| # | Điểm | Quyết định |
|---|---|---|
| C1 | Đầu nhận khối | `CaptureAudioRouter(config, event_log, chunk_sink, notice_sink)`. `chunk_sink(chunk: dict)` nhận một `audio_chunk` (`session_id, seq, stream_ms, pcm`), có thể trả `None` hoặc `(label, body)`; nhãn khác 200 hoặc ngoại lệ ném ra = khối bị từ chối, tính vào `chunks_dropped` (không dừng thu). `notice_sink(notice: dict)` nhận một `capture_notice` đúng hình dạng hợp đồng; ngoại lệ ném ra bị bắt và bỏ qua (ghi stderr một lần cho mỗi loại), không làm chết thu. Cả hai được gọi từ **thread nền của capture**, không bao giờ từ callback PortAudio |
| C2 | Đầu vào `start_capture` | `capture_start` đúng hai khóa `session_id`, `source`; `session_id` khớp `formats.id` (`^s\d{8}T\d{6}-[0-9a-f]{4}$`; lấy mẫu từ hợp đồng, không chép sai); `source` đúng 5 khóa. `kind='microphone'`: `file_path` null và `realtime_factor == 1.0`. `kind='file'`: `file_path` chuỗi không rỗng, `device_name` và `host_api` null, `realtime_factor` hữu hạn và `> 0`. Vi phạm → `ValueError` (xem trên) |
| C3 | Một lần thu một lúc | Đang có thu (chạy hoặc đã tự kết thúc nhưng chưa `stop_capture`) → `(409, ERR_CONFLICT)` |
| C4 | Không mở được | Thiết bị không có/không mở được, tệp không có/không đọc được/không phải WAV PCM 16 bit, `sounddevice` thiếu PortAudio → `(424, ERR_DEVICE_UNAVAILABLE)` với `details` nêu lý do ngắn (không đưa đường dẫn đầy đủ của người dùng, chỉ tên tệp). Mở **đồng bộ** trong `start_capture` (lỗi mở trả ngay trong lời gọi), rồi mới chạy thread nền |
| C5 | `stop_capture` | `session_id` khớp lần thu hiện có (đang chạy **hoặc** đã tự kết thúc chờ báo cáo, ví dụ tệp hết) → dừng (nếu còn chạy), đợi thread tối đa `stop_join_timeout_ms`, trả `(200, capture_report)`, rồi quên lần thu đó. Không khớp / đã báo cáo rồi → `(404, ERR_NOT_FOUND)`. Dừng do người dùng **không** đẩy khối lẻ còn dở; hết tệp thì có (C9) |
| C6 | `capture_report` | `chunks_total` = số khối đã cắt (cả khối đã giao lẫn rơi); `chunks_dropped` = số khối rơi (hàng đợi đầy, `input_overflow` quy đổi, hoặc đầu nhận từ chối); `native_sample_rate` = tần số gốc của nguồn (micro: tần số mở; tệp: tần số trong WAV) |
| C7 | Khối âm thanh | `pcm` = int16 little-endian, 1 kênh, 16 kHz, đúng `chunk_ms` mỗi khối (số mẫu = `sample_rate_hz × chunk_ms / 1000` = 480, **tính từ cấu hình**, không ghi cứng 480); `seq` từ 0, tăng 1 mỗi khối giao hoặc rơi (khối rơi vẫn dùng một số `seq`, nên bên nhận thấy chỗ nhảy); `stream_ms = seq × chunk_ms` |
| C8 | Nguồn micro | Mở bằng `sounddevice.RawInputStream`, `dtype='int16'`, ở `default_samplerate` của thiết bị, WASAPI chia sẻ (không `exclusive`). Chọn thiết bị theo `device_name` + `host_api` khớp **chính xác** trong danh sách thiết bị thu (không theo số thứ tự); cả hai null → thiết bị thu mặc định; `host_api` null mà `device_name` có → thiết bị đầu tiên cùng tên (ưu tiên host API của thiết bị mặc định). Kênh: thử 1 kênh; nếu PortAudio từ chối, thử `min(max_input_channels, 2)` và trộn về mono (trung bình, kẹp int16). Callback chỉ sao chép byte vào hàng đợi giới hạn `queue_max_blocks` bằng `put_nowait` — **không** khóa, không ghi nhật ký, không tính toán nặng; đầy → bỏ khối, cộng bộ đếm (atomic bằng khóa nhỏ ngoài callback hoặc `itertools.count`; cẩn thận). Thread nền: lấy khối, trộn kênh, soxr về 16 kHz, cắt khối, giao |
| C9 | Nguồn tệp | `wave` thư viện chuẩn: chỉ nhận `sampwidth == 2` (PCM 16 bit), số kênh bất kỳ (trộn mono), tần số bất kỳ (soxr). Khác (8/24/32 bit, float, nén, `wave.Error`) → 424. Canh nhịp: khối thứ `i` đến hạn lúc `t0 + i × chunk_ms / 1000 / realtime_factor` (đồng hồ đơn điệu, cộng từ `t0`, **không** cộng dồn các lần ngủ); chờ bằng `threading.Event.wait(timeout)` để dừng được ngay; trễ thì giao ngay, không bỏ khối. Hết tệp: xả bộ lọc soxr (`last=True`), **đệm số 0** cho khối cuối lẻ rồi giao (không mất mẫu nào), phát sự kiện `source_ended` (nhật ký) và `capture_notice` mã `source_ended` (`stream_ms` = vị trí cuối luồng), thread nền kết thúc, trạng thái "đã hết, chờ báo cáo" (C5). Nguồn tệp **không rơi** khối vì hàng đợi (không có hàng đợi): chỉ đầu nhận từ chối mới tính rơi |
| C10 | Mất thiết bị và mở lại | Callback báo lỗi/`status` nghiêm trọng hoặc luồng không còn hoạt động → thread nền: phát `capture_notice` `mic_lost` + sự kiện `device_lost`; đóng luồng; thử mở lại mỗi `reopen_interval_ms`, không bỏ cuộc (người dùng dừng thì dừng); mở lại được → `mic_recovered` + sự kiện `device_recovered`. `seq`/`stream_ms` tiếp tục (khoảng mất tiếng không chiếm `seq`). Đặt lại bộ đổi tần soxr khi mở lại |
| C11 | Thông báo | Mã dùng: `source_ended` (C9), `mic_lost`/`mic_recovered` (C10), `mic_silent`, `audio_dropped`, `low_quality_microphone`. Không dùng mã khác của `notice_code`. `mic_silent`: toàn số 0 liên tục ≥ `digital_silence_notice_ms` → phát **một lần** mỗi đợt, đặt lại khi có mẫu khác 0 (chỉ nguồn micro). `audio_dropped`: tối đa một lần mỗi `dropped_notice_min_interval_ms`, `detail` = số khối rơi từ lần báo trước. `low_quality_microphone`: ngay khi mở (và mở lại) nếu tần số gốc ≤ `low_quality_native_rate_hz` (16000 — hằng có tên, trùng quy tắc `low_quality_bluetooth_suspected` ở hợp đồng) |
| C12 | Nhật ký (`event_log`, khâu `capture`) | `device_opened` (`detail` = `<host_api>;rate=<native>;ch=<n>` hoặc `file;rate=<n>;ch=<n>`, không đường dẫn, không tên thiết bị cá nhân hóa ngoài tên thiết bị trong `detail` của micro), `device_lost`, `device_recovered`, `chunk_dropped` (gộp: tối đa một lần mỗi `drop_log_interval_ms`, `count` = số khối rơi từ lần ghi trước; xả phần còn lại lúc dừng), `source_ended`. `session_id` truyền tường minh = `session_id` của lần thu. Không ghi mẫu âm thanh hay chữ |
| C13 | `inspect_audio_input` không ghi nhật ký | Hợp đồng không có tên sự kiện cho thăm dò; workflow này **không nhận `event_log`**. Ghi lý do vào checkpoint |
| C14 | `list_devices` | `GET /audio/devices` → `(200, list[audio_device])`: chỉ thiết bị có `max_input_channels > 0`; `host_api` = tên host API của PortAudio; `default_sample_rate` = `int(round(...))`; `is_default` = đúng thiết bị thu mặc định của PortAudio. **Không lọc** theo host API (giao diện chọn); thứ tự = thứ tự PortAudio. Hợp đồng chỉ cho nhãn 200 ở điểm này, nên PortAudio lỗi hoặc không cài → `(200, [])` kèm một cảnh báo ra stderr (danh sách rỗng là câu trả lời trung thực "không thấy thiết bị"); không bịa nhãn lỗi |
| C15 | `probe_device` | Đầu vào đúng 3 khóa `device_name`, `host_api`, `duration_ms`; `device_name`/`host_api` chuỗi hoặc null; `duration_ms` số nguyên (không phải bool) trong `[probe_min_ms, probe_max_ms]` = `[200, 5000]` (configs). Sai → `(400, ERR_VALIDATION)`. Chọn thiết bị như C8. **Tên/host API không tồn tại trong danh sách → `(424, ERR_DEVICE_UNAVAILABLE)`**; thiết bị có nhưng mở hoặc đọc lỗi (đang bận, bị chặn quyền, không có dữ liệu trong `duration_ms + probe_open_timeout_ms`) → `(200, mic_probe_result)` với `status='open_failed'`, `rms_dbfs=null`, `native_sample_rate` = tần số mặc định của thiết bị (có thể có), `low_quality_bluetooth_suspected` theo tần số đó. Đây là cách phân biệt hai trường hợp mà hợp đồng liệt kê cùng lúc; ghi vào NOTES "Cần từ Orchestrator" để xác nhận |
| C16 | Phân loại thăm dò | Bỏ `probe_discard_head_ms` (100) đầu để tránh tiếng bật, rồi trên phần còn lại (tính ở tần số gốc, int16, fs = 32768): **mọi mẫu bằng 0** → `digital_silence`, `rms_dbfs=null`; RMS (dBFS) `< too_quiet_rms_dbfs` → `too_quiet`; còn lại `ok`. `too_quiet_rms_dbfs = -70.0` là giá trị **tạm** (hợp đồng không nêu ngưỡng; sẽ chỉnh sau khi có số đo micro thật ở D-1); đặt tên trong configs; test dùng chính tên cấu hình, không chép con số. `low_quality_bluetooth_suspected = native_sample_rate <= 16000`. Số dBFS làm tròn 1 chữ số thập phân |
| C17 | Thread nền chết | Ngoại lệ không bắt trong thread nền của capture: bắt, phát `capture_notice` mã `mic_lost` cho nguồn micro / `source_ended` cho nguồn tệp với `detail='internal_error'`, ghi stderr, kết thúc thread sạch; `stop_capture` vẫn trả được báo cáo. Không để chết lặng |
| C18 | Ngoài phạm vi | Thu âm thanh hệ thống, nhiều micro, `soundcard` thay thế, mở thẳng trang quyền micro của Windows (đó là `native_dialogs` ở chặng đóng gói) |

### Việc 3 — Workflow `capture_audio`

Bố cục WCA năm lớp (`routers.py` có):

```
engine/workflows/capture_audio/
  __init__.py  configs.toml  entities.py  adapters.py  services.py  routers.py
engine/tests/capture_audio/...
engine/tests/contract/test_capture_audio_contract.py
```

- `configs.toml`: `queue_max_blocks`, `reopen_interval_ms` (1000), `stop_join_timeout_ms` (3000), `digital_silence_notice_ms` (2000), `dropped_notice_min_interval_ms` (5000), `drop_log_interval_ms` (1000), `low_quality_native_rate_hz` (16000), `resampler_quality` (`HQ`), `callback_block_ms` (30), `session_id_pattern`. Mọi số có tên; giá trị trong ngoặc là mặc định gợi ý, đổi được nếu có lý do ghi vào checkpoint.
- Entities: cấu hình (nhận `sample_rate_hz`, `channels`, `chunk_ms` từ ngoài, theo ràng buộc quy ước 2), hình dạng `audio_chunk`, `capture_notice`, `capture_report` đúng khóa hợp đồng, trạng thái lần thu.
- Adapters: `AudioBackend` (bọc `sounddevice`: liệt kê thiết bị, mở luồng thu, import **lười** để module import được khi thiếu PortAudio), `WavSource` (bọc `wave`), `Resampler` (bọc `soxr.ResampleStream`, nhận mảng, trả mảng; bỏ qua khi tần số đã là đích), `Clock`/`Waiter` (đồng hồ đơn điệu và chờ có thể ngắt) — tất cả thay được bằng bản giả trong test.
- Services: máy trạng thái (rảnh → chạy → đã hết/đã dừng), thread nền, hàng đợi, trộn kênh, cắt khối, bộ đếm, thông báo, nhật ký, mở lại. Khối checkpoint ở đầu `services.py`.
- Routers: `start_capture`, `stop_capture` theo khuôn ở Việc 2.

**Test của workflow** (không cần phần cứng; dùng `AudioBackend` giả có thể bơm khối từ thread của test, mô phỏng tràn, lỗi, mất và có lại thiết bị):

- Hợp đồng (`tests/contract/test_capture_audio_contract.py`): khóa endpoint ↔ phương thức; khóa của `audio_chunk`, `capture_notice`, `capture_report` khớp đúng `object_keys`; mọi nhãn trả về ∈ nhãn khai báo; `session_id` mẫu từ hợp đồng được chấp nhận.
- Chuẩn hóa: WAV 48 kHz stereo → khối 16 kHz mono đúng độ dài byte (`chunk_ms` từ cấu hình); WAV đã 16 kHz mono đi qua **không đổi mẫu** (so từng byte với tệp nguồn, kể cả khối đệm số 0 cuối); WAV 44,1 kHz (tỷ lệ lẻ); tổng số mẫu ra ≈ số mẫu vào × 16000/tần số gốc (sai số ≤ `max_resample_slack_samples`, đặt tên trong test, nêu cơ sở); `seq` từ 0 liên tục; `stream_ms = seq × chunk_ms`; khối cuối đệm 0; sau hết tệp `source_ended` đúng 1 notice và 1 sự kiện; `stop_capture` sau đó trả báo cáo đúng số, lần hai trả 404.
- Canh nhịp: với đồng hồ giả, `realtime_factor=1.0` thì thời điểm giao khối `i` = `i×chunk_ms` (không trôi dù sink chậm); `realtime_factor=4.0` thì /4; bắt buộc có **một test đồng hồ thật ngắn** (tệp ~0,3 s, `realtime_factor=1.0`, dung sai rộng cho Windows 15,6 ms) chứng minh không chạy "tối đa tốc độ".
- Micro giả: hàng đợi đầy → khối rơi được đếm (`chunks_dropped`), `audio_dropped` bị giới hạn tần suất, `chunk_dropped` gộp; `input_overflow` được tính; callback **không** gọi khóa/nhật ký (kiểm bằng cách: bộ nhật ký giả ghi lại luồng gọi, khẳng định không có lời gọi nào từ thread callback giả); mất thiết bị → `mic_lost` rồi `mic_recovered`, `seq` liên tục; không mở lại được trong thời gian dài vẫn dừng được; tần số gốc ≤ 16000 → `low_quality_microphone`; chuỗi toàn 0 đủ lâu → `mic_silent` đúng 1 lần, có tiếng rồi lại im → lần thứ hai; chọn thiết bị theo tên + host API (hai thiết bị cùng tên khác host API chọn đúng); kênh 1 bị từ chối thì trộn từ 2 kênh.
- Đầu nhận từ chối (nhãn 409 hoặc ném lỗi) → tính rơi, thu tiếp tục; `notice_sink` ném lỗi → thu tiếp tục.
- Lỗi: 409 khi đang thu; 424 với tệp không có / không phải WAV / WAV 24 bit / thiết bị không có / thiếu PortAudio; `ValueError` cho đầu vào sai hình dạng (từng trường hợp C2); `stop_capture` id lạ → 404.
- Quy ước 6: không tệp âm thanh nào xuất hiện trong thư mục dữ liệu tạm; nhật ký không chứa byte `pcm`.
- Dọn: sau mỗi test không còn thread nền sống (`threading.enumerate()`), kể cả khi test thất bại giữa chừng (fixture dừng).
- **Phép cắn tự kiểm (bắt buộc, ghi kết quả):** làm hỏng có chủ đích ≥ 6 chỗ — (1) kích thước khối lệch 1 mẫu; (2) bỏ đệm số 0 khối cuối; (3) canh nhịp cộng dồn lần ngủ thay vì tính từ `t0`; (4) bỏ đếm khối rơi khi hàng đợi đầy; (5) `stream_ms` tính theo `seq×chunk_ms + 1`; (6) bỏ kiểm "đang có thu" (409); (7) đặt cứng `480` thay cho cấu hình rồi đổi `chunk_ms` trong test. Mỗi lần: test tương ứng **phải đỏ**; khôi phục; xanh lại. Cái nào không bị bắt → viết thêm test.

### Việc 4 — Workflow `inspect_audio_input`

```
engine/workflows/inspect_audio_input/
  __init__.py  configs.toml  entities.py  adapters.py  services.py  routers.py
engine/tests/inspect_audio_input/...
engine/tests/contract/test_inspect_audio_input_contract.py
```

- `configs.toml`: `probe_min_ms` (200), `probe_max_ms` (5000), `probe_discard_head_ms` (100), `probe_open_timeout_ms` (3000), `too_quiet_rms_dbfs` (-70.0), `low_quality_native_rate_hz` (16000), `dbfs_full_scale` (32768), `dbfs_decimals` (1).
- Router `InspectAudioInputRouter(config, backend=None)`; phương thức `list_devices`, `probe_device` theo C14-C16.
- Adapter riêng bọc `sounddevice` (không dùng chung mã với `capture_audio`). Đọc dữ liệu thăm dò bằng luồng thu chặn hoặc callback + `threading.Event`, tối đa `duration_ms + probe_open_timeout_ms`.
- **Test** (backend giả): hợp đồng (khóa `audio_device`, `mic_probe_result` khớp `object_keys`; nhãn ∈ khai báo); liệt kê (lọc thiết bị chỉ ra, `is_default`, làm tròn, cùng tên khác host API); thăm dò: toàn 0 → `digital_silence`; sóng sin biên độ biết trước → `rms_dbfs` đúng công thức (tính tay trong test: biên độ A, RMS = A/√2, dBFS = 20·log10(RMS/32768), dung sai 0,1 dB); biên độ ngay dưới/trên ngưỡng `too_quiet` (dựng từ **giá trị cấu hình**, không chép −70); 1 mẫu khác 0 duy nhất trong cả đoạn → không phải `digital_silence`; bỏ đầu `probe_discard_head_ms` (tiếng bật ở đầu đoạn không làm `digital_silence`→`ok` sai: dựng đoạn có xung ở 50 ms đầu và 0 còn lại → vẫn `digital_silence`); tần số 16000/8000/48000 → cờ Bluetooth; `duration_ms` ngoài biên (199, 200, 5000, 5001, `True`, 1.5, chuỗi) → 400; thừa/thiếu khóa → 400; tên không tồn tại → 424; thiết bị có nhưng mở lỗi → 200 `open_failed`; không có dữ liệu trong thời hạn → `open_failed`.
- **Phép cắn (≥ 4, ghi kết quả):** (1) `digital_silence` dùng `rms < ngưỡng` thay vì "mọi mẫu bằng 0"; (2) bỏ `probe_discard_head`; (3) công thức dBFS dùng 32767 hoặc quên √2; (4) cờ Bluetooth dùng `<` thay `<=`. Mỗi lần test phải đỏ.

### Việc 5 — Kiểm trên phần cứng thật (tùy chọn nhưng nên làm nếu máy có micro; không chặn việc hoàn tất)

Nếu `engine\.venv\Scripts\python -c "import sounddevice as s; print(s.query_devices())"` thấy thiết bị thu, chạy bằng `python -c`/`-m pytest` (không tạo tệp ngoài `allow`; muốn thêm test phần cứng thì để trong `engine/tests/capture_audio/` hoặc `inspect_audio_input/`, bỏ qua mặc định bằng `pytest.mark.skipif(os.environ.get("LT_HARDWARE_TESTS") != "1", ...)`, **không** sửa `pytest.ini`):

1. `list_devices()` thật: dán danh sách (tên, host API, kênh, tần số, mặc định).
2. `probe_device(null, null, 1500)`: dán `mic_probe_result` (khi phòng yên; không cần nói).
3. Thu thật thiết bị mặc định ~3 giây qua `CaptureAudioRouter` với đầu nhận đếm khối: dán `capture_report`, số khối giao, mọi notice. Khối kỳ vọng ≈ 3000/`chunk_ms` ± vài khối.
Ghi rõ máy (hệ điều hành, tần số gốc của thiết bị). Không có phần cứng → ghi "chưa kiểm phần cứng".

### Việc 6 — Tài liệu ngắn

Không có `README_dev.md` trong `allow`. Ghi mọi điều cần cho người sau vào **khối checkpoint** và báo cáo. Nếu E-002 cập nhật `README_dev.md` thì tích hợp lúc audit; không sửa.

## Bàn giao giữa làn

Không việc nào ở trên cần tệp ngoài `allow`. Điều **cần Main** (làn E-002 giữ Main, và sẽ không ráp workflow của bạn): ghi NOTES "Cần từ làn khác" theo khuôn `tệp | thay đổi chính xác | lý do | chặn việc nào`, ví dụ: "`engine/main.py` | ráp `CaptureAudioRouter(config, event_log, chunk_sink, notice_sink)` và `InspectAudioInputRouter` khi E-004/E-006 có nơi gọi; cấu hình `sample_rate_hz/channels/chunk_ms` đọc từ `shared_values.toml` | …| không chặn việc nào của phiên này". Các mục "Cần từ Orchestrator" (C15, C16, C14 nếu có điều cần xác nhận) khuôn khác: `điểm | hiện trạng hợp đồng | cách phiên này xử lý | đề xuất`.

## Điểm dễ sai

- **Callback PortAudio:** chạy trên thread ưu tiên cao của hệ điều hành. Không khóa chờ, không `print`, không nhật ký, không cấp phát lớn, không gọi đầu nhận. Chỉ `put_nowait` byte. Mọi thứ khác ở thread nền.
- **`queue.Queue.put_nowait` ném `queue.Full`**; bộ đếm khối rơi cập nhật ngoài callback hoặc bằng cách an toàn luồng; quy đổi số mẫu bị rơi thành số khối 30 ms (làm tròn lên, tối thiểu 1) và ghi quy tắc vào checkpoint.
- **soxr `ResampleStream`:** giữ trạng thái giữa các lần gọi; phải gọi `last=True` ở khối cuối để xả đuôi (nếu không, mất vài ms cuối); nhận dtype `int16` được nhưng kiểm kết quả đúng dtype; tần số vào = ra thì **bỏ qua** (đừng đi qua bộ lọc: kiểm byte-giống-hệt).
- **Trộn kênh int16:** cộng trong int32 rồi chia, tránh tràn; đừng cắt/lấy kênh trái.
- **Đồng hồ canh nhịp:** cộng dồn `sleep(0.03)` trôi dần (Windows ngủ thực ~15,6 ms bước). Tính hạn tuyệt đối từ `t0`.
- **Thread không dừng:** `Event.wait` chứ không `time.sleep`; `join` có thời hạn; luồng PortAudio `abort()` rồi `close()`; đảm bảo gọi đóng luồng trong `finally`.
- **Mở lại thiết bị:** `query_devices` có thể đổi thứ tự sau cắm rút; luôn chọn lại theo tên + host API, không giữ chỉ số cũ.
- **WASAPI chia sẻ và 1 kênh:** nhiều thiết bị chỉ mở được ở số kênh/tần số của định dạng trộn; có thể cần thử cấu hình thay thế (C8). Test giả không bắt được; ghi trung thực "chưa kiểm phần cứng" nếu không chạy Việc 5.
- **Import lười:** `import sounddevice` ở cấp module làm cả bộ test sập khi PortAudio thiếu; import trong hàm của adapter.
- **`bool` là `int` trong Python:** `duration_ms=True` phải bị từ chối (400).
- **JSON không có NaN/inf:** `rms_dbfs` không bao giờ NaN/inf; toàn 0 thì trả `null`.
- **Windows tắt tiếng phần mềm diệt virus (AVG) có thể chặn micro lần đầu:** `open_failed` hợp lệ; không "sửa" bằng cách nuốt lỗi.

## Dừng và báo khi

- Hợp đồng không ở `1.0.0`/`approved`, hoặc mâu thuẫn trong hợp đồng/giữa hợp đồng và `.docs`.
- Cần thêm trường vào kiểu, thêm mã lỗi hay mã `notice_code`, thêm điểm giao tiếp → **không làm**. (C14, C15 đã chốt cách xử lý tạm trong phạm vi hợp đồng.)
- Cần ghi ngoài `allow` (Main, `pytest.ini`, `conftest.py`, `engine.toml`); cần thư viện ngoài danh sách ba thư viện của Việc 1.
- `pip` không cài được một trong ba thư viện (CERTIFICATE_VERIFY_FAILED: dùng đúng lệnh quy ước 16, **không** `--trusted-host`; nếu vẫn lỗi: dừng và báo).
- Phép cắn không bị bắt và không viết nổi test bắt được.
- `realtime_factor` hợp lệ cần 0 hoặc "tối đa tốc độ" (bench replay) — hợp đồng không nói; phiên này chỉ chấp nhận `> 0` (C2); thấy cần thay đổi thì **báo**, không tự đổi.

## Tiêu chí hoàn tất

Mỗi dòng là lệnh kiểm lại được (chạy từ `E:\LiveTranslate`; dán kết quả thật, ghi "chưa kiểm" nếu không chạy):

1. `engine\.venv\Scripts\python -m pytest engine\tests\capture_audio engine\tests\inspect_audio_input engine\tests\contract\test_capture_audio_contract.py engine\tests\contract\test_inspect_audio_input_contract.py -q` — xanh, **chạy 3 lần liên tiếp**, ghi số test mỗi lần. (Không chạy `engine\tests` toàn bộ — L2.)
2. `engine\.venv\Scripts\python -m pip freeze` không có `torch`; `engine\requirements.txt` có đúng ba thư viện ghim `==` (`sounddevice`, `soxr`, `numpy`); cài lại từ tệp (`py -3.11 -m pip --python engine\.venv\Scripts\python.exe install -r engine\requirements.txt`) báo "already satisfied" hoặc thành công.
3. Phép cắn: bảng `lần cắn | test bắt | kết quả` cho Việc 3 (≥ 7) và Việc 4 (≥ 4).
4. `rg -n "workflows\.(prepare_runtime|manage_packs|inspect_audio_input)" engine\workflows\capture_audio` và `rg -n "workflows\.(prepare_runtime|manage_packs|capture_audio)" engine\workflows\inspect_audio_input` — rỗng (quy ước 3). `rg -n "\b(16000|480|960)\b" engine\workflows\capture_audio engine\workflows\inspect_audio_input` — chỉ còn dòng của `low_quality_native_rate_hz`/`dbfs_full_scale` trong `configs.toml` (và không dòng nào ở `.py`).
5. Kiểm quy ước 6: test tương ứng xanh (không có tệp âm thanh, nhật ký không có pcm).
6. Khối checkpoint đã ghi cho cả hai workflow.
7. (Tùy chọn) Việc 5 đã chạy trên phần cứng, kết quả dán vào báo cáo.

## Ghi chú bàn giao

Khối checkpoint (giao thức 07) ở đầu `services.py` của **mỗi** workflow với `last_updated_by: coding-agent@<ngày từ đồng hồ>#003`, gồm: các quyết định C1-C18 liên quan (tóm tắt), điểm đã hiện thực/chưa; việc để lại: ráp Main + lấy giá trị `audio_pcm_format` từ `shared_values.toml` (E-004/E-006), bơm khối vào `recognize_speech.accept_audio_chunk` và thông báo vào `translate_live.on_capture_notice` (E-006), kiểm HTTP token/Host/Origin của `GET /audio/devices` và `POST /audio/probe` (E-007), ngưỡng `too_quiet_rms_dbfs` tạm (D-1), `realtime_factor` cho replay tốc độ tối đa (B-001/E-006), WASAPI chia sẻ chưa kiểm trên phần cứng (nếu chưa làm Việc 5). Thời điểm lấy từ đồng hồ hệ thống tại lúc ghi. Không ghi checkpoint của `manage_packs` hay `prepare_runtime`.

## Báo cáo

Khuôn gửi lại cuối phiên:

1. **Kết quả theo việc** (1-6): xong/chưa, kèm lệnh và đầu ra thật.
2. **Danh sách tệp đã tạo / sửa / xóa** (đường dẫn đầy đủ từ gốc kho).
3. **Số test** từng thư mục, 3 lần chạy.
4. **Phép cắn:** bảng `lần cắn | test bắt | kết quả`.
5. **Phiên bản thư viện đã ghim** và lý do chọn numpy.
6. **Quyết định ngoài C1-C18** (nếu có) và vì sao.
7. **Cần từ làn khác** và **Cần từ Orchestrator** theo khuôn.
8. **Chưa kiểm / hạn chế** (WASAPI trên phần cứng, đồng hồ Windows, tương thích numpy với thư viện sau).
9. Kết quả lệnh kiểm tiêu chí 4, và Việc 5 nếu chạy.
