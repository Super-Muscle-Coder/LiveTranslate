# R-001 — Báo cáo rà soát độc lập bản 1.0.0 (chỉ đọc mã)

Phiên cloud (Linux, Python 3.13.18). Mã đọc: `origin/master` @ `13961c1` (mã sản phẩm là 1.3.0; chuẩn so hợp đồng: `git show 9e9f46e:.contracts/api_contract.yaml`).
Không sửa mã sản phẩm, test hay hợp đồng; không đọc `.reviews/audits/`. Test tái hiện đặt ở thư mục tạm của phiên (phụ lục A có mã). Venv thử dựng từ registry pip với đúng các phiên bản ghim của `engine/requirements.txt` (numpy, fastapi, starlette, python-multipart, uvicorn, wsproto) cộng pytest/httpx/pyyaml, **không** có pywebview, sherpa-onnx, ctranslate2, gói/mô hình. Không có phép đo hiệu năng nào trong báo cáo này.

## 1. Tóm tắt (≤ 10 dòng)

1. Không tìm thấy lỗ hổng mức Cao. Biên giới an toàn (Host/Origin/Sec-Fetch-Site/token, bind 127.0.0.1, tệp tĩnh, nhập gói zip) chịu được các phép thử tấn công đã chạy (phụ lục A.1-A.3).
2. Phát hiện đáng kể nhất (**R1-01, Trung, Đã chứng minh**): ngoại lệ bất ngờ trong luồng thu micro làm luồng chết, luồng âm thanh dừng hẳn, nhưng phiên vẫn "đang chạy" và giao diện chỉ nhận cảnh báo `mic_lost` (không có hiệu ứng lên trạng thái phiên); khác với nhận dạng, nơi lỗi tương tự kết thúc phiên bằng `ended_reason=error`.
3. **R1-02 (Thấp-Trung, Nghi ngờ):** giao diện hạn chờ `stop_session` 30 s, engine có thể chờ xả hàng đợi dịch tới 60 s; khi quá hạn giao diện không đánh dấu phiên đã dừng.
4. Còn 6 phát hiện mức Thấp (khóa giữ trong lúc chạy mô hình/ghi đĩa, hàng đợi không giới hạn thực tế, mục `_probed_offsets` không dọn, `end()` nhận dạng trả về khi luồng còn sống, lộ token ở dòng lệnh/stderr, thông điệp ngoại lệ thô ở `main.run`).
5. Đối chiếu nhãn HTTP 22 tuyến của `routes.py` với hợp đồng 1.3.0: khớp 100% (phụ lục A.4). Không import `torch`/Whisper/GPU trong mã chạy; `localStorage` không dùng ở đâu (chỉ `sessionStorage`).
6. Phát hiện trùng điều đã biết: tải gói lên chiếm đỉnh RAM 2,0 x cỡ tệp (ghi trong checkpoint `web_server`), xác nhận lại bằng chạy (R1-05).
7. Chưa kiểm: mọi thứ cần Windows (bộ cài Inno, WebView2, desktop_shell, `process_qos`, WASAPI), micro thật, sherpa-onnx/CT2 thật, đồng thời nhiều giọng.

## 2. Bảng phát hiện (xếp theo mức)

| Mã | Mức | Chủ đề | Tệp:dòng | Nhãn | Một dòng |
|---|---|---|---|---|---|
| R1-01 | Trung | 1, 2 | `engine/workflows/capture_audio/services.py:278-282` | **Đã chứng minh** | Luồng thu chết im lặng, phiên vẫn chạy, chỉ có cảnh báo `mic_lost` |
| R1-02 | Thấp-Trung | 7, 1 | `ui/src/logic/workflows/choose_session/configs.ts:59`, `.../services.ts:405-407`; `engine/workflows/translate_live/configs.toml:6` | Nghi ngờ | Hạn chờ dừng phiên 30 s < hạn xả 60 s; quá hạn UI không `setStopped()` |
| R1-03 | Thấp | 2 | `engine/workflows/recognize_speech/services.py:199-208, 233-243` | Nghi ngờ | `end()` trả về và xóa `_run` khi luồng còn sống; phiên sau dùng chung mô hình đã nạp |
| R1-04 | Thấp | 1 | `engine/workflows/publish_subtitles/services.py:177-190` (`Subscriber.push`) | **Đã chứng minh** (hành vi) | Hàng đợi người nhận không bị chặn trên với câu chốt/bản dịch |
| R1-05 | Thấp | 1, 3 | `engine/cross_cutting/web_server/body.py:134-145, 149-174` | **Đã chứng minh**; đã biết | Tải gói lên: đỉnh RAM 2,0 x cỡ tệp (tối đa 1 GiB cấu hình) |
| R1-06 | Thấp | 2 | `engine/workflows/translate_text/services.py:183-222`; `publish_subtitles/services.py:329-350`; `prepare_runtime/services.py` (`begin_session`, `emit`) | Nghi ngờ | Một khóa giữ suốt lúc chạy mô hình/ghi đĩa chặn các luồng khác |
| R1-07 | Thấp | 1 | `engine/workflows/publish_subtitles/services.py:315` | Nghi ngờ | `_probed_offsets` không bao giờ dọn |
| R1-08 | Thấp | 3, 4 | `engine/cross_cutting/web_server/launcher.py:199-203`; `engine/main.py:775-782` | Nghi ngờ | Token ra dòng lệnh/stderr (do thiết kế); `main.run` in thông điệp ngoại lệ thô |

