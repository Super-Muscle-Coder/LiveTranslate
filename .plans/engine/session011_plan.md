# Plan phiên 011 — engine (E-009b: đưa engine lên hợp đồng 1.2.0, lệnh `engine replay-web`, dọn đợt 6)

Mã trong roadmap: E-009b · Soạn: Orchestrator, 26/10/2026 · Bản 1.0 · Trạng thái: chính thức, mở khi hợp đồng 1.2.0 đã duyệt và nằm ở `.contracts/`

**Căn cứ:**
- Hợp đồng **1.2.0** (`.contracts/`; quyết định từng mục: `.plans/contract_1_2/decisions.md`). Phần thêm so với 1.1.0: `notice_code` `session_stopped`; `shared_values.subtitle_font_scale_range`, `subtitle_stream_close_codes`; `log_event_names.machine.diagnostics_exported` và chú thích ý nghĩa `value_ms`/`count`/`detail`; kiểu `web_replay_order`, `web_ready_info`, `subscriber_wait`, `subscriber_info`; điểm `translate_live.run_web_file_session` (`engine replay-web`), `publish_subtitles.wait_for_subscriber`, nhãn 422 của `assess_machine.run_assessment`; `translate_text` nhận `user_settings`; `export_diagnostics` nhận `event_log`; mô tả mới của `inspect_audio_input`, `assess_machine`, khuôn `cli` và `websocket`.
- Audit E-009 (phát hiện F1, F2, F3, N3). Agent **không** đọc biên bản: mọi điều cần làm đã chép vào đây.
- `CLAUDE.md`: quy ước 3, 4, 6, 7, 13, 14; điều cấm 3, 4, 11, 12.

## Bối cảnh và phạm vi

Đợt 6 làm xong engine web: chẩn đoán, hiệu chuẩn gộp bằng giá trị lớn nhất, lỗi micro qua WebSocket. Audit để lại vài việc nhỏ, và danh sách chờ có 19 điểm hợp đồng. Hợp đồng 1.2.0 đã quyết các điểm đó. Phiên này đưa engine lên 1.2.0, quan trọng nhất là **lệnh `engine replay-web`**: lệnh này cho bench (B-004, chạy song song) đo độ trễ tới lúc một giao diện thật vẽ.

| Nhóm | Làm |
|---|---|
| A. Đồng bộ 1.2.0 | `shared_values.toml`; dải cỡ chữ và mã đóng WebSocket đọc từ giá trị dùng chung; `glossary_enabled` có tác dụng; nhãn 422 khi kiểm tra máy; sự kiện `diagnostics_exported`; thông báo `session_stopped`; lọc danh sách micro; test khóa ý nghĩa `detail`; **409 khi gỡ hay nhập đè gói đang dùng**; `session_started.log_text` |
| B. `engine replay-web` | Lệnh con mới của Main, `translate_live.run_web_file_session`, `publish_subtitles.wait_for_subscriber`, tệp `--ready-file` |
| C. Dọn đợt 6 | F1 test Linux, F2 test câu rỗng, F3 đoạn hiệu chuẩn mọi tần số, N3 test chập chờn |

**Không làm:** chế độ `desktop` và `native_dialogs` (E-010); điểm thoát engine (hoãn tới E-010); gói dự phòng (`mt_fallback_active`); định nghĩa lại `asr_rtf` (hoãn, chờ số đo B-004); sửa `ui/` hay `bench/`.

## Làn và phạm vi ghi

- **Cấu hình làn:** `.plans/lanes/wave8.toml`. Ba làn chạy song song:
  - **E-009b** (làn này);
  - **U-004** (`ui/**`): trang kiểm tra máy, chẩn đoán, thông báo lỗi; đưa ui lên 1.2.0;
  - **B-004** (`bench/**`): `bench run-ui`, độ trễ theo mốc giao diện.
  Không đọc, không sửa thư mục của hai làn kia.
