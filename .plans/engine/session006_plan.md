# Plan phiên 006 — engine (E-006: `translate_live` + `publish_subtitles` trong tiến trình + `engine replay` + ráp Main)

Mã trong roadmap: E-006 · Soạn: Orchestrator, 23/10/2026 · Bản 1.0 · Trạng thái: chính thức; **bắt buộc rà lại sau audit E-005** (đọc NOTES của E-004, E-005; nếu khác giả định ở đây thì Orchestrator sửa plan trước khi mở phiên) · Căn cứ: hợp đồng `data_schema` 1.1.0 và `api_contract` 1.1.0 (gồm `on_recognition_failure`); tài liệu 02 mục 3.3, 4.9; tài liệu 03 mục 5.1-5.2; tài liệu 04 mục 2.3 (luồng một phiên); plan B-002 R8 (`session_start.detail` có `engine_version=`); audit S-001b (R1-R6).

## Bối cảnh và phạm vi

Đợt 3, chạy **song song** với B-003 (bench: `score_run` + `summarize_runs`). Mọi workflow của chuỗi xử lý đã có nhưng chưa nối. Phiên này:

1. **`translate_live`** — điều phối một phiên: hỏi đường gói, khởi động/dừng thu âm, nhận dạng, dịch đúng thứ tự, định tuyến chữ tạm, câu chốt, bản dịch, thông báo tới `publish_subtitles`, tổng hợp `session_summary`. Làm các điểm: `run_file_session` (`engine replay`), `start_session`, `stop_session`, `get_session_state` (logic trong tiến trình; HTTP thuộc E-007), `apply_profile`, `on_partial_segment`, `on_final_segment`, `on_capture_notice`, `on_recognition_failure`. **Không** làm `run_calibration` (E-008).
2. **`publish_subtitles`** mức trong tiến trình — `publish_item`, `publish_notice`: đánh số thứ tự toàn cục, lịch sử giới hạn để nối lại, hàng đợi theo người nhận (chữ tạm cũ bị thay, câu chốt không bao giờ bị bỏ), giao diện người nhận nội bộ cho E-007. **Không** làm `subtitle_stream`, `acknowledge_render`, `probe_clock` (WebSocket/HTTP, E-007).
3. **Main**: lệnh con `replay`; ráp mọi workflow chuỗi xử lý (nối các đầu nhận); đọc `audio_pcm_format`, `pack_file_layouts` từ `shared_values.toml`.
4. Chạy đầu-cuối bằng `engine replay` trên `test_wavs` của nhà phát hành với bốn gói thật (số tham khảo, không phải số đo chính thức).

## Làn và phạm vi ghi