Không có phát hiện mức Cao. Không phát hiện nào trong bảng trùng điều đã biết ở `CLAUDE.md` mục 7 hay `.plans/roadmap_v2.md` ngoài R1-05 (xem ở trên) và R1-04 ở dạng "hàng đợi giới hạn" mà thiết kế chủ ý không bỏ câu chốt.

## 3. Chi tiết từng phát hiện

### R1-01 (Trung, Đã chứng minh) — ngoại lệ trong luồng thu micro làm chết luồng, phiên vẫn "chạy"

`engine/workflows/capture_audio/services.py:272-282`:

```python
def _thread_main(self, target) -> None:
    try:
        self._log("device_opened", detail=self._device_label)
        if self._is_mic:
            self._check_low_quality()
        target()
    except Exception:
        traceback.print_exc(file=sys.stderr)
        self._notice("mic_lost" if self._is_mic else "source_ended", "internal_error")
    finally:
        self._cleanup()
```

`_mic_loop` chỉ tự mở lại thiết bị khi `self._stream.active` là False (`_on_device_lost` -> `_try_reopen`). Mọi ngoại lệ khác trong vòng lặp (bộ lấy mẫu `soxr`, `numpy`, `MemoryError` của `bytearray`...) thoát khỏi `target()`, đi vào nhánh `except`, rồi `_cleanup()` đóng luồng. Sau đó không còn gì chạy lại vòng lặp.

Hậu quả ở phía `translate_live`: `CAPTURE_NOTICE_LEVELS["mic_lost"] = LEVEL_WARN` (`engine/workflows/translate_live/entities.py:58-65`), và `on_capture_notice` (`translate_live/services.py:465-478`) chỉ tự dừng phiên với `source_ended`. Giao diện cũng khai `mic_lost: 'none'` trong `noticeSessionEffects` (`ui/src/logic/workflows/connect_engine/configs.ts:80` và `ui/src/logic/workflows/choose_session/configs.ts:100`). Còn `_run` của `CaptureAudioService` vẫn được đăng ký. So sánh: `recognize_speech._work` bắt ngoại lệ rồi gọi `failure_sink`, và `translate_live._fail` kết thúc phiên (`ended_reason=error`). Hai workflow xử lý cùng một loại sự cố bằng hai cách khác nhau.

Kịch bản: người dùng đang họp; một ngoại lệ không lường trước xảy ra trong luồng thu (ví dụ buffer có độ dài lẻ); giao diện hiện cảnh báo vàng "mic_lost", phiên vẫn ở trạng thái "đang chạy", không có phụ đề mới nào nữa và không có đường tự hồi phục.

Tái hiện (phụ lục A.5, dùng `Harness`/`FakeBackend` của chính test repo, không sửa test):

```
start: (200, None)
first chunk delivered: True
ValueError: buffer size must be a multiple of element size          <- ngoại lệ gây ra
mic_lost raised: True [('low_quality_microphone', 'native_rate=16000'), ('mic_lost', 'internal_error')]
old stream closed: True
streams opened: 1 | chunks before/after: 1 1 | mic_recovered: 0
capture still registered (session not ended): True
```