- **Được ghi:** `engine/**` (trừ `engine/engine.py`, `engine/engine.pyproj`). Làn này là chủ mọi tệp dùng chung của engine trong đợt: `main.py`, `requirements*.txt`, `configs/engine.toml`, `configs/shared_values.toml`, `README_dev.md`.
- **Khung test chung** (`engine/tests/conftest.py`, `engine/tests/contract/contract_types.py`): chỉ sửa nếu bộ đọc kiểu không đọc được một kiểu của 1.2.0; ghi NOTES.
- L1-L10 của `.plans/lanes.md` áp dụng. **L10:** chỉ dừng tiến trình theo PID do chính test khởi động.

## Ràng buộc

- **Điều cấm 3:** không thêm giá trị, trường, mã lỗi hay tên sự kiện nào ngoài 1.2.0. Giới hạn nội bộ (miền của `ui_wait_ms`, hạn chờ máy chủ khởi động) là Configs của engine, có tên, không vào hợp đồng.
- **Điều cấm 4:** không tạo âm thanh. Test dùng `test_wavs` của nhà phát hành như E-006. Test F3 chỉ đổi tần số một bản ghi thật bằng mã.
- **Điều cấm 11:** test cũ khóa đặc tả cũ chỉ được sửa khi 1.2.0 đổi đặc tả đó. Ghi rõ từng test trong NOTES.
- **Quy ước 13** giữ nguyên ở `replay-web`: 127.0.0.1, cổng ngẫu nhiên, token mới, kiểm Host/Origin/token như chế độ web. **Không in URL hay token ra stderr hoặc stdout** ở `replay-web` (chế độ web hiện in URL kèm token ra stderr; bench có thể lưu stderr). Địa chỉ chỉ đi qua `--ready-file`.
- **Quy ước 6:** sự kiện mới không chứa chữ, tên tệp hay đường dẫn.

## Việc 0 — Đọc

1. `CLAUDE.md` (mục 2, 4b, 5, 6) và `.plans/lanes.md` mục 2.
2. Skill WCA: `SKILL.md`, `04`, `05`, `06`, `07`.
3. Hợp đồng 1.2.0: phần changelog v1.2.0 ở đầu hai tệp, rồi từng mục ở "Căn cứ". `.plans/contract_1_2/decisions.md` mục 2 và 2.1.
4. Khối checkpoint của `main.py`, `cross_cutting/web_server/{app,launcher,subtitles_ws}.py`, `translate_live/services.py`, `publish_subtitles/services.py`, `translate_text/services.py`, `manage_settings`, `assess_machine`, `export_diagnostics`, `inspect_audio_input`.
5. `README_dev.md`: "Chế độ web", "Máy và hiệu chuẩn", "Chẩn đoán".

## Việc 1 — Quyết định của plan

### A. Đồng bộ 1.2.0