- **Làn:** E-006 · **Làn song song:** B-003 (ghi `bench/**`; không đọc, không sửa).
- **Được ghi** (`.plans/lanes/wave3.toml`): `engine/workflows/translate_live/**`, `engine/workflows/publish_subtitles/**`, test của chúng, `engine/tests/contract/test_translate_live*.py`, `engine/tests/contract/test_publish_subtitles*.py`, `engine/tests/main/**`, `engine/tests/e2e/**`, `engine/main.py`, `engine/README_dev.md`.
- **Tệp dùng chung mà làn này là chủ:** `engine/main.py`, `engine/README_dev.md`. **Không** chủ `requirements*.txt` (không cần thư viện mới; cần thì dừng và báo).
- **Chỉ đọc:** các workflow khác của engine (chỉ gọi qua Router), `engine/configs/`, `bench/`. `E:\LiveTranslate_models\` chỉ đọc.

## Ràng buộc

- Điều cấm CLAUDE.md mục 6 áp dụng đủ. Không tạo đoạn âm thanh "mô phỏng" thay dữ liệu thật (cấm 4): phép thử đầu-cuối chỉ dùng `test_wavs` của nhà phát hành.
- Quy ước 3: `translate_live` gọi workflow khác **chỉ** qua phương thức Router đã khai báo, nhận bằng callable/đối tượng do Main trao; không import mã nội bộ của workflow khác.
- Quy ước 6: chữ chỉ vào nhật ký khi phiên bật `log_text`; không âm thanh nào ra đĩa.
- Quy ước 13 chưa áp dụng (chưa có HTTP); nhưng Router của `translate_live` và `publish_subtitles` phải viết sao cho E-007 bọc HTTP/WebSocket mà **không** sửa Services.
- Main chỉ ráp, không chứa logic nghiệp vụ (CLAUDE.md mục 2).

## Việc 0 — Đọc tài liệu

1. `CLAUDE.md` (mục 2, 4b, 5, 6), `.plans/lanes.md` mục 2.
2. Skill WCA (`SKILL.md`, `04`, `05` — tác vụ nền, `06`, `07`).
3. Hợp đồng 1.1.0: **toàn bộ** `translate_live` và `publish_subtitles` (cả hai tệp), điểm của `manage_packs.resolve_route`, `capture_audio`, `recognize_speech`, `translate_text`; kiểu `session_request`, `file_session_request`, `session_ref`, `session_state`, `session_started`, `session_summary`, `machine_profile`, `pack_route`, `display_item`, `session_notice`, `notice_code`, `stream_message`, `capture_notice`, `capture_report`, `partial_segment`, `final_segment`, `recognition_failure`, `translated_segment`, `log_event`; luật chế độ chỉ phụ đề, nhiều giao diện, một phiên một lúc.
4. `.docs/LiveTranslate_04_PhanRaWorkflow.md` mục 2.3; `.docs/LiveTranslate_02_KyThuat.md` mục 3.3, 4.9; `.docs/LiveTranslate_03_QuyTrinh.md` mục 5.1-5.2.
5. Khối checkpoint (NOTES, "Cần từ làn khác") của **mọi** workflow engine đã có: đặc biệt cách dựng Router và chữ ký đầu nhận của `capture_audio`, `recognize_speech`, `translate_text`, `manage_glossary`.
6. `.plans/bench/session002_plan.md` R4, R8 (bench gọi `replay` thế nào, đọc gì trong nhật ký).

## Việc cần làm, theo thứ tự

### Việc 1 — Quyết định của plan

**Khuôn Routers** như các phiên trước. Nhãn theo hợp đồng; điểm không có 400 → `ValueError` cho đầu vào sai hình dạng.

| # | Điểm | Quyết định |
|---|---|---|
| L1 | Nối dây | `TranslateLiveRouter(config, event_log, ports)`, `ports` là đối tượng gồm callable: `resolve_route`, `start_capture`, `stop_capture`, `begin_recognition`, `end_recognition`, `begin_translation`, `translate_sentence`, `end_translation`, `publish_item`, `publish_notice` (mỗi cái trả `(label, body)` như Router của workflow kia). Main dựng các Router theo thứ tự tránh vòng: đầu nhận của `capture_audio`/`recognize_speech` là hàm gọi muộn (`lambda payload: translate_live_router.on_final_segment(payload)`), `ports` trỏ tới Router đã dựng. Main không có logic ngoài việc nối |
| L2 | Mã phiên | `s` + `yyyymmddThhmmss` (UTC, đồng hồ hệ thống) + `-` + 4 hex ngẫu nhiên (`formats.id`); đồng hồ giả trong test |
| L3 | Bắt đầu (chung cho tệp và micro) | (1) `resolve_route(direction)` → 404/422 chuyển nguyên nhãn; (2) `event_log.begin_session(session_id, log_text)` → `log_path`; (3) ghi `session_start` (khâu `session`, `detail` = các cặp `khóa=giá_trị` nối bằng `;`, **bắt đầu bằng `engine_version=<x>`**, rồi `app_version`, `tier`, `vad`, `asr`, `mt` (danh sách `pack_id@version` của các chặng hoặc `none`), `asr_threads`, `mt_threads`, `partials`; không chữ, không đường dẫn người dùng); (4) `begin_translation` (bỏ qua khi `mt_hops` rỗng) → 409/422 chuyển nhãn; (5) `begin_recognition` (`language` = `direction.source_lang`); (6) `start_capture`. Bước sau lỗi → hoàn tác các bước trước theo thứ tự ngược (end_recognition, end_translation, `end_session`), trả nhãn lỗi của bước đó |
| L4 | Dừng | Theo thứ tự hợp đồng (tài liệu 04 mục 2.3): `stop_capture` (lấy `capture_report`) → `end_recognition` (nhận dạng xả câu cuối, các câu chốt còn lại vẫn được dịch) → chờ hàng đợi dịch xả hết (tối đa `drain_timeout_ms`) → `end_translation` → ghi `session_end` (`detail` = `ended_reason=<x>`) → `event_log.end_session()`. Trả `session_summary` |
| L5 | Luồng dịch | `on_final_segment` chạy trên luồng của nhận dạng: chỉ phát `source_final` và đưa câu vào hàng đợi **không giới hạn** của luồng dịch riêng của phiên (câu chốt không bao giờ bị bỏ); luồng dịch gọi `translate_sentence` theo thứ tự `segment_id`, phát `translation`. Câu chốt `text` rỗng: phát `source_final` (để giao diện đóng câu), **không** dịch |
| L6 | Chế độ chỉ phụ đề | `pack_route.mt_hops` rỗng (nguồn trùng đích): không gọi `begin/translate/end_translation`, không bao giờ có `display_item` kind `translation`; `translated_segment_count` = 0 |
| L7 | Định tuyến | `on_partial_segment` → `display_item` kind `source_partial` (`stable_prefix_chars` giữ nguyên, `stream_ms` = `start_stream_ms`); `on_final_segment` → `source_final` (`stable_prefix_chars` null, `stream_ms` = `end_stream_ms`); bản dịch → `translation` (`language` = `target_lang`, `stream_ms` = `end_stream_ms` của câu gốc). Sự kiện của phiên **không còn chạy** hoặc `session_id` khác → 409 (bỏ, không phát) |
| L8 | Thông báo | `on_capture_notice` → `session_notice` cùng `code`, `detail`, `stream_ms`; mức: `source_ended`, `mic_recovered` → `info`; `mic_silent`, `mic_lost`, `audio_dropped`, `low_quality_microphone` → `warn`. Phát `session_ready` (`info`) ngay sau khi bắt đầu xong. `source_ended` → dừng phiên với `ended_reason='source_ended'` (trên luồng điều phối riêng, không trên luồng của `capture_audio`). `on_recognition_failure` → notice `recognition_failed` mức `error`, dừng với `ended_reason='error'`, `error_code='ERR_INTERNAL'`. `translate_sentence` trả 500 → notice `translation_failed` mức `error`, dừng như trên. Ghi `session_error` (khâu `session`) cho hai lỗi này |
| L9 | `run_file_session` | Đầu vào `file_session_request` (5 khóa) sai hình dạng hoặc `source.kind != 'file'` → 400. `tuning` tường minh (không cần hồ sơ máy). Chặn tới khi phiên kết thúc (nguồn hết, lỗi). Trả `(200, session_summary)` kể cả khi `ended_reason='error'` (lỗi nằm trong `error_code`); 404/422/424 khi không bắt đầu được (L3). Không có 409 (hợp đồng không khai): nếu đang có phiên → `ValueError`. `tier` trong `session_start.detail` = `none` |
| L10 | `apply_profile`, `start_session`, `stop_session`, `get_session_state` | `apply_profile(machine_profile)`: kiểm hình dạng (8 khóa, `tuning` 5 khóa) → 400; lưu trong bộ nhớ (tệp hồ sơ là của `assess_machine`). `start_session(session_request)`: 400 hình dạng; chưa có hồ sơ → 503 `ERR_NOT_READY`; đang có phiên → 409; không chặn: phiên chạy nền, trả `session_started` (`partials_enabled` = `profile.tuning.partials_enabled`, `tier` = `profile.tier`, `pivot_used` từ đường gói). `stop_session(session_ref)`: không khớp phiên hiện hành → 404; khớp → dừng (L4), trả `session_summary`. Phiên đã tự kết thúc (nguồn hết, lỗi) mà chưa ai `stop`: trạng thái "đã kết thúc, giữ tóm tắt" cho tới lần `stop_session` hoặc `start_session` kế tiếp (`stop_session` trả tóm tắt đó). `get_session_state` → `{active, current}` (`current` = `session_started` của phiên đang chạy, null nếu không) |
| L11 | `session_summary` | `audio_duration_ms` = `capture_report.chunks_total × chunk_ms`; `final_segment_count` = số câu chốt có chữ khác rỗng; `translated_segment_count` = số bản dịch đã phát; `chunks_dropped` từ `capture_report`; `log_path` từ `begin_session` |
| P1 | Đánh số | `stream_message.seq` toàn cục cho một lần chạy engine, từ 1, tăng 1, không nhảy (một khóa); `engine_wall_ms` đồng hồ hệ thống lúc đánh số; `channel` theo loại |
| P2 | Lịch sử và nối lại | Giữ `history_max` (configs, 2000) bản tin cuối. Người nhận mới với `last_seq`: `0` → chỉ bản tin mới từ giờ; `> 0` còn trong lịch sử → gửi tiếp từ `last_seq + 1`, **trừ** chữ tạm đã bị thay (chỉ gửi chữ tạm mới nhất của mỗi câu chưa chốt); quá cũ → gửi các câu chốt và bản dịch còn trong lịch sử. Đây là API nội bộ (`subscribe(client_id, last_seq) -> Subscriber`) cho E-007, có test, không phải điểm hợp đồng mới |
| P3 | Hàng đợi người nhận | Mỗi người nhận một hàng đợi giới hạn `subscriber_queue_max` (configs, 200). Đầy: bỏ chữ tạm cũ nhất (ghi `queue_replaced`, khâu `publish`, `count` = số bị bỏ); câu chốt, bản dịch, thông báo **không bao giờ** bị bỏ (hàng đợi được vượt giới hạn cho các loại này) |
| P4 | Nhật ký | `message_sent` (khâu `publish`) **mỗi bản tin được đánh số** (kể cả khi chưa có người nhận — chế độ `cli`): `session_id`, `segment_id` (nếu là phụ đề), `stream_ms`, `count` = `seq`, `detail` = kind (`source_partial`/`source_final`/`translation`) hoặc `notice:<code>`, `text` = chữ khi phiên bật `log_text`. Đây là mốc "bản tin rời engine" để bench tính "dứt câu → bản dịch trong engine" ở chặng 1 (mono_ms của `message_sent` bản dịch trừ mono_ms của `final_emitted` câu đó, cộng `final_emitted.value_ms`) |

### Việc 2 — `publish_subtitles` (năm lớp)

P1-P4; Routers: `publish_item(display_item)`, `publish_notice(session_notice)` (hợp đồng chỉ có nhãn 200: đầu vào sai hình dạng → `ValueError`). API nội bộ `subscribe`/`unsubscribe` cho E-007 nằm ở Services, Routers chỉ bọc. Test: thứ tự `seq`, nhiều người nhận cùng nhận, nối lại (ba trường hợp P2), người nhận chậm (P3: chữ tạm bị thay, câu chốt còn đủ), an toàn luồng (8 luồng phát cùng lúc, `seq` không trùng không nhảy).

### Việc 3 — `translate_live` (năm lớp)

L1-L11. Test bằng Router giả cho mọi cổng (ghi lại thứ tự lời gọi): thứ tự bắt đầu/dừng và hoàn tác khi một bước lỗi; chế độ chỉ phụ đề; câu chốt không bao giờ mất khi luồng dịch chậm (dịch giả ngủ); thứ tự bản dịch đúng `segment_id`; sự kiện của phiên đã kết thúc → 409; `source_ended` → phiên tự dừng và `run_file_session` trả về; lỗi nhận dạng/dịch → notice mức `error` và `ended_reason='error'`; L10 đủ nhánh (503 khi chưa có hồ sơ, 409, 404, tóm tắt giữ lại); L11 đếm đúng; `session_start.detail` bắt đầu bằng `engine_version=`. Test hợp đồng hai tệp ở `engine/tests/contract/`.

### Việc 4 — Main và `engine replay`

- `CLI_COMMANDS["replay"]`: đầu vào `--input <tệp.json>` (`file_session_request`), cờ đơn giản không cần (đầu vào là object); ráp chuỗi xử lý; gọi `run_file_session`; in một dòng `session_summary` hoặc `error_body`; mã thoát theo `cli_exit_codes`.
- Ráp (chỉ khi lệnh cần; `import-pack` giữ nguyên như E-002): `manage_packs` (có sẵn), `capture_audio`, `recognize_speech`, `manage_glossary`, `translate_text`, `publish_subtitles`, `translate_live`, với `event_log` của Main, giá trị `shared_values` và `environment_config` (đường dẫn `glossary_file`, `packs_dir`, `engine_version`, `app_version`). Xử lý "Cần từ làn khác" trong NOTES của E-003, E-004, E-005 (đọc, làm đúng như ghi; mâu thuẫn thì dừng và báo).
- Ctrl+C trong `replay`: dừng phiên theo L4, in `error_body` `ERR_INTERNAL` "interrupted".
- Test ở `engine/tests/main/`: bảng lệnh con có đúng `{import-pack, replay}`; `replay` với đầu vào sai → 2; với gói thiếu → 3; Main không ráp chuỗi xử lý khi chạy `import-pack` (không nạp sounddevice/sherpa-onnx).

### Việc 5 — Đầu-cuối thật (đánh dấu `@pytest.mark.e2e`, bỏ qua mặc định)

Bật bằng `LT_PACKS_DIR=E:\LiveTranslate_models\packs` và `LT_MODELS_DIR=E:\LiveTranslate_models`. Test dựng `data_root` tạm, `import-pack` bốn gói, dựng **trong thư mục tạm** một WAV 16 kHz: 1 s lặng + `0.wav` + 2 s lặng + `1.wav` + 2 s lặng + `2.wav` + 2 s lặng (từ `test_wavs` của Zipformer; WAV ghép bị xóa sau test), rồi chạy **tiến trình con** `engine\.venv\Scripts\python engine\main.py --mode cli --data-root <tạm> replay --input <tệp>` với:

1. `vi→en`, `realtime_factor=1.0`, `log_text=true`, `tuning` theo R1-R6 (`asr_threads=1`, `mt_threads=2`, `partials_enabled=true`, `partial_interval_min_ms=500`, `partial_interval_max_ms=1500`) → mã thoát 0; `ended_reason='source_ended'`; `final_segment_count=3`; `translated_segment_count=3`; nhật ký có 3 `final_emitted`, 3 `translate_done`, `message_sent` cho mỗi bản tin, `session_start.detail` bắt đầu bằng `engine_version=`; chữ câu chốt khớp ba câu đã biết (plan E-004, Sự thật 5, sau dấu câu).
2. `vi→vi` (chỉ phụ đề) → `translated_segment_count=0`, không có `translate_done`.
3. `log_text=false` → mọi `text` null.
4. `en→vi` với `test_wavs/0.wav` của Parakeet → một câu chốt, một bản dịch.

Ghi vào NOTES **số tham khảo** từ lần 1 (máy phát triển, không giới hạn nhân, không tải nền — **không** phải số đo chính thức): trung vị và lớn nhất của `final_emitted.value_ms`, `translate_done.value_ms`, và "dứt câu → bản dịch trong engine" tính theo P4.

### Việc 6 — Ghi chú bàn giao và README

README: lệnh `replay`, sơ đồ nối dây, cách chạy test `e2e`. Khối checkpoint ở đầu `services.py` của hai workflow, cập nhật khối của `main.py`; `last_updated_by: coding-agent@<ngày lấy từ đồng hồ máy bằng lệnh>#006`. NOTES: L1-L11, P1-P4, số tham khảo Việc 5, "Cần từ Orchestrator" (`run_calibration`, HTTP/WebSocket thuộc E-007/E-008; `glossary_enabled`; gói dự phòng dịch).

