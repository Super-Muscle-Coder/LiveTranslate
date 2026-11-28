# ===WCA-CHECKPOINT-START===
# workflow: capture_audio
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-28#E033
# last_updated_at: 2026-11-28T12:00:00+07:00
#
# EXPERIENCES:
#   - id: capture_audio-EXP-001
#     content: >
#       Callback PortAudio chỉ put_nowait (data, overflow) vào queue.Queue giới hạn; khi đầy chỉ tăng hai bộ
#       đếm int mà DUY NHẤT callback ghi (khối, khung). Thread nền đọc hai bộ đếm đó, đổi số khung rơi thành
#       số khối (làm tròn lên, tối thiểu 1) rồi cộng vào seq/total/dropped. Cờ input_overflow của một block
#       tính 1 khối rơi. Khối rơi vẫn chiếm số seq (bên nhận thấy chỗ nhảy); khoảng mất thiết bị thì không.
#   - id: capture_audio-EXP-002
#     content: >
#       Canh nhịp tệp: hạn khối i = t0 + i*chunk_ms/1000/realtime_factor (tuyệt đối từ t0), chờ bằng
#       clock.wait(stop_event, phần còn lại); trễ thì giao ngay. Số khung đọc cho khối i tính bằng hiệu của
#       hai số nguyên (i+1)*rate*chunk_ms//1000 - i*rate*chunk_ms//1000 nên không trôi với 44,1 kHz. Hết
#       tệp: process(..., last=True) xả đuôi soxr, đệm 0 khối lẻ cuối, vị trí cuối luồng = số mẫu 16 kHz
#       thật * 1000 // sample_rate (không tính phần đệm).
#   - id: capture_audio-EXP-003
#     content: >
#       Số khối bên nhận thấy khi dừng sau N giây KHÔNG bằng N*1000/chunk_ms: mở luồng thật mất 0,2-0,4 s
#       (MME/WASAPI trên máy phát triển) trước khi khối đầu tới. Tốc độ ổn định đo được 33,3 khối/s. Test
#       phần cứng chờ đủ số khối thay vì ngủ cố định.
#   - id: capture_audio-EXP-004
#     content: >
#       E-011 (căn cứ F-1 audit bản giao 70147a1): sau máy ngủ/thức Windows trả vài giây toàn 0 nên mic_silent
#       đúng lúc, nhưng khi tiếng trở lại không có thông báo nên giao diện giữ cảnh báo quyền sai mãi. Nay
#       _track_digital_silence phát mic_recovered đúng một lần khi khối có mẫu khác 0 đến sau một mic_silent
#       (không phát nếu chưa có mic_silent). _on_device_lost đặt lại _zero_run_ms/_silent_notified để sau khi
#       mở lại chỉ có một mic_recovered (của _try_reopen). Không đổi ngưỡng, mã notice hay tên sự kiện nhật ký.
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       capture_audio qua Routers (start_capture/stop_capture) với backend giả và tệp WAV: 74 test xanh
#       (+1 phần cứng bỏ qua) và 6 test hợp đồng; 12 phép cắn của workflow đều bị bắt.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\capture_audio engine\tests\inspect_audio_input
#       engine\tests\contract\test_capture_audio_contract.py engine\tests\contract\test_inspect_audio_input_contract.py -q
#     result: >
#       136 passed, 2 skipped (3 lần liên tiếp, 23/10/2026); riêng capture_audio 12 lần liên tiếp đều 74 passed.
#     recorded_at: 2026-10-23T10:12:00+07:00
#   - claim: >
#       Micro thật (Windows 11, Realtek Microphone Array) qua CaptureAudioRouter: 101 khối giao trong ~3 s,
#       0 rơi, seq liên tục, mỗi khối đúng chunk_bytes; WASAPI chia sẻ mở được ở 48000 Hz, 1 kênh.
#     how: >
#       $env:LT_HARDWARE_TESTS="1"; engine\.venv\Scripts\python -m pytest
#       engine\tests\capture_audio\test_capture_audio_hardware.py -q
#     result: >
#       MME mặc định: native_sample_rate 44100, chunks_total 101, chunks_dropped 0, không notice, nhật ký
#       device_opened "MME;rate=44100;ch=1". WASAPI "Microphone Array (Realtek(R) Audio)": rate 48000, 33,3
#       khối/s, notice mic_silent (thiết bị trả toàn số 0 trên máy này: có thể micro bị tắt/quyền riêng tư).
#     recorded_at: 2026-10-23T10:09:00+07:00
#
# NOTES:
#   - content: >
#       Quyết định nội bộ (plan C1-C18) đã hiện thực: C1 đầu nhận khối/thông báo gọi từ thread nền; C2 ValueError
#       cho đầu vào sai hình dạng; C3 một lần thu một lúc (409 cả khi đã hết, chưa stop); C4 mở đồng bộ, 424 kèm
#       lý do ngắn không có đường dẫn đầy đủ; C5 stop trả báo cáo rồi quên; C6-C7 đếm khối; C8 micro chọn theo
#       tên + host API, thử 1 kênh rồi min(max,2) kênh trộn trung bình trong int32; C9 tệp WAV 16 bit; C10 mất
#       và mở lại thiết bị (chọn lại theo tên, đặt lại bộ đổi tần); C11 chỉ dùng mã notice đã khai; C12 nhật ký
#       device_opened/device_lost/device_recovered/chunk_dropped (gộp)/source_ended; C17 thread chết báo
#       internal_error. Mọi cấu hình nội bộ ở configs.toml; sample_rate_hz/channels/chunk_ms/sample_format lấy
#       từ cấu hình truyền vào (CaptureAudioConfig.from_values), test dựng từ shared_values.toml.
#     written_at: 2026-10-23
#   - content: >
#       Quyết định ngoài C1-C18: (a) CaptureAudioRouter nhận thêm đối số từ khóa backend/clock/wav_opener/
#       resampler_factory (mặc định là adapter thật) để test thay bản giả; plan để Router tự dựng Service. (b)
#       device_name null + host_api có giá trị: chỉ nhận nếu thiết bị mặc định thuộc host API đó, không thì 424.
#       (c) Nhật ký bọc try/except: lỗi ghi nhật ký không làm sập thu (cảnh báo stderr một lần) — phần việc F1 của
#       E-001 ở phía capture. (d) audio_dropped phát ngay lần đầu rồi giới hạn theo dropped_notice_min_interval_ms;
#       phần đang chờ lúc dừng không phát (chỉ xả nhật ký chunk_dropped). (e) queue_poll_ms và
#       mono_fallback_max_channels thêm vào configs.toml (hằng có tên). (f) requirements.txt: ba dòng ghim; cffi
#       và pycparser do pip kéo theo cho sounddevice, chưa ghim riêng.
#     written_at: 2026-10-23
#   - content: >
#       Việc để lại (đã làm ở E-006, xem engine/main.py build_session_router): ráp Main (đọc audio_pcm_format từ shared_values.toml, dựng CaptureAudioRouter với chunk_sink =
#       recognize_speech.accept_audio_chunk và notice_sink = translate_live.on_capture_notice) ở E-004/E-006;
#       realtime_factor cho replay tốc độ tối đa (B-001/E-006): hiện chỉ nhận số > 0 (số rất lớn chạy gần hết tốc
#       độ); khoảng mất tiếng khi mở lại micro không chiếm seq nên stream_ms của luồng micro không còn bằng thời
#       gian tường (E-006 cần biết).
#     written_at: 2026-10-23
#   - content: >
#       Hạn chế: WASAPI chia sẻ chỉ kiểm trên một máy (Realtek, 48000 Hz, 1 kênh mở được); mất thiết bị thật (rút
#       USB) chưa thử trên phần cứng, chỉ mô phỏng bằng backend giả. Đồng hồ Windows bước 15,6 ms: test đồng hồ thật
#       dùng dung sai rộng. numpy 1.26.4 + soxr 1.1.0 + sounddevice 0.5.6 chạy cùng nhau; chưa kiểm cùng sherpa-onnx
#       và ctranslate2 (E-004/E-005 kiểm).
#     written_at: 2026-10-23
#   - content: >
#       E-033 (2026-11-28): sửa câu lỗi thời hoặc sai đường dẫn (không đổi mã): ghi chú 'việc để lại' ráp Main đã làm.
#     written_at: 2026-11-28
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import queue
import sys
import threading
import traceback