Độ khả dĩ thấp (cần một ngoại lệ ngoài dự kiến), hậu quả im lặng nên xếp Trung. Đề xuất cho backlog (không làm trong phiên này): hoặc đường `mic_lost`/`internal_error` thử mở lại luồng như mất thiết bị, hoặc `translate_live` coi `detail == "internal_error"` là lỗi kết thúc phiên như `recognition_failed`. Đổi hành vi cần Orchestrator vì có thể chạm hợp đồng (`notice_code`/`detail`).

### R1-02 (Thấp-Trung, Nghi ngờ) — hạn chờ dừng phiên của giao diện ngắn hơn hạn xả của engine

- `engine/workflows/translate_live/configs.toml:6`: `drain_timeout_ms = 60000` (`_drain` chờ luồng dịch tối đa 60 s, `translate_live/services.py:809`).
- `ui/src/logic/workflows/choose_session/configs.ts:59`: `stopSession.timeoutMs: 30000`.
- `ui/src/logic/workflows/choose_session/services.ts:405-408`:

```ts
const r = await adapters.stopSession({ session_id: currentSessionId })
if (r.kind === 'declared_error' && r.error.code === 'ERR_NOT_FOUND') setStopped() // it is gone already
if (r.kind !== 'ok') return failureOf(r)
setStopped()
```

Kịch bản: máy yếu, luồng dịch tồn đọng nhiều câu khi bấm Dừng; engine xả trong 45 s; ở giây 30 giao diện hết hạn, nhận kết quả `unreachable`, hiện câu "không liên lạc được engine" và **không** gọi `setStopped()`, nên giao diện vẫn giữ `currentSessionId` và hiện "đang chạy" dù engine đang/đã dừng. Bấm Dừng lần hai trả tóm tắt cũ (idempotent, dùng `_last_summary`) nên tự lành, nhưng thông điệp sai và nút Bắt đầu có thể 409 trong lúc đó. Chưa chạy (cần engine thật với hàng đợi dịch dài) nên Nghi ngờ; hai con số và đoạn mã ở trên là bằng chứng đọc mã.

### R1-03 (Thấp, Nghi ngờ) — `RecognizeSpeechService.end` trả về khi luồng còn sống

`engine/workflows/recognize_speech/services.py:199-208`:

```python
run.closing = True
run.join(self._config.end_join_timeout_ms / MS_PER_SECOND)   # 10 000 ms, chỉ cảnh báo nếu quá hạn
with self._lock:
    if self._run is run:
        self._run = None
```

Nếu luồng nền còn đang giải mã đoạn cuối quá 10 s (máy yếu, hàng đợi 256 khối ~ 7,7 s âm thanh tồn), `end` vẫn đặt `_run = None`. Phiên kế tiếp gọi `begin` và lấy **cùng đối tượng mô hình** từ `_models` (cache theo `(pack_id, version, files_dir, threads)`, dòng ~234-243) trong khi luồng cũ còn gọi `model.decode`. An toàn luồng của `sherpa_onnx.OfflineRecognizer` khi hai luồng dùng chung chưa được kiểm (CLAUDE.md mục 7 đã ghi "chưa kiểm an toàn luồng hai run dùng chung mô hình" cho CT2 ở v2; trường hợp v1 này hẹp hơn, chỉ xảy ra khi quá hạn). Chưa chạy được (không có sherpa-onnx).

### R1-04 (Thấp, Đã chứng minh hành vi) — hàng đợi người nhận không giới hạn với câu chốt

`engine/workflows/publish_subtitles/services.py` (`Subscriber.push`): khi hàng đầy mà không còn chữ tạm để bỏ, bản tin không-tạm vẫn được `append`. Thiết kế chủ ý ("câu chốt, bản dịch, thông báo thì không bỏ"), nhưng `subscriber_queue_max = 200` khi đó không còn là trần.

```
queue_max=200, finals pushed=10000 -> pending: 10000
partial into full-of-finals returns dropped: 1 pending: 10000
```

Tầm với thực tế thấp: `_Pump` rút từng bản tin sang socket, và `ws_send_timeout_s = 5` đóng kết nối chậm, nên hàng đợi chỉ phình khi nhận chậm mà bộ đệm TCP chưa đầy. Ghi lại vì quy tắc "hàng đợi không giới hạn" của chủ đề 1. Cùng ý: `translate_live.services._Session.queue` (dòng 288) là `queue.Queue()` không giới hạn, luồng dịch chậm hơn tốc độ nói thì tồn đọng tăng; `_drain` chờ tối đa 60 s rồi `cancel` và bỏ phần còn lại (có ghi `drain_timeout`, có cảnh báo stderr).