| # | Điểm | Quyết định |
|---|---|---|
| A1 | `shared_values.toml` | Chép **nguyên văn** `clause_a_common.shared_values` của 1.2.0. Thêm `[subtitle_font_scale_range]`, `[subtitle_stream_close_codes]`, `diagnostics_exported` vào `machine`. Dòng đầu ghi 1.2.0. Test đối chiếu sẵn có phải xanh |
| A2 | Dải cỡ chữ | `manage_settings` đọc min/max từ `shared_values.toml`. Bỏ `font_scale_min`, `font_scale_max` khỏi `configs.toml` của workflow, để không có hai nguồn. Test: 0,5 và 3,0 nhận; 0,49 và 3,01 → 400 |
| A3 | Mã đóng WebSocket | `subtitles_ws.py` lấy bốn mã từ `shared_values.toml` (thay hằng số ghi tay). Test: giá trị bằng YAML; từng tình huống (thay cùng `client_id`, tắt, tin quá lớn, gửi chậm, quá số kết nối) đóng đúng mã. Sai token/Host/Origin lúc mở là HTTP 403 (đã có từ E-007b, giờ hợp đồng ghi rõ): khóa bằng test |
| A4 | `glossary_enabled` | Main dựng `ManageSettingsRouter` **trong** `build_pipeline_routers`, để `engine replay` cũng có. `build_web_routers` dùng lại đúng đối tượng đó. `TranslateTextRouter` nhận thêm `settings_lookup` (chính `get_settings_local`), gọi **một lần** ở `begin_translation`. `false` → không gọi `glossary_lookup`, không đọc bộ thuật ngữ của gói, không ký hiệu giữ chỗ nào cho tới `end_translation`. Nhãn khác 200 hoặc ngoại lệ → coi như `true` (mặc định của engine), cảnh báo stderr một lần, không chữ. Test: `false` với gói có bộ thuật ngữ và bộ người dùng → không che; `true` như cũ; đổi cài đặt giữa phiên không có tác dụng với phiên đang chạy, phiên sau theo cài đặt mới; hiệu chuẩn cũng theo cờ |
| A5 | 422 khi kiểm tra máy | `AssessMachineRouter.run_assessment` đổi nhãn 422 của `run_calibration` thành `422 ERR_PACK_INVALID` (đang thành 500). Thiếu đoạn mẫu → `404 ERR_PACK_MISSING`. `details` chỉ có **tên tệp** (`cal_vi.wav`) và lý do ngắn, không đường dẫn đầy đủ. Test qua Router và qua máy chủ thật (`test_contract_coverage` tự có nhãn mới) |
| A6 | `diagnostics_exported` | `export_diagnostics` nhận `event_log` (Main trao). Ghi **sau** khi zip đã ghi nguyên tử thành công: stage `machine`, `count = files_included`, `detail = bytes=<size_bytes>`, `session_id` để `event_log` tự gắn. Lỗi ghi nhật ký không làm hỏng việc xuất. Bỏ dòng stderr thay thế của E-009 (D5). Test: một sự kiện mỗi lần xuất thành công, không có khi lỗi, không tên tệp hay đường dẫn trong sự kiện |
| A7 | `session_stopped` | Khi `stop_session` dừng một phiên đang chạy, `translate_live` phát `session_notice { level: 'info', code: 'session_stopped', detail: null, stream_ms: <stream_ms của khối âm thanh cuối đã xử lý, hoặc null> }`. Phát **sau** bản tin phụ đề cuối của phiên (mọi bản dịch đã xả) và **trước** khi `stop_session` trả. Đúng một lần. Không phát khi phiên kết thúc vì `source_ended` hay lỗi. Test thứ tự trên WebSocket thật: bản dịch cuối, rồi `session_stopped`, rồi `stop_session` trả 200 |
| A8 | Danh sách micro | `inspect_audio_input` chỉ giữ thiết bị có `max_input_channels ≥ 1`, `host_api` thuộc danh sách Configs `listed_host_apis = ["MME", "Windows WASAPI"]` (đúng chuỗi `sounddevice` trả), và tên không bắt đầu bằng `@`. `probe_device` cho thiết bị ngoài danh sách → `424 ERR_DEVICE_UNAVAILABLE` (nhãn đã có). Không lọc theo tên khác (tên đổi theo ngôn ngữ Windows). `capture_audio` không đổi: thiết bị đã lưu mà nay bị lọc thì người dùng chọn lại. Ghi README |
| A9 | Ý nghĩa `detail` (backlog 6) | Một tệp test mới `tests/contract/test_log_event_semantics.py` khóa đúng chú thích `log_event_names` của 1.2.0: `session_start.detail` bắt đầu bằng `engine_version=` và các khóa theo đúng thứ tự đã ghi; `final_emitted.detail` khớp `^decode_ms=\d+\.\d$`, `value_ms` là thời gian từ dứt câu tới chốt; `message_sent.count` = `seq`, `detail` là `kind` hoặc `notice:<code>`; `ui_rendered` mang `count`, `peer_wall_ms`, `client_id`; dấu của `clock_offset_ms` (giao diện trừ engine). Mã không đổi; test đỏ thì báo (mục Dừng) |
| A10 | Hồ sơ áp dụng từ phiên sau | Test: `apply_machine_profile` (qua kiểm tra máy hay chọn mức) lúc đang có phiên không đổi tuning của phiên đó; phiên sau dùng hồ sơ mới. Mã sai thì sửa ở `translate_live` và ghi NOTES |
| A11 | Gói đang dùng (backlog 20) | **Lỗi thật, Orchestrator tái hiện ở audit U-003:** trong lúc một phiên vi→en chạy, `POST /packs/remove` gỡ được cả `mt-envit5`, `asr-vi-zipformer`, `vad-silero` (mỗi lần 200); phiên vẫn chạy vì mô hình đã nạp. Sửa: `translate_live.get_packs_in_use` trả `pack_ids` của tuyến (`pack_route`: VAD, ASR, mọi chặng MT) của phiên đang chạy, của phiên đang giữ chỗ ở `replay-web` (sau khi đã có tuyến) và của lần hiệu chuẩn đang chạy; rỗng khi không có. `manage_packs` nhận một hàm do Main trao (Main dựng hai Router rồi nối, như `glossary_lookup`), hỏi **ngay lúc** gỡ hay nhập đè: `pack_id` nằm trong danh sách → `409 ERR_CONFLICT` ("pack in use by the running session"), không đổi gì trên đĩa. Nhập một gói **mới** (chưa cài) vẫn được khi có phiên. `import-pack` (cli) không có 409 trong hợp đồng: dùng chung hàm, nhưng ở chế độ cli không có phiên nên danh sách luôn rỗng. Test: gỡ và nhập đè gói đang dùng → 409, gói còn nguyên và phiên chạy tiếp; phiên xong → gỡ được; gói không dùng gỡ được trong lúc có phiên; hiệu chuẩn đang chạy cũng khóa. E2E qua máy chủ thật: tái hiện đúng kịch bản của audit (ba lần gỡ) → ba lần 409 |
| A12 | `session_started.log_text` (backlog 21) | Mang đúng `log_text` của `session_request` (phiên thật) hay `file_session_request` (phiên tệp, `replay-web`). Có ở `POST /session/start` và `GET /session/current`. Test đối chiếu hợp đồng tự đỏ tới khi thêm |