## Điểm dễ sai

- Dịch trên luồng của nhận dạng → nhận dạng nghẽn, chữ tạm trễ, hàng đợi âm thanh đầy.
- Dừng sai thứ tự (dừng dịch trước khi nhận dạng xả câu cuối) → mất câu cuối.
- Dừng phiên **từ trong** đầu nhận của `capture_audio` hay `recognize_speech` (chờ chính luồng đang gọi) → treo. Dừng trên luồng điều phối riêng.
- `seq` của `publish_subtitles` nhảy khi nhiều luồng phát cùng lúc.
- Bỏ câu chốt khi hàng đợi người nhận đầy.
- Main chứa logic (ví dụ tự chọn gói, tự tính `tuning`).
- Chế độ chỉ phụ đề vẫn gọi `begin_translation`.

## Dừng và báo khi

- Một workflow đã có không làm đúng như NOTES của nó mô tả (không sửa workflow đó — ghi bằng chứng, báo).
- Cần trường, mã lỗi hay điểm giao tiếp không có trong hợp đồng 1.1.0.
- Cần thư viện mới.

## Tiêu chí hoàn tất

1. Bộ test của làn `engine\.venv\Scripts\python -m pytest engine\tests\translate_live engine\tests\publish_subtitles engine\tests\main engine\tests\contract\test_translate_live_contract.py engine\tests\contract\test_publish_subtitles_contract.py -q`: xanh **3 lần liên tiếp**.
2. **Cả bộ** `engine\.venv\Scripts\python -m pytest engine\tests -q` xanh một lần ở cuối (làn chủ Main; làn song song là bench nên không xung đột).
3. Bốn phép đầu-cuối Việc 5 xanh, dán đầu ra và dòng `session_summary`.
4. Phép cắn: (1) dịch trên luồng nhận dạng → test "câu chốt không mất khi dịch chậm"/thời gian đầu nhận đỏ; (2) đổi thứ tự dừng → test đỏ; (3) bỏ khóa `seq` → test 8 luồng đỏ; (4) cho bỏ câu chốt khi đầy → đỏ; (5) gọi `begin_translation` ở chế độ chỉ phụ đề → đỏ; (6) `session_start.detail` thiếu `engine_version=` → đỏ.
5. `rg "from workflows\.(capture_audio|recognize_speech|translate_text|manage_glossary|manage_packs)" engine\workflows\translate_live engine\workflows\publish_subtitles`: rỗng.
6. `git status --short` chỉ trong `allow`.

## Báo cáo

Kết luận một dòng; kết quả từng việc kèm lệnh và đầu ra; danh sách tệp; bảng phép cắn; số tham khảo Việc 5; quyết định ngoài L1-L11, P1-P4; "Cần từ Orchestrator"; điều chưa kiểm. Báo cáo là lời khai.