### R1-05 (Thấp, Đã chứng minh; đã biết) — tải gói lên gom hết vào RAM, đỉnh 2,0 x

`engine/cross_cutting/web_server/body.py:140-145` (`_part_end`: `b"".join(self._chunks)` sau khi `_part_data` đã giữ `self._chunks.append(data[start:end])`), cấu hình `upload_max_mb = 1024` (`engine/configs/engine.toml:45`). Chạy tái hiện (60 MiB, phụ lục A.6): `peak alloc beyond request body: 2.00x content`. Checkpoint của `web_server` đã ghi số này (2,00 x, dưới ngưỡng 2,5 x), nên chỉ xác nhận lại. Ở trần 1 GiB, máy 8 GB RAM cộng thêm mô hình đang nạp có thể thiếu bộ nhớ; gói thực tế (~ trăm MB) thì không. Cùng họ: tải chẩn đoán giữ cả gói trong RAM (`app.py:182-192`), trần 200 MB.
Giới hạn ranh giới hoạt động đúng: phần `content` vượt trần bị chặn cả với thân chunked (không Content-Length): `chunked oversize -> multipart part is too large`.

### R1-06 (Thấp, Nghi ngờ) — khóa giữ suốt thao tác chậm

- `translate_text/services.py:183-222`: `begin`, `translate`, `end` cùng một `self._lock`; `translate` giữ khóa suốt lúc CT2 dịch (kể cả lần dịch lại khi giữ chỗ thuật ngữ hỏng). `end()` gọi từ `translate_live._stop` sau khi `_drain` đã hết hạn sẽ chờ lần dịch dở hoàn thành.
- `publish_subtitles/services.py:329-350`: `_publish` ghi nhật ký (`_log_sent` -> `EventLog.emit` -> ghi và `flush` tệp) trong khi giữ khóa toàn cục. `EventLog.begin_session` còn chạy `prune_logs` (liệt kê/xóa tệp) trong khi giữ khóa của nhật ký, chặn mọi `emit` từ các luồng khác.
- `manage_packs/services.py`: `import_*` giữ khóa gói suốt lúc giải nén (tới GB) nên `resolve_route` của phiên mới chờ hết lần nhập.

Kịch bản: Windows với phần mềm diệt virus quét tệp nhật ký làm một lần `flush` chậm vài trăm ms; phụ đề đang phát đứng cùng. Cần đo trên Windows để biết có xảy ra (chưa kiểm). Không thấy khóa nào lồng ngược thứ tự: `ManagePacksService._refuse_if_in_use` (giữ khóa gói) gọi `get_packs_in_use` (khóa `translate_live._lock` chỉ giữ ngắn), còn `translate_live` thả khóa của nó trước khi gọi `resolve_route` (`services.py` `_open`/`start`), nên **không có bế tắc** theo thứ tự này.

### R1-07 (Thấp, Nghi ngờ) — `_probed_offsets` không dọn

`engine/workflows/publish_subtitles/services.py:315`: `self._probed_offsets[probe["client_id"]] = offset`; `unsubscribe` chỉ xóa `_connected`, không xóa `_probed_offsets`. Mỗi client_id mới (mỗi tab, mỗi lần `replaced` đổi id) để lại một mục vài chục byte suốt đời tiến trình. Không đáng kể trừ khi tiến trình chạy hàng tháng; ghi cho đủ chủ đề 1.

### R1-08 (Thấp, Nghi ngờ) — token ra dòng lệnh/stderr; thông điệp ngoại lệ thô

- `launcher.py:199-203`: `write_stderr(f"listening: {url}")` với `url` chứa `#token=...`, rồi `webbrowser.open(url)` (Windows `os.startfile`): token nằm trong dòng lệnh của tiến trình trình duyệt và trong stderr của engine (nếu chạy từ bộ chuyển tiếp ghi stderr ra tệp). Do thiết kế (W12: tham số ở fragment để không lọt Referer/nhật ký máy chủ); chỉ lộ cho người dùng cục bộ khác cùng máy.
- `main.py:775-782`: nhánh `except Exception` in `traceback` và trả `f"{type(exc).__name__}: {exc}"` ra thông điệp lỗi. Không tìm được đường nào đưa chữ nhận dạng/bản dịch vào thông điệp ngoại lệ (xem phần 5, chủ đề 4), nên chỉ là rủi ro lý thuyết cho thư viện bên thứ ba.

