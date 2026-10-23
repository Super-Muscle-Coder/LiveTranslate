# ===WCA-CHECKPOINT-START===
# workflow: recognize_speech
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-23#004
# last_updated_at: 2026-10-23T15:30:00+07:00
#
# EXPERIENCES:
#   - id: recognize_speech-EXP-001
#     content: >
#       Luôn truyền model_type="" khi gọi OfflineRecognizer.from_transducer (hằng AUTO_MODEL_TYPE ở adapters):
#       mặc định 'transducer' của thư viện làm mô hình NeMo hủy cả tiến trình ở C++, không bắt được. Có hai test
#       khóa đối số (adapter gọi trực tiếp và đường mặc định qua Router với sherpa-onnx giả).
#   - id: recognize_speech-EXP-002
#     content: >
#       Vị trí là mẫu tuyệt đối = stream_ms * 16. Luồng nền đặt khối theo stream_ms: khoảng trống (khối rơi ở
#       capture_audio) được chèn số 0 cho cả bộ đệm riêng lẫn VAD; khối có vị trí lùi hoặc lặp bị bỏ. Mẫu đưa vào
#       mô hình luôn lấy từ SampleBuffer theo ranh giới, VAD chỉ cho ranh giới (front.start, front.start+len).
#   - id: recognize_speech-EXP-003
#     content: >
#       Với VAD thật, is_speech_detected() thành False cùng bước với lúc front xuất hiện, nên mỗi bước xử lý
#       lấy các đoạn hoàn tất trước rồi mới xét is_speech. VAD thật báo đang nói khoảng 0,3 s sau điểm bắt đầu
#       và current_segment.start là điểm bắt đầu thật; max_speech_duration không cắt cứng nên cắt cưỡng bức là của workflow.
#   - id: recognize_speech-EXP-004
#     content: >
#       Khoảng chữ tạm tính theo thời gian âm thanh (mẫu đã nhận), không theo đồng hồ tường: next_due = mẫu hiện tại +
#       kẹp(2 x thời gian giải mã, min, max). Test dùng đồng hồ giả chỉ chạy khi mô hình giả "giải mã" nên mọi khoảng
#       cách đều xác định (300, 420, 810 ms với khối 30 ms).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test không cần mô hình của recognize_speech xanh, ổn định qua ba lần chạy liên tiếp (gồm test hợp đồng và
#       test_contract_config sau khi cập nhật shared_values.toml 1.1.0).
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\recognize_speech engine\tests\contract\test_recognize_speech_contract.py
#       engine\tests\contract\test_contract_config.py -q
#     result: >
#       96 passed, 5 skipped (5 test mô hình thật bị bỏ qua khi thiếu LT_MODELS_DIR), 3 lần liên tiếp, 23/10/2026.
#     recorded_at: 2026-10-23T15:20:00+07:00
#   - claim: >
#       Với mô hình thật (Silero VAD + gói nhận dạng tiếng Việt + gói tiếng Anh kiểu NeMo qua sherpa-onnx 1.13.8, numpy 1.26.4, Windows 11, CPU):
#       ghép ba tệp test_wavs của gói tiếng Việt cách nhau 1 s lặng cho đúng 3 câu chốt đúng chữ; gói NeMo nạp được xen kẽ
#       gói Việt -> gói NeMo -> gói Việt trong một tiến trình mà không bị hủy.
#     how: >
#       $env:LT_MODELS_DIR="E:\LiveTranslate_models"; engine\.venv\Scripts\python -m pytest
#       engine\tests\recognize_speech\test_real_models.py -m models -s -q
#     result: >
#       5 passed trong 35 s. Gói Việt: (1, 70-3678 ms, "Rồi cũng hỗ trợ cho lâu lâu cũng cho gạo cho này kia."),
#       (2, 5030-6942, "Những nơi đã khống chế được căn bệnh."), (3, 8294-9822, "Âm lượng tivi giảm."). Gói NeMo: hai câu,
#       câu đầu "Well, I don't wish to see it any more, observed Phoebe, turning away her eyes." (518-4478 ms).
#       Chữ tạm 12 lần trên câu dài nhất, chữ tạm cuối khớp câu chốt.
#     recorded_at: 2026-10-23T15:25:00+07:00
#   - claim: >
#       Mười phép cắn (8 của plan + 2 thêm) đều bị test bắt.
#     how: >
#       Sửa tạm một dòng trong workflow, chạy engine\tests\recognize_speech và test hợp đồng với -x, khôi phục tệp, chạy lại xanh.
#     result: >
#       M1 bỏ model_type="" đỏ; M2 start lấy lúc VAD báo đỏ; M3 không chèn số 0 đỏ; M4a bỏ kẹp đỏ; M4b "<=" thay "<" ở
#       lịch chữ tạm đỏ; M5 giải mã trong accept_audio đỏ; M6 ghi text khi log_text=false đỏ; M7 cắt ở cuối cửa sổ đỏ;
#       X1 end lấy lúc VAD báo đỏ; X2 không bỏ khối lặp đỏ. Sau khôi phục: 96 passed, 5 skipped.
#     recorded_at: 2026-10-23T15:28:00+07:00
#
# NOTES:
#   - content: >
#       Quyết định R1-R15 của plan đã hiện thực nguyên văn. Điểm chọn thêm: R7 "common prefix" của partial_revised.count
#       tính theo tiền tố chung thô (len(trước) - tiền tố chung), không theo tiền tố đã lùi về khoảng trắng; R9 điểm cắt là
#       ĐẦU khung 30 ms năng lượng thấp nhất (khung đầu tiên nếu bằng nhau), cửa sổ không nhỏ hơn đầu đoạn; R5 chỉ số mẫu
#       tính theo stream_ms (không theo seq) nên khối có seq nhảy nhưng stream_ms nhất quán vẫn khớp.
#     written_at: 2026-10-23
#   - content: >
#       Quyết định ngoài R1-R15: (a) RecognizeSpeechRouter nhận thêm đối số từ khóa vad_factory (cạnh model_factory và
#       clock) để test thay VAD giả; chữ ký factory: model_factory(pack, required_files, num_threads, config),
#       vad_factory(pack, required_files, config). (b) Hằng có tên mới ở configs.toml: queue_poll_ms, vad_threshold,
#       vad_window_size, vad_buffer_seconds, partial_interval_factor (2.0), min_decode_ms (100, đoạn ngắn hơn không đưa vào
#       mô hình), forced_cut_frame_ms, sentence_final_marks, decoding_method, session_id_pattern. (c) Nếu VAD báo hết nói
#       mà không có đoạn hoàn tất (đoạn bị VAD bỏ), đoạn mở được chốt tại cuối âm thanh đã nhận. (d) Lỗi ghi nhật ký hoặc
#       ngoại lệ từ đầu nhận được bắt, cảnh báo stderr một lần mỗi loại, không làm chết luồng. (e) Chữ tạm trùng hệt
#       chữ tạm trước vẫn được phát (update_index tăng); bên nhận tự gộp nếu cần. (f) Phạm vi lỗi ValueError của Routers
#       gồm cả enum sai của pack_runtime_info; 422 chỉ cho nghĩa (kind/engine_type/commit_mode/ngôn ngữ/tệp/nạp mô hình).
#       (g) tests/recognize_speech/conftest.py đăng ký marker "models"; test hợp đồng chèn tests/recognize_speech vào
#       sys.path để dùng rs_support (không sửa pytest.ini).
#     written_at: 2026-10-23
#   - content: >
#       Số tham khảo (KHÔNG phải số đo chính thức: không giới hạn nhân, không tải nền, 2 luồng, máy phát triển): thời gian
#       giải mã trung vị mỗi câu chốt trên máy này, gói Việt 78 ms (3 câu 1,5-3,7 s), gói NeMo 500 ms (2 câu 2-4 s).
#       Nạp gói Việt ~3,8 s lần đầu (thăm dò). sherpa-onnx 1.13.8 + sherpa-onnx-core 1.13.8 + numpy 1.26.4 cùng sounddevice
#       0.5.6 và soxr 1.1.0 import được trên Windows 11 / Python 3.11; hành vi VAD trên Windows khớp Sự thật 6 của plan.
#     written_at: 2026-10-23
#   - content: >
#       Cần từ làn khác (E-006, Main): ráp recognize_speech trong engine/main.py: trao event_log, ba đầu nhận
#       (TranslateLiveRouter.on_partial_segment, on_final_segment, on_recognition_failure), config dựng bằng
#       RecognizeSpeechConfig.from_values(audio_pcm_format, pack_file_layouts, read_workflow_configs()) từ
#       shared_values.toml; capture_audio.chunk_sink = RecognizeSpeechRouter.accept_audio (bọc để gỡ nhãn); mã 409 từ
#       accept_audio là "khối rơi" ở phía capture. Chặn: việc ráp end-to-end (E-006). Giới hạn: một lần nhận dạng một lúc;
#       sherpa_streaming chưa có adapter (422); tệp WAV thật chỉ kiểm bằng test_wavs của nhà phát hành (một giọng).
#     written_at: 2026-10-23
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import queue
import sys
import threading
import traceback
from collections import OrderedDict