### B. `engine replay-web`

Bench (B-004) viết theo đúng mục này mà không đọc mã engine. **Không đổi hành vi nào ở đây mà không báo:** nếu buộc phải đổi, ghi mục "Cần Orchestrator biết" trong báo cáo, vì B-004 đang làm theo đúng bản này.

| # | Điểm | Quyết định |
|---|---|---|
| R1 | Dòng lệnh | `engine --mode cli [--data-root D] replay-web --input <tệp JSON web_replay_order> --ready-file <đường_dẫn>`. Cả hai cờ bắt buộc. Cờ lạ, thiếu, `--port` hay `--no-browser` → 400 (mã thoát như mọi 400 của cli). `--ready-file` phải là đường dẫn tuyệt đối, thư mục cha phải có sẵn, tệp **chưa tồn tại** (có rồi → 400, không ghi đè) |
| R2 | Kiểm input | `web_replay_order` chặt như mọi input. `session` kiểm như `engine replay`. Miền trong Configs: `ui_wait_ms` từ 1 000 tới 600 000, `ui_linger_ms` từ 0 tới 60 000; ngoài miền → 400 |
| R3 | Thứ tự | (1) Kiểm R1-R2. (2) Dựng Router như chế độ web, dùng chung đối tượng với chuỗi phiên. (3) Mở máy chủ (cùng `create_app`, cổng ngẫu nhiên, token mới, không mở trình duyệt, **không in địa chỉ**). (4) Chờ máy chủ nhận kết nối, tối đa `server_start_timeout_s` (Configs, 30 s); quá hạn → 500, không ghi tệp. (5) Ghi `{"ui_url": "<page_url>"}` vào `--ready-file`: tệp tạm cùng thư mục rồi `os.replace`, UTF-8, đúng một khóa. (6) Gọi `translate_live.run_web_file_session` trên luồng chính. (7) Khi nó trả: yêu cầu máy chủ tắt (WebSocket đóng 1001), chờ tắt xong. (8) Xóa `--ready-file` nếu còn. (9) In **một** dòng JSON kết quả ra stdout, thoát theo nhãn |
| R4 | `run_web_file_session` | Giữ chỗ phiên **ngay** khi được gọi: `start_session` → 409, kiểm tra máy/hiệu chuẩn → 409, `GET /session/current` → `active: true, current: null`. Gọi `publish_subtitles.wait_for_subscriber({timeout_ms: ui_wait_ms})`. Nhận 503 → nhả chỗ, trả `503 ERR_NOT_READY` (`details`: "no UI connected within ui_wait_ms"). Nhận 200 → chạy phiên tệp bằng **đúng đường mã** của `run_file_session` (tuning tường minh, không cần hồ sơ máy, cùng nhật ký). Phiên xong → chờ `ui_linger_ms` (đồng hồ tiêm được để test) → trả `session_summary`. Ai đó gọi `POST /session/stop` thì phiên dừng như thường (`user_stop`, có `session_stopped`) |
| R5 | `wait_for_subscriber` | Service giữ tập `client_id` đang kết nối (theo `subscribe`/`unsubscribe`) và lượt hỏi giờ gần nhất của từng `client_id` (theo `probe_clock`). Điều kiện: có một `client_id` **đang kết nối** và **đã hỏi giờ** ít nhất một lần. Trả giao diện kết nối sớm nhất thỏa điều kiện, với `clock_offset_ms` gần nhất của nó. Chặn bằng `threading.Condition`, không vòng chờ bận. Hết hạn → 503. Router từ chối hình dạng sai (đó là lỗi lập trình → 500 ngầm định) |
| R6 | Tệp sẵn sàng | Chỉ Main ghi và xóa. Không ghi khi máy chủ chưa sẵn sàng. Engine thoát vì lỗi ở bất kỳ bước nào sau (5) thì vẫn xóa |
| R7 | Mã thoát | Như các lệnh cli khác, theo bảng `[cli_exit_codes]` của `engine.toml` (503 đã có mã 8). Test khóa mã thoát của 200, 400, 503 |