## 4. Độ phủ: đã đọc kỹ / chưa đọc

**Đã đọc kỹ (toàn bộ hoặc gần toàn bộ):**

- `engine/cross_cutting/web_server/`: `app.py`, `body.py`, `guard.py`, `static.py`, `subtitles_ws.py`, `launcher.py`; `routes.py` (đối chiếu tự động), `safe_io.py`.
- `engine/workflows/manage_packs/` (`adapters.py`, `services.py` phần xác thực/nhập/gỡ/cài đặt), `publish_subtitles/services.py`, `capture_audio/services.py`, `recognize_speech/services.py`, `translate_live/services.py` và `routers.py`, `translate_text/services.py` + phần `mask_terms`/`split_long` của `entities.py`, `prepare_runtime/services.py` (EventLog), `export_diagnostics/services.py` + `sanitize_log_line`, `inspect_audio_input/services.py`, `manage_settings/adapters.py` (ghi nguyên tử).
- `engine/main.py` các hàm `replay_web_command`, `run`; `engine/requirements.txt`; `engine/configs/engine.toml` mục web/replay_web.
- `ui`: `logic/shared/readers.ts` (phân loại phản hồi), `connect_engine/services.ts` (kết nối lại), `choose_session/configs.ts` và `services.ts` (dừng/bắt đầu), tìm kiếm `localStorage`/`console.*`/`details` toàn `ui/src`.
- `packaging/installer/LiveTranslate.iss` mục gỡ cài đặt (`CurUninstallStepChanged`).

**Chưa đọc hoặc chỉ lướt:** `manage_settings/services.py`/`entities.py`, `manage_glossary/` (ngoài thao tác ghi), `assess_machine/` (nên đọc kỹ vì N-2 đã biết), `inspect_hardware/`, `translate_live/entities.py` (ngoài phần dùng ở trên) và `adapters.py` (chỉ `_publish`, `translate_sentence`), `recognize_speech/adapters.py`/`entities.py`, `capture_audio/adapters.py`/`entities.py`, `cross_cutting/desktop_shell/`, `native_dialogs/`, `process_qos.py` (Windows-only), toàn bộ `ui/src/screens/**` và `kit/**` (chỉ tìm kiếm chuỗi), `show_subtitles/services.ts` (chỉ giới hạn `maxLinesInMemory`), `packaging/*.py` (chỉ tìm lệnh nguy hiểm), `bench/`, `scripts/`.

## 5. Không tìm thấy gì, theo chủ đề (kèm cách đã tìm)