import numpy as np

from .entities import (
    SOURCE_MICROPHONE,
    CaptureAudioConfig,
    CaptureConflict,
    CaptureNotFound,
    DeviceInfo,
    DeviceUnavailable,
    make_chunk,
    make_notice,
    make_report,
)

LABEL_OK = 200
STAGE_CAPTURE = "capture"


def select_input_device(devices: list[DeviceInfo], name: str | None, host_api: str | None) -> DeviceInfo:
    """Chọn theo tên + host API khớp chính xác, không theo số thứ tự (C8)."""
    default = next((d for d in devices if d.is_default), None)
    if name is None:
        if default is None:
            raise DeviceUnavailable("no default input device")
        if host_api is not None and default.host_api != host_api:
            raise DeviceUnavailable("default input device uses a different host api")
        return default
    candidates = [d for d in devices if d.name == name]
    if host_api is not None:
        candidates = [d for d in candidates if d.host_api == host_api]
    elif default is not None:
        candidates.sort(key=lambda d: d.host_api != default.host_api)
    if not candidates:
        raise DeviceUnavailable("input device not found")
    return candidates[0]


def mix_to_mono(data: bytes, channels: int) -> np.ndarray:
    """Trộn kênh bằng trung bình trong int32 (không cắt kênh trái, không tràn)."""
    samples = np.frombuffer(data, dtype="<i2")
    if channels == 1:
        return samples.astype(np.int16)
    usable = len(samples) // channels * channels
    wide = samples[:usable].reshape(-1, channels).astype(np.int32)
    return ((wide.sum(axis=1) + channels // 2) // channels).astype(np.int16)


class CaptureAudioService:
    def __init__(self, config: CaptureAudioConfig, event_log, chunk_sink, notice_sink, backend, clock, wav_opener, resampler_factory):
        self._config = config
        self._event_log = event_log
        self._chunk_sink = chunk_sink
        self._notice_sink = notice_sink
        self._backend = backend
        self._clock = clock
        self._wav_opener = wav_opener
        self._resampler_factory = resampler_factory
        self._lock = threading.Lock()
        self._run: _Run | None = None

    def start(self, session_id: str, source: dict) -> None:
        with self._lock:
            if self._run is not None:
                raise CaptureConflict("a capture is already active")
            run = _Run(self, session_id, source)
            run.open()
            run.begin()
            self._run = run

    def stop(self, session_id: str) -> dict:
        with self._lock:
            run = self._run
            if run is None or run.session_id != session_id:
                raise CaptureNotFound("no such capture")
            report = run.finish()
            self._run = None
            return report


class _Run:
    """Một lần thu: nguồn, thread nền, cắt khối, đếm, thông báo, nhật ký."""

    def __init__(self, service: CaptureAudioService, session_id: str, source: dict):
        self._svc = service
        self._cfg = service._config
        self._clock = service._clock
        self.session_id = session_id
        self._source = source
        self._is_mic = source["kind"] == SOURCE_MICROPHONE
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._seq = 0
        self._total = 0
        self._dropped = 0
        self._samples_out = 0
        self._buffer = bytearray()
        self._warned: set[str] = set()
        self._native_rate = 0
        self._channels = 1
        self._resampler = None
        self._stream = None
        self._device_label = ""
        self._wav = None
        # Chỉ callback PortAudio ghi hai bộ đếm này (một người ghi); thread nền chỉ đọc.
        self._queue: queue.Queue = queue.Queue(maxsize=self._cfg.queue_max_blocks)
        self._cb_dropped_blocks = 0
        self._cb_dropped_frames = 0
        self._seen_dropped_blocks = 0
        self._seen_dropped_frames = 0
        self._pending_notice_drops = 0
        self._pending_log_drops = 0
        self._last_notice_at: float | None = None
        self._last_log_at: float | None = None
        self._zero_run_ms = 0.0
        self._silent_notified = False

    # ---------- mở nguồn (đồng bộ trong start_capture) ----------
    def open(self) -> None:
        if self._is_mic:
            self._open_microphone()
        else:
            self._open_file()

    def _open_microphone(self) -> None:
        cfg = self._cfg
        devices = self._svc._backend.list_input_devices()
        device = select_input_device(devices, self._source["device_name"], self._source["host_api"])
        rate = int(round(device.default_samplerate))
        candidates = [1]
        if device.max_input_channels > 1:
            candidates.append(min(device.max_input_channels, cfg.mono_fallback_max_channels))
        last_error: DeviceUnavailable | None = None
        for channels in dict.fromkeys(candidates):
            try:
                stream = self._svc._backend.open_input(
                    device.index, rate, channels, rate * cfg.callback_block_ms // 1000, self._on_block
                )
            except DeviceUnavailable as exc:
                last_error = exc
                continue
            self._stream = stream
            self._channels = channels
            self._native_rate = rate
            self._device_label = f"{device.host_api};rate={rate};ch={channels}"
            self._resampler = self._svc._resampler_factory(rate, cfg.sample_rate_hz, cfg.resampler_quality)
            return
        raise last_error

    def _open_file(self) -> None:
        cfg = self._cfg
        self._wav = self._svc._wav_opener(self._source["file_path"])
        self._native_rate = self._wav.sample_rate
        self._channels = self._wav.channels
        self._device_label = f"file;rate={self._native_rate};ch={self._channels}"
        self._resampler = self._svc._resampler_factory(self._native_rate, cfg.sample_rate_hz, cfg.resampler_quality)

    def begin(self) -> None:
        target = self._mic_loop if self._is_mic else self._file_loop
        self._thread = threading.Thread(target=self._thread_main, args=(target,), name=f"capture-{self.session_id}", daemon=True)
        self._thread.start()

    # ---------- callback PortAudio: chỉ put_nowait ----------
    def _on_block(self, data: bytes, frames: int, overflow: bool) -> None:
        try:
            self._queue.put_nowait((data, overflow))
        except queue.Full:
            self._cb_dropped_blocks += 1
            self._cb_dropped_frames += frames

    # ---------- thread nền ----------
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

    def _cleanup(self) -> None:
        if self._stream is not None:
            self._stream.close()
            self._stream = None
        if self._wav is not None:
            self._wav.close()
            self._wav = None
        self._report_drops(final=True)

    def _check_low_quality(self) -> None:
        if self._native_rate <= self._cfg.low_quality_native_rate_hz:
            self._notice("low_quality_microphone", f"native_rate={self._native_rate}")

    # --- micro ---
    def _mic_loop(self) -> None:
        poll_s = self._cfg.queue_poll_ms / 1000
        while not self._stop.is_set():
            if self._stream is None:
                self._try_reopen()
                continue
            try:
                item = self._queue.get(timeout=poll_s)
            except queue.Empty:
                item = None
            self._collect_callback_drops()
            if item is not None:
                self._process_mic_block(*item)
            elif not self._stream.active:
                self._on_device_lost()
            self._report_drops()

    def _process_mic_block(self, data: bytes, overflow: bool) -> None:
        self._track_digital_silence(data)
        if overflow:
            self._register_gap(1)
        self._feed(self._resampler.process(mix_to_mono(data, self._channels)))

    def _track_digital_silence(self, data: bytes) -> None:
        if np.frombuffer(data, dtype="<i2").any():
            was_silent = self._silent_notified
            self._zero_run_ms = 0.0
            self._silent_notified = False
            if was_silent:
                self._notice("mic_recovered", None)
            return
        frames = len(data) // (2 * self._channels)
        self._zero_run_ms += frames * 1000 / self._native_rate
        if self._zero_run_ms >= self._cfg.digital_silence_notice_ms and not self._silent_notified:
            self._silent_notified = True
            self._notice("mic_silent", None)

    def _on_device_lost(self) -> None:
        # Đường mở lại đã phát mic_recovered; không để đường im lặng phát thêm lần hai (E-011).
        self._zero_run_ms = 0.0
        self._silent_notified = False
        self._notice("mic_lost", None)
        self._log("device_lost")
        self._stream.close()
        self._stream = None
        while True:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def _try_reopen(self) -> None:
        if self._clock.wait(self._stop, self._cfg.reopen_interval_ms / 1000):
            return
        try:
            self._open_microphone()
        except DeviceUnavailable:
            return
        self._log("device_recovered", detail=self._device_label)
        self._notice("mic_recovered", None)
        self._check_low_quality()

    # --- tệp ---
    def _file_loop(self) -> None:
        cfg = self._cfg
        rate = self._native_rate
        factor = self._source["realtime_factor"]
        frame_bytes = 2 * self._channels
        t0 = self._clock.now()
        index = 0
        while True:
            remaining = t0 + index * cfg.chunk_ms / 1000 / factor - self._clock.now()
            if remaining > 0:
                if self._clock.wait(self._stop, remaining):
                    return
            elif self._stop.is_set():
                return
            wanted = (index + 1) * rate * cfg.chunk_ms // 1000 - index * rate * cfg.chunk_ms // 1000
            data = self._wav.read(wanted)
            got = len(data) // frame_bytes
            eof = got < wanted
            out = self._resampler.process(mix_to_mono(data[: got * frame_bytes], self._channels), last=eof)
            self._feed(out)
            if eof:
                break
            index += 1
        self._flush_padded_tail()
        end_ms = self._samples_out * 1000 // cfg.sample_rate_hz
        self._log("source_ended", stream_ms=end_ms)
        self._notice("source_ended", None, stream_ms=end_ms)

    def _flush_padded_tail(self) -> None:
        if self._buffer:
            self._buffer.extend(bytes(self._cfg.chunk_bytes - len(self._buffer)))
            self._cut_chunks()

    # ---------- cắt khối, giao, đếm ----------
    def _feed(self, samples: np.ndarray) -> None:
        self._samples_out += len(samples)
        self._buffer.extend(samples.astype("<i2", copy=False).tobytes())
        self._cut_chunks()

    def _cut_chunks(self) -> None:
        size = self._cfg.chunk_bytes
        while len(self._buffer) >= size:
            pcm = bytes(self._buffer[:size])
            del self._buffer[:size]
            self._deliver(pcm)

    def _deliver(self, pcm: bytes) -> None:
        chunk = make_chunk(self.session_id, self._seq, self._cfg.chunk_ms, pcm)
        accepted = self._call_chunk_sink(chunk)
        self._seq += 1
        self._total += 1
        if not accepted:
            self._dropped += 1
            self._note_dropped(1)

    def _call_chunk_sink(self, chunk: dict) -> bool:
        try:
            result = self._svc._chunk_sink(chunk)
        except Exception:
            self._warn_once("chunk_sink")
            return False
        return not (isinstance(result, tuple) and result and result[0] != LABEL_OK)

    def _register_gap(self, count: int) -> None:
        """Khối rơi trước khi tới đầu nhận: vẫn chiếm số seq để bên nhận thấy chỗ nhảy (C7)."""
        self._seq += count
        self._total += count
        self._dropped += count
        self._note_dropped(count)

    def _collect_callback_drops(self) -> None:
        blocks, frames = self._cb_dropped_blocks, self._cb_dropped_frames
        if blocks == self._seen_dropped_blocks:
            return
        lost_frames = frames - self._seen_dropped_frames
        self._seen_dropped_blocks, self._seen_dropped_frames = blocks, frames
        per_chunk = self._native_rate * self._cfg.samples_per_chunk
        self._register_gap(max(1, -(-lost_frames * self._cfg.sample_rate_hz // per_chunk)))

    def _note_dropped(self, count: int) -> None:
        self._pending_notice_drops += count
        self._pending_log_drops += count
        self._report_drops()

    def _report_drops(self, final: bool = False) -> None:
        cfg = self._cfg
        now = self._clock.now()
        if not final and self._pending_notice_drops and (
            self._last_notice_at is None or now - self._last_notice_at >= cfg.dropped_notice_min_interval_ms / 1000
        ):
            self._notice("audio_dropped", str(self._pending_notice_drops))
            self._pending_notice_drops = 0
            self._last_notice_at = now
        if self._pending_log_drops and (
            final or self._last_log_at is None or now - self._last_log_at >= cfg.drop_log_interval_ms / 1000
        ):
            self._log("chunk_dropped", count=self._pending_log_drops)
            self._pending_log_drops = 0
            self._last_log_at = now

    # ---------- thông báo và nhật ký ----------
    def _notice(self, code: str, detail: str | None, stream_ms: int | None = None) -> None:
        position = self._seq * self._cfg.chunk_ms if stream_ms is None else stream_ms
        try:
            self._svc._notice_sink(make_notice(self.session_id, code, detail, position))
        except Exception:
            self._warn_once(f"notice_sink:{code}")

    def _log(self, event: str, *, detail: str | None = None, count: int | None = None, stream_ms: int | None = None) -> None:
        try:
            self._svc._event_log.emit(
                STAGE_CAPTURE, event, session_id=self.session_id, detail=detail, count=count, stream_ms=stream_ms
            )
        except Exception:
            self._warn_once("event_log")

    def _warn_once(self, key: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            print(f"capture_audio: {key} failed:", file=sys.stderr)
            traceback.print_exc(file=sys.stderr)

    # ---------- dừng ----------
    def finish(self) -> dict:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(self._cfg.stop_join_timeout_ms / 1000)
        return make_report(self.session_id, self._total, self._dropped, self._native_rate)