### C. Dọn đợt 6

| # | Điểm | Quyết định |
|---|---|---|
| C1 | F1 | `test_web_engine_process_end_to_end`: bước `GET /machine/hardware` (probe Windows thật) chỉ chạy khi `sys.platform == "win32"`; các bước khác chạy mọi nơi |
| C2 | F2 | Test: câu chốt có chữ rỗng không được tính vào số câu tối thiểu và không có mặt trong `finalize_ms`/`translate_ms` của hiệu chuẩn |
| C3 | F3 | Adapter đoạn hiệu chuẩn nhận WAV PCM 16 bit, một hoặc hai kênh, **mọi tần số**. Hai kênh: lấy trung bình hai kênh. Khác 16 kHz: đổi bằng `soxr` (đã có trong `requirements.txt`). Không phải PCM 16 bit → `ClipInvalid` (422). Test: lấy một `test_wavs` 16 kHz, đổi bằng mã sang 44,1 kHz hai kênh trong thư mục tạm. Adapter đọc ra độ dài lệch ≤ 1 ms và tương quan với bản gốc ≥ 0,99. README: chủ dự án đặt thẳng tệp thu bằng `dt.py`, không cần đổi tay |
| C4 | N3 | Test chập chờn `test_single_nonzero_sample_resets_silence_run` (E-003): chờ `chunks + dropped == needed * 3` thay vì giả định không bỏ khối, hoặc dùng backend giả không bỏ khối. Chỉ sửa test. Chạy 30 lần khi máy đang bận (chạy kèm một tiến trình chiếm CPU do chính test dựng): 30/30 |

## Việc 2 — Nhóm A

Làm A1-A12. Mỗi điểm viết test đỏ trước rồi mới sửa mã.

## Việc 3 — Nhóm B

Làm R1-R7.

**Test trong tiến trình** (`tests/translate_live`, `tests/publish_subtitles`):
- giữ chỗ phiên;
- 503 khi hết hạn;
- giao diện kết nối nhưng chưa hỏi giờ thì vẫn chờ;
- giao diện ngắt trước khi hỏi giờ;
- thời gian giữ máy chủ sau phiên;
- `POST /session/stop` giữa chừng.

**Test e2e** (`tests/e2e`, tiến trình engine thật, mô hình thật vi→en và vi→vi):
- Đọc `--ready-file`, mở WebSocket bằng `ws_support` như một giao diện: subscribe, hỏi giờ, gửi `render_ack` dồn cho bản tin lớn nhất đã nhận.
- Kiểm:
  - phiên chạy hết, `session_summary` đúng;
  - nhật ký có `ui_rendered` đúng `client_id`;
  - kết nối đóng 1001 khi tắt;
  - stdout chỉ có đúng một dòng, và in sau khi máy chủ đã tắt;
  - tệp sẵn sàng đã bị xóa;
  - **không** có token trong stdout, stderr và nhật ký.