import numpy as np

from .adapters import missing_files
from .entities import (
    ENGINE_SILERO_VAD,
    KIND_ASR,
    KIND_VAD,
    MODE_FINAL_ONLY,
    MODE_SEGMENT_REDECODE,
    SUPPORTED_ASR_ENGINES,
    PackInvalid,
    PackRuntimeInfo,
    RecognitionBegin,
    RecognitionConflict,
    RecognitionNotFound,
    RecognizeSpeechConfig,
    SampleBuffer,
    clamp,
    common_prefix_length,
    find_cut_point,
    make_failure,
    make_final,
    make_partial,
    normalize_text,
    stable_prefix_length,
)

STAGE_PACK = "pack"
STAGE_VAD = "vad"
STAGE_ASR = "asr"
STAGE_COMMIT = "commit"
PCM_DTYPE = "<i2"
PCM_FULL_SCALE = 32768.0
MS_PER_SECOND = 1000.0


def _warn(message: str) -> None:
    print(f"recognize_speech: {message}", file=sys.stderr)


class RecognizeSpeechService:
    def __init__(self, config: RecognizeSpeechConfig, event_log, partial_sink, final_sink, failure_sink,
                 model_factory, vad_factory, clock):
        self._config = config
        self._event_log = event_log
        self._partial_sink = partial_sink
        self._final_sink = final_sink
        self._failure_sink = failure_sink
        self._model_factory = model_factory
        self._vad_factory = vad_factory
        self._clock = clock
        self._lock = threading.Lock()
        self._run: _Run | None = None
        self._models: OrderedDict = OrderedDict()
        self._warned: set[str] = set()

    # ---- ba điểm giao tiếp ----

    def begin(self, request: RecognitionBegin) -> None:
        with self._lock:
            if self._run is not None:
                raise RecognitionConflict("a recognition is already active")
            self._check_packs(request)
            asr_files = self._config.pack_file_layouts[request.asr_pack.engine_type]["required_files"]
            vad_files = self._config.pack_file_layouts[ENGINE_SILERO_VAD]["required_files"]
            model = self._load_model(request, asr_files)
            try:
                vad = self._vad_factory(request.vad_pack, vad_files, self._config)
            except PackInvalid:
                raise
            except Exception as exc:
                raise PackInvalid(f"cannot create vad: {type(exc).__name__}") from exc
            run = _Run(self, request, model, vad)
            run.start()
            self._run = run

    def accept(self, session_id: str, seq: int, stream_ms: int, pcm: bytes) -> None:
        arrival = self._clock.now()
        with self._lock:
            run = self._run
            if run is None or run.session_id != session_id:
                raise RecognitionConflict("no active recognition for this session")
            if run.failed:
                raise RecognitionConflict("recognition has failed")
            if run.closing:
                raise RecognitionConflict("recognition is ending")
        try:
            run.queue.put((seq, stream_ms, pcm, arrival), timeout=self._config.accept_block_timeout_ms / MS_PER_SECOND)
        except queue.Full:
            raise RecognitionConflict("recognition backlog full") from None

    def end(self, session_id: str) -> None:
        with self._lock:
            run = self._run
            if run is None or run.session_id != session_id or run.closing:
                raise RecognitionNotFound("no such recognition")
            run.closing = True
        run.join(self._config.end_join_timeout_ms / MS_PER_SECOND)
        with self._lock:
            if self._run is run:
                self._run = None

    # ---- nội bộ ----

    def _check_packs(self, request: RecognitionBegin) -> None:
        vad, asr = request.vad_pack, request.asr_pack
        if vad.kind != KIND_VAD or vad.engine_type != ENGINE_SILERO_VAD:
            raise PackInvalid("vad_pack must be a vad pack of a supported engine_type")
        if asr.kind != KIND_ASR:
            raise PackInvalid("asr_pack must be an asr pack")
        if asr.engine_type not in SUPPORTED_ASR_ENGINES:
            raise PackInvalid("engine_type not supported by this engine")
        if asr.commit_mode not in (MODE_SEGMENT_REDECODE, MODE_FINAL_ONLY):
            raise PackInvalid("commit_mode not supported by this engine")
        if request.language not in asr.languages:
            raise PackInvalid("language is not offered by the asr pack")
        for pack, engine_type in ((vad, vad.engine_type), (asr, asr.engine_type)):
            layout = self._config.pack_file_layouts.get(engine_type)
            if layout is None:
                raise PackInvalid("no file layout for engine_type")
            missing = missing_files(pack.files_dir, layout["required_files"])
            if missing:
                raise PackInvalid(f"missing file: {missing[0]}")

    def _load_model(self, request: RecognitionBegin, required_files: list[str]):
        pack = request.asr_pack
        threads = request.tuning.asr_threads
        key = (pack.pack_id, pack.version, pack.files_dir, threads)
        if key in self._models:
            self._models.move_to_end(key)
            return self._models[key]
        started = self._clock.now()
        try:
            model = self._model_factory(pack, required_files, threads, self._config)
        except PackInvalid:
            raise
        except Exception as exc:
            raise PackInvalid(f"cannot load model: {type(exc).__name__}") from exc
        self._models[key] = model
        while len(self._models) > self._config.model_cache_max:
            self._models.popitem(last=False)
        self.log(request.session_id, STAGE_PACK, "pack_loaded", detail=f"{pack.pack_id}@{pack.version}",
                 value_ms=(self._clock.now() - started) * MS_PER_SECOND)
        return model

    def log(self, session_id: str, stage: str, event: str, **fields) -> None:
        try:
            self._event_log.emit(stage, event, session_id=session_id, **fields)
        except Exception as exc:
            self.warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")

    def deliver(self, kind: str, sink, payload: dict) -> None:
        try:
            sink(payload)
        except Exception as exc:
            self.warn_once(kind, f"{kind} sink raised {type(exc).__name__}; further errors are silent")

    def warn_once(self, key: str, message: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            _warn(message)

    @property
    def config(self) -> RecognizeSpeechConfig:
        return self._config

    @property
    def clock(self):
        return self._clock

    @property
    def partial_sink(self):
        return self._partial_sink

    @property
    def final_sink(self):
        return self._final_sink

    @property
    def failure_sink(self):
        return self._failure_sink


class _Open:
    """Đoạn nói đang mở: vị trí đầu (mẫu tuyệt đối) và trạng thái chữ tạm."""

    def __init__(self, start: int, next_due: int):
        self.start = start
        self.next_due = next_due
        self.segment_id: int | None = None
        self.update_index = 0
        self.last_text: str | None = None


class _Run:
    """Một lần nhận dạng: hàng đợi, luồng nền, bộ đệm mẫu, VAD, đoạn đang mở."""

    def __init__(self, service: RecognizeSpeechService, request: RecognitionBegin, model, vad):
        self._svc = service
        self._cfg = service.config
        self._clock = service.clock
        self.session_id = request.session_id
        self._language = request.language
        self._needs_punctuation = request.asr_pack.needs_punctuation
        self._log_text = request.log_text
        self._tuning = request.tuning
        self._partials = request.tuning.partials_enabled and request.asr_pack.commit_mode == MODE_SEGMENT_REDECODE
        self._model = model
        self._vad = vad
        self.queue: queue.Queue = queue.Queue(maxsize=self._cfg.audio_queue_max_chunks)
        self.failed = False
        self.closing = False
        self._buffer = SampleBuffer(self._cfg.ms_to_samples(self._cfg.audio_buffer_ms))
        self._open: _Open | None = None
        self._next_segment_id = 1
        self._last_end_ms: int | None = None
        self._thread = threading.Thread(target=self._work, name=f"recognize-speech-{self.session_id}", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def join(self, timeout_s: float) -> None:
        self._thread.join(timeout_s)
        if self._thread.is_alive():
            _warn("recognition thread did not stop within end_join_timeout_ms")

    # ---- luồng nền ----

    def _work(self) -> None:
        poll = self._cfg.queue_poll_ms / MS_PER_SECOND
        try:
            while True:
                try:
                    item = self.queue.get(timeout=poll)
                except queue.Empty:
                    if self.closing:
                        break
                    continue
                self._process(*item)
            self._flush()
        except Exception as exc:
            self._fail(exc)

    def _fail(self, exc: Exception) -> None:
        self.failed = True
        traceback.print_exc(file=sys.stderr)
        self._svc.deliver("failure", self._svc.failure_sink,
                          make_failure(self.session_id, type(exc).__name__, self._last_end_ms))

    def _process(self, seq: int, stream_ms: int, pcm: bytes, arrival: float) -> None:
        cfg = self._cfg
        position = stream_ms * cfg.samples_per_ms
        fed = self._buffer.total
        if position < fed:
            self._svc.warn_once("backwards_chunk", "chunk with seq going backwards or repeated was dropped")
            return
        if position > fed:
            self._feed(np.zeros(position - fed, dtype=np.float32), arrival)
        samples = np.frombuffer(pcm, dtype=PCM_DTYPE).astype(np.float32) / PCM_FULL_SCALE
        self._feed(samples, arrival)
        self._last_end_ms = cfg.samples_to_ms(self._buffer.total)
        self._advance()

    def _feed(self, samples: np.ndarray, arrival: float) -> None:
        self._buffer.append(samples, arrival)
        self._vad.accept(samples)

    def _advance(self) -> None:
        for start, end in self._vad.pop_completed():
            self._on_vad_complete(start, end)
        speaking = self._vad.is_speech()
        if self._open is None and speaking:
            start = self._vad.current_start()
            if start is None:
                start = max(self._buffer.total - self._cfg.samples_per_chunk, 0)
            self._open_segment(start)
        elif self._open is not None and not speaking:
            self._close_open(self._buffer.total)
        if self._open is not None:
            self._maybe_force_cut()
            self._maybe_partial()

    def _flush(self) -> None:
        self._vad.flush()
        for start, end in self._vad.pop_completed():
            self._on_vad_complete(start, end)
        if self._open is not None:
            self._close_open(self._buffer.total)

    # ---- đoạn nói ----

    def _first_due(self, start: int) -> int:
        return start + self._cfg.ms_to_samples(self._tuning.partial_interval_min_ms)

    def _open_segment(self, start: int) -> _Open:
        self._open = _Open(start, self._first_due(start))
        self._svc.log(self.session_id, STAGE_VAD, "speech_start", stream_ms=self._cfg.samples_to_ms(start))
        return self._open

    def _on_vad_complete(self, start: int, end: int) -> None:
        if self._open is None:
            self._open_segment(start)
        self._close_open(end)

    def _close_open(self, end: int) -> None:
        segment = self._open
        end = max(end, segment.start)
        cfg = self._cfg
        self._svc.log(self.session_id, STAGE_VAD, "speech_end", stream_ms=cfg.samples_to_ms(end),
                      value_ms=float(cfg.samples_to_ms(end - segment.start)))
        self._commit(segment, end, forced=False)
        self._open = None

    def _maybe_force_cut(self) -> None:
        cfg = self._cfg
        segment = self._open
        total = self._buffer.total
        if total - segment.start <= cfg.ms_to_samples(cfg.max_segment_ms):
            return
        window_start = max(segment.start, total - cfg.ms_to_samples(cfg.forced_cut_search_ms))
        cut = find_cut_point(self._buffer.get(window_start, total), window_start, cfg.ms_to_samples(cfg.forced_cut_frame_ms))
        if cut <= segment.start:
            return
        self._svc.log(self.session_id, STAGE_VAD, "forced_cut", stream_ms=cfg.samples_to_ms(cut))
        self._commit(segment, cut, forced=True)
        self._open = _Open(cut, self._first_due(cut))

    # ---- chữ tạm (R7) ----

    def _maybe_partial(self) -> None:
        cfg = self._cfg
        segment = self._open
        total = self._buffer.total
        if not self._partials or total < segment.next_due:
            return
        if total - segment.start < cfg.ms_to_samples(cfg.min_decode_ms):
            return
        started = self._clock.now()
        raw = self._model.decode(self._buffer.get(segment.start, total))
        decode_s = self._clock.now() - started
        interval_ms = clamp(cfg.partial_interval_factor * decode_s * MS_PER_SECOND,
                            self._tuning.partial_interval_min_ms, self._tuning.partial_interval_max_ms)
        segment.next_due = total + cfg.ms_to_samples(interval_ms)
        text = normalize_text(raw, self._needs_punctuation, cfg.sentence_final_marks, close_sentence=False)
        if not text:
            return
        if segment.segment_id is None:
            segment.segment_id = self._allocate_segment_id()
        segment.update_index += 1
        previous = segment.last_text
        stable = stable_prefix_length(previous, text)
        start_ms = cfg.samples_to_ms(segment.start)
        self._svc.deliver("partial", self._svc.partial_sink, make_partial(
            self.session_id, segment.segment_id, self._language, text, stable, start_ms, segment.update_index))
        self._svc.log(self.session_id, STAGE_ASR, "partial_emitted", segment_id=segment.segment_id, stream_ms=start_ms,
                      count=segment.update_index, value_ms=self._latency_ms(segment.start),
                      text=text if self._log_text else None)
        if previous:
            lost = len(previous) - common_prefix_length(previous, text)
            if lost > 0:
                self._svc.log(self.session_id, STAGE_COMMIT, "partial_revised", segment_id=segment.segment_id,
                              stream_ms=start_ms, count=lost)
        segment.last_text = text

    # ---- câu chốt (R8) ----

    def _commit(self, segment: _Open, end: int, *, forced: bool) -> None:
        cfg = self._cfg
        raw = ""
        started = self._clock.now()
        if end - segment.start >= cfg.ms_to_samples(cfg.min_decode_ms):
            raw = self._model.decode(self._buffer.get(segment.start, end))
        decode_ms = (self._clock.now() - started) * MS_PER_SECOND
        text = normalize_text(raw, self._needs_punctuation, cfg.sentence_final_marks, close_sentence=True)
        if segment.segment_id is None:
            if not text:
                return
            segment.segment_id = self._allocate_segment_id()
        start_ms, end_ms = cfg.samples_to_ms(segment.start), cfg.samples_to_ms(end)
        self._svc.deliver("final", self._svc.final_sink, make_final(
            self.session_id, segment.segment_id, self._language, text, start_ms, end_ms, forced))
        self._svc.log(self.session_id, STAGE_ASR, "final_emitted", segment_id=segment.segment_id, stream_ms=end_ms,
                      value_ms=self._latency_ms(min(end, self._buffer.total - 1)), detail=f"decode_ms={decode_ms:.1f}",
                      text=text if self._log_text else None)

    def _allocate_segment_id(self) -> int:
        segment_id = self._next_segment_id
        self._next_segment_id += 1
        return segment_id

    def _latency_ms(self, position: int) -> float | None:
        arrival = self._buffer.arrival_of(position)
        if arrival is None:
            return None
        return max((self._clock.now() - arrival) * MS_PER_SECOND, 0.0)