1. **Bền khi chạy lâu.** Đọc đường vòng đời bắt đầu/dừng của `translate_live` (`_open`, `_begin` hoàn tác theo `undo`, `_stop` dưới `stop_lock`), `capture_audio` (`_cleanup` luôn đóng luồng/wav), `recognize_speech`, `publish_subtitles` (`_Pump.stop`/`join`, `registry.remove`, `unsubscribe`). Mọi luồng nền là `daemon`, hoàn tác chạy theo thứ tự ngược và nuốt lỗi. Hàng đợi có trần: thu (64 khối), nhận dạng (256 khối, có hạn `put` 200 ms), lịch sử (2000), kho nội dung (20 000), UI (20 000 dòng); ngoại lệ ghi ở R1-04. Không có đệ quy/`while True` không điều kiện thoát. Rò RAM chỉ thấy R1-07. Chưa chạy vòng bắt đầu-dừng lặp lại với mô hình thật (cần gói).
2. **Đồng thời.** Lập đồ thị khóa: `ManagePacksService._lock` -> `translate_live._lock` (ngắn, qua `packs_in_use`); `translate_live._lock` không giữ khi gọi `resolve_route`/`begin_*`; `Subscriber._cond` bên trong `PublishSubtitlesService._lock`; `_ui_cond` tách riêng. Không tìm thấy thứ tự ngược. Điều kiện đua khi dừng: `_stop` idempotent (kiểm `session.summary` và `state` trong `stop_lock`), `stop`/`source_ended`/`_fail` cùng đi qua nó. Điểm yếu đã nêu: R1-01, R1-03, R1-06.
3. **Biên giới an toàn.** Đã chạy phụ lục A.1-A.3: 12 đường dẫn truy cập thoát thư mục tĩnh (`..`, `%2e%2e`, `..%2f`, `//`, `\`, `:`, NUL, symlink ra ngoài) đều trả `None`; `Guard` từ chối Host lạ/sai cổng/dấu chấm cuối, Origin lạ và `null`, `Sec-Fetch-Site: cross-site`, thiếu/sai/trùng token; WebSocket cần token trong query và đủ Host/Origin. Đọc mã: bind chỉ `127.0.0.1` (`bind_loopback_socket`, `SO_EXCLUSIVEADDRUSE` trên Windows, không `SO_REUSEADDR`), `/docs`/`/openapi.json` tắt, token so bằng `secrets.compare_digest`, thân giới hạn 1 MiB, khung WS 4096 B. 12 kịch bản zip độc hại (`..`, tuyệt đối, `\`, `:`/ADS, `CON`, `.`, ký tự lạ, `//`, thêm gốc thứ hai, symlink, trùng tên khác hoa/thường, sai tên gốc) đều bị `PackInvalidError` và **không** tệp nào ra ngoài thư mục gói (A.3); gói hợp lệ nhập được. Giải nén theo khối có trần theo tệp, tổng và tỉ lệ nén, kiểm kích thước/SHA-256 theo manifest, không `extractall`.
4. **Riêng tư.** Tìm `text=`/`text:` ở mọi lời gọi `emit`: chữ chỉ được ghi khi `log_text` bật (`recognize_speech` đặt `text=... if self._log_text else None`; `translate_text` tương tự; `EventLog._validate` còn từ chối `text` khi không có phiên `log_text=True`). Gói chẩn đoán xóa trường `text` mỗi dòng và bỏ dòng hỏng (`sanitize_log_line`). Tìm `traceback.print_exc`/`str(exc)`/`repr(exc)`: các nhánh lỗi chỉ in tên lớp ngoại lệ hoặc hằng chuỗi (`_error_detail`, `_log_failure`); không thấy chuỗi nhận dạng/bản dịch vào thông điệp ngoại lệ. Kho nội dung phiên (`GET /subtitles/transcript`) chỉ ở RAM. Ghi đĩa duy nhất của dữ liệu người dùng: `settings.json`, bảng thuật ngữ, nhật ký sự kiện (không chữ ở chế độ thường). Không gọi mạng ngoài (tìm `http(s)://` trong mã chạy: chỉ `127.0.0.1`).
5. **Lệch hợp đồng 1.3.0.** Chạy A.4: với 22 tuyến HTTP của `ROUTES`, tập nhãn trạng thái của mã khớp `output` của điểm cùng địa chỉ trong hợp đồng ở `9e9f46e` (0 lệch). `_exact_keys` ở Routers từ chối trường thừa/thiếu (đọc `translate_live/routers.py`, `publish_subtitles/routers.py`); `body.py` từ chối query lạ, phần multipart thừa/thiếu/trùng. Chưa đối chiếu từng kiểu dữ liệu (`type`) của 111 kiểu; đã có `engine/tests/contract/` làm việc đó.
6. **Phụ thuộc.** `grep` mọi `import`/`from` ngoài test: không `torch`, `whisper`, `faster_whisper`, `transformers`, `onnxruntime`...; `requirements.txt` không có thư viện thừa (PyYAML do `ctranslate2` kéo theo, đã ghi ở README_dev; `colorama`/`click` do `uvicorn`; `opentelemetry-api` do `fastapi`; `pythonnet`, `bottle`... là phụ thuộc của pywebview). `find_forbidden_modules` chạy khi khởi động. Không có `subprocess`/`eval`/`exec`/`pickle`/`shell=True` trong mã chạy ngoài `inspect_hardware` (đã lướt).
7. **Giao diện.** `grep -rn localStorage|sessionStorage|indexedDB ui/src`: `localStorage` chỉ xuất hiện trong chú thích và quy tắc eslint cấm; truy cập `sessionStorage` nằm ở `scaffold_ui/adapters.ts` có `try/catch` và dự phòng bộ nhớ. Mất kết nối: có kết nối lại theo hàm mũ, giới hạn lần, riêng cho `1001`/`replaced`/`1013`/`1009`. Chuỗi lỗi: `readers.ts` ghi `console.error` chỉ có đường dẫn trường (không giá trị); `TechnicalDetails` chỉ hiện `code`/`details` cho lỗi `origin === 'system'`. R1-02 là điểm yếu duy nhất tìm được.

## 6. Hạn chế của phiên rà soát này

Số đọc mã chính nằm trong `engine/` (khoảng 15 000 dòng đã duyệt qua grep và đọc từng đoạn); chưa chạy được bộ test đầy đủ của engine (thiếu sherpa-onnx/ctranslate2/pywebview trong venv thử, và test Windows đỏ có chủ đích theo hợp đồng 2.0.0). Mọi mệnh đề "Đã chứng minh" chỉ liên quan hành vi đúng/sai trên Linux Python 3.13; không có số đo hiệu năng nào được rút ra hay trình bày. Mã tái hiện nằm ở phụ lục A (không commit vào `engine/` hay `ui/`).

## Phụ lục A — mã tái hiện (chạy ngoài cây mã, thư mục tạm của phiên)

Chung: `python3 -m venv V && V/bin/pip install numpy==1.26.4 python-multipart==0.0.32 starlette==1.9.0 fastapi==0.143.0 uvicorn==0.54.0 wsproto==1.3.2 httpx==0.28.1 pytest pyyaml`; các script thêm `sys.path.insert(0, "<repo>/engine")` rồi import mã thật.

**A.1 — tệp tĩnh** (`StaticSite.respond`, trên thư mục tạm có `index.html`, `a.js`, và symlink `link.txt` trỏ ra ngoài). Đường dẫn thử và kết quả (tất cả `None`): `/../secret.txt`, `/%2e%2e/secret.txt`, `/..%2fsecret.txt`, `/a.js/../../secret.txt`, `//secret.txt`, `/./a.js`, `/link.txt`, `/.`, `/a.js\x00.png`, `/..\secret.txt`, `/c:/x`, `/%5c..%5csecret.txt`.

**A.2 — cổng kiểm** (`Guard(token="tok", port=1234)`), `check_full` cho `/session/current`:

```
host evil False | host ok+no token False | host ok+token True | host with port wrong False
origin evil False | origin null False | cross-site False | host trailing dot False | host uppercase True
ws token in query ok: True | ws dup token: False | ws wrong token: False
```

(Host chữ hoa cho qua là đúng vì `host_ok` so `lower()`.)

**A.3 — nhập gói độc hại**: dùng `engine/tests/manage_packs/mp_support.py` (`make_stack`, `make_pack(extra=[...])`) và `ManagePacksService.import_archive`. Kết quả mỗi dòng: lỗi `PackInvalidError` với lý do tương ứng, và "files outside packs/zips: 0". Dòng cuối: `baseline ok -> IMPORTED pk-one | files outside packs/zips: 0`.

**A.4 — đối chiếu nhãn với hợp đồng 1.3.0**: `git show 9e9f46e:.contracts/api_contract.yaml > c130.yaml`; nạp bằng `yaml.safe_load`, đi mọi dict có khóa `address` (61 điểm), lấy khóa `output` làm tập nhãn, so với `Route.labels` của 22 tuyến trong `routes.py`. Kết quả: không dòng lệch (chương trình in `contract endpoints with address: 61`, rồi `done` mà không có `LABEL DIFF`/`NOT IN CONTRACT`).

**A.5 — R1-01**: `Harness()` từ `engine/tests/capture_audio/ca_support.py`; `h.start(start_payload())`; `stream.push(pcm_block(1))` (1 khối được giao); `stream.push(b"\x01\x02\x03")` (buffer lẻ, `mix_to_mono` ném `ValueError`); chờ `mic_lost`; sau đó đẩy thêm `pcm_block(2)`; in ra `streams opened: 1 | chunks before/after: 1 1 | mic_recovered: 0` và `h.router._service._run is not None` là `True`. Kết quả đầy đủ ở mục R1-01.

**A.6 — R1-05**: dựng thân `multipart/form-data` 60 MiB (hai phần `file_name`, `content`) và gọi `body.read_upload(req, 100 MiB)` với `tracemalloc`: in `content bytes: 62914560  peak alloc beyond request body: 2.00x content`; với `Content-Length` vắng và `content` > trần: `BadRequest("multipart part is too large")`.

**A.7 — R1-04**: `Subscriber("c", 200)`; 10 000 lần `push({"seq": i, "subtitle": {"kind": "source_final", "session_id": "s", "segment_id": i}, "notice": None})`; `pending() == 10000`; `push` một bản `source_partial` khi hàng chỉ có câu chốt trả `1` (bị bỏ) và `pending()` vẫn `10000`.