- Thêm một lần không có giao diện nào: 503 sau `ui_wait_ms`.

Không thêm Playwright hay trình duyệt vào môi trường ảo của engine. Chuỗi với trình duyệt thật do B-004 và Orchestrator chạy.

## Việc 4 — Nhóm C

Làm C1-C4.

## Việc 5 — Bàn giao

- `README_dev.md`:
  - mục mới "`engine replay-web` (cho bench)": dòng lệnh, thứ tự R3, tệp sẵn sàng, mã thoát, thời gian;
  - sửa mục "Chế độ web" (mã đóng lấy từ hợp đồng), "Máy và hiệu chuẩn" (C3, 422/404), "Chẩn đoán" (A6), "Danh sách micro" (A8).
- Bảng cho U-004:
  - nhãn và `details` của `POST /machine/assess` (404, 409, 422);
  - 409 của `POST /packs/remove` và `POST /packs/upload` khi gói đang dùng;
  - `session_started.log_text`;
  - thứ tự `session_stopped`;
  - bốn mã đóng;
  - HTTP 403 lúc mở WebSocket.
- Bảng cho B-004: R1-R7 như đã làm, kèm số đo thời gian khởi động máy chủ trên máy của bạn.
- Checkpoint các tệp đã sửa; `last_updated_by: coding-agent@<ngày từ đồng hồ máy>#011`.

## Dừng và báo khi

- Cần ghi ngoài `engine/**`, hoặc cần đổi `ui/`, `bench/`.
- Hợp đồng 1.2.0 thiếu thứ cần: **không** tự thêm.
- Test A9 đỏ: mã đang ghi khác chú thích của hợp đồng. Báo, đừng sửa mã cho khớp, vì Orchestrator phải chọn bên nào đúng.
- R3/R4 không làm được mà không đổi hành vi đã ghi (B-004 đang theo bản này).
- `test_wavs` không đủ cho e2e `replay-web`.

## Tiêu chí hoàn tất

- **Cả bộ test engine** (làn này là cả layer): xanh **3 lần liên tiếp**, dán số. Test mô hình thật trên Windows: dán số.
- Chạy tay một lần `engine replay-web` với tệp thật, rồi mở URL trong tệp sẵn sàng **cùng `&view=subtitles_only`** bằng Edge trong lúc lệnh chờ. Phụ đề hiện; lệnh kết thúc 200. Dán `session_summary` và số dòng `ui_rendered` trong nhật ký.
- **Cắn thử tối thiểu** (mỗi phép phải có test đỏ):
  - `glossary_enabled: false` vẫn che thuật ngữ;
  - `session_stopped` phát trước bản dịch cuối;
  - `session_stopped` phát khi `source_ended`;
  - mã đóng 1000 thành 1001;
  - dải cỡ chữ đọc từ `configs.toml` cũ;
  - 422 hiệu chuẩn thành 500;
  - `diagnostics_exported` có tên tệp;
  - liệt kê cả WDM-KS;
  - `wait_for_subscriber` không đòi hỏi giờ;
  - ghi tệp sẵn sàng trước khi máy chủ nhận kết nối;
  - in token ra stderr;
  - không giữ chỗ phiên khi đang chờ giao diện;
  - bỏ `ui_linger_ms`;
  - đoạn hiệu chuẩn 44,1 kHz bị từ chối;
  - gỡ gói đang dùng trả 200;
  - nhập đè gói đang dùng trả 200;
  - `get_packs_in_use` quên các chặng MT khi dịch qua tiếng Anh;
  - `log_text` của `session_started` luôn `false`.
- `check_contract.py` 0 lỗi; `check_scope.py --lanes-file .plans\lanes\wave8.toml check`: không tệp nào của làn E-009b ngoài `engine/**`.

## Báo cáo

Theo khuôn các phiên trước, cộng:
- danh sách tệp đã tạo/sửa/xóa;
- NOTES về mọi test cũ đã sửa và lý do (điều cấm 11);
- kết quả chạy tay `replay-web` với Edge;
- bảng bàn giao cho U-004 và B-004;
- mục "Cần Orchestrator biết".
