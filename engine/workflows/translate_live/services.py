# ===WCA-CHECKPOINT-START===
# workflow: translate_live
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-23#006
# last_updated_at: 2026-10-23T18:35:00+07:00
#
# EXPERIENCES:
#   - id: translate_live-EXP-001
#     content: >
#       Không bao giờ dừng phiên trên luồng đang được gọi từ capture_audio hay recognize_speech: end_recognition và
#       stop_capture chờ (join) chính luồng đó nên dừng đồng bộ sẽ treo. Mọi lần dừng tự động (source_ended, lỗi nhận
#       dạng, lỗi dịch) đi qua _spawn_stop (luồng daemon riêng, tên translate-live-stop-<mã phiên>). Test khóa bằng luồng
#       nhận dạng giả mà end_recognition giả chờ nó, và khẳng định stop_capture/end_recognition chạy trên luồng khác.
#   - id: translate_live-EXP-002
#     content: >
#       Thứ tự dừng: stop_capture -> end_recognition (xả câu cuối, các câu chốt vẫn vào hàng đợi dịch) -> accepting=False
#       -> chờ luồng dịch xả (tối đa drain_timeout_ms) -> end_translation -> session_end -> end_session. Sau
#       end_recognition chữ nhận dạng bị từ chối (409) nhưng thông báo thu âm còn nhận tới khi phiên ENDED.
#   - id: translate_live-EXP-003
#     content: >
#       Dừng idempotent: stop_lock cho mỗi phiên, người đến sau nhận lại tóm tắt của người đến trước. _stop chờ session.ready
#       (bắt đầu xong hoặc hoàn tác xong) nên source_ended tới giữa lúc start_capture vẫn dừng sau khi bắt đầu xong. Cờ
#       failing (lỗi dịch/nhận dạng) thắng mọi lý do dừng khác: ended_reason luôn là 'error' kèm ERR_INTERNAL.
#   - id: translate_live-EXP-004
#     content: >
#       Vòng chờ phiên tệp dùng done.wait(wait_poll_ms) theo nhịp chứ không wait() không hạn: trên Windows chờ vô hạn không
#       bị Ctrl+C ngắt. KeyboardInterrupt trong vòng chờ dừng phiên (user_stop, đúng thứ tự) rồi ném lại cho Main in
#       ERR_INTERNAL "interrupted".
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test của làn translate_live xanh, ổn định, và 21 phép cắn đều bị bắt.
#     how: >
#       engine\.venv\Scripts\python -m pytest engine\tests\translate_live engine\tests\publish_subtitles engine\tests\main
#       engine\tests\contract\test_translate_live_contract.py engine\tests\contract\test_publish_subtitles_contract.py -q
#     result: >
#       192 passed, 3 lần liên tiếp (23/10/2026). Phép cắn (kịch bản mutate.py trong scratchpad): dịch trên luồng nhận dạng,
#       đảo thứ tự dừng (hai kiểu), không chờ xả hàng đợi dịch, begin_translation ở chế độ chỉ phụ đề, thiếu engine_version=,
#       dừng đồng bộ trong on_recognition_failure, không ghi session_end, rollback không đóng nhật ký, đếm câu rỗng, nhận sự
#       kiện phiên khác, source_ended không dừng, không giữ tóm tắt, vẫn nhận chữ sau end_recognition, lỗi dịch không dừng:
#       đều đỏ (phép "vẫn nhận chữ sau end_recognition" sống sót lần đầu nên đã thêm test).
#     recorded_at: 2026-10-23T18:32:00+07:00
#   - claim: >
#       Đầu-cuối thật qua engine replay (4 phép, gói thật vad-silero, asr-vi-zipformer, asr-en-parakeet, mt-envit5): vi->en,
#       vi->vi (chỉ phụ đề), log_text=false, en->vi.
#     how: >
#       $env:LT_PACKS_DIR="E:\LiveTranslate_models\packs"; $env:LT_MODELS_DIR="E:\LiveTranslate_models"
#       engine\.venv\Scripts\python -m pytest engine\tests\e2e -m e2e -s -q
#     result: >
#       4 passed (~60 s). vi->en: 3 câu chốt đúng chữ, 3 bản dịch, source_ended, 0 khối rơi, audio 14700 ms. vi->vi: 0 bản
#       dịch, không sự kiện khâu mt. log_text=false: mọi text null. en->vi (Parakeet 0.wav): 2 câu chốt, 2 bản dịch.
#     recorded_at: 2026-10-23T18:25:00+07:00
#
# NOTES:
#   - content: >
#       L1-L11 của plan hiện thực. Điểm lệch/chọn thêm: (a) plan nói file_session_request 5 khóa và machine_profile 8 khóa;
#       hợp đồng (đứng trên plan) có 4 và 7 khóa, làm theo hợp đồng (test hợp đồng khóa số khóa). (b) Mọi lời gọi workflow
#       khác nằm ở adapters.Pipeline (nhãn khác 200 -> PortFailure; thân trả về chỉ giữ khóa của hợp đồng; pack_route chỉ giữ
#       khóa pack_runtime_info khi chuyển tiếp). (c) session_ready phát SAU start_capture (đúng chữ plan) nên có thể đứng sau
#       source_ended nếu tệp rất ngắn và nhanh; _stop chờ ready nên thứ tự dừng vẫn đúng. (d) Phiên tệp có tier=none trong
#       session_start.detail và session_started=None (get_session_state: active true, current null). (e) Bản dịch rỗng sau
#       bỏ khoảng trắng không phát và không đếm. (f) Bắt đầu thất bại sau begin_session ghi session_error (detail = mã lỗi)
#       rồi end_session; không ghi session_end. (g) Drain quá hạn: ghi session_error detail=drain_timeout, đặt cancel cho
#       luồng dịch (bản dịch tới muộn bị bỏ). (h) Chữ ký Router: TranslateLiveRouter(config, event_log, ports, *, clock,
#       id_source); ports là PipelinePorts hoặc đối tượng cùng thuộc tính (mỗi cái trả (nhãn, thân)).
#     written_at: 2026-10-23
#   - content: >
#       Số tham khảo (KHÔNG phải số đo chính thức: i5-12450HX 8 nhân/12 luồng, 31,7 GB, Windows 11, không giới hạn nhân, không
#       tải nền, asr_threads=1, mt_threads=2, realtime_factor=1.0, sherpa-onnx 1.13.8, ctranslate2 4.8.3, numpy 1.26.4,
#       Python 3.11.9; vi->en trên ba câu test_wavs, một lần chạy): final_emitted.value_ms trung vị 500, lớn nhất 547;
#       translate_done.value_ms trung vị 94, lớn nhất 125; dứt câu -> bản dịch trong engine (mono_ms message_sent bản dịch
#       trừ mono_ms final_emitted cộng final_emitted.value_ms) trung vị 594, lớn nhất 672 ms (ba giá trị: 672, 594, 579).
#     written_at: 2026-10-23
#   - content: >
#       Cần từ Orchestrator: (1) run_calibration (E-008) và các điểm http/WebSocket (E-007: GET /session/current, POST
#       /session/start, POST /session/stop bọc Router này; subtitle_stream bọc publish_subtitles.subscribe); (2)
#       user_settings.glossary_enabled không tới translate_text (mục backlog hợp đồng 1.2); (3) gói dịch dự phòng (mt_fallback_active)
#       chưa có điểm hợp đồng; (4) Parakeet 0.wav có hai câu nên phép en->vi của plan ("một câu chốt") đo ra hai câu chốt, hai
#       bản dịch; (5) start_session chạy begin_* đồng bộ trên luồng gọi (nạp mô hình vài giây): E-007 nên gọi nó trong luồng
#       riêng của máy chủ.
#     written_at: 2026-10-23
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import copy
import queue
import sys
import threading

from .adapters import PortFailure
from .entities import (
    CAPTURE_NOTICE_LEVELS,
    ENDED_ERROR,
    ENDED_SOURCE,
    ENDED_USER_STOP,
    ERROR_CODE_INTERNAL,
    KIND_FINAL,
    KIND_PARTIAL,
    KIND_TRANSLATION,
    LEVEL_ERROR,
    LEVEL_INFO,
    LEVEL_WARN,
    TIER_NONE,
    MachineProfile,
    NotReady,
    PackRoute,
    SessionConflict,
    SessionNotFound,
    SessionStartRequest,
    SessionTuning,
    TranslateLiveConfig,
    make_display_item,
    make_session_notice,
    make_session_started,
    make_session_summary,
    parse_pack_route,
)

STAGE_SESSION = "session"
STATE_STARTING = "starting"
STATE_RUNNING = "running"
STATE_STOPPING = "stopping"
STATE_ENDED = "ended"
DETAIL_SEPARATOR = ";"
MS_PER_SECOND = 1000.0


def _warn(message: str) -> None:
    print(f"translate_live: {message}", file=sys.stderr)


def _pack_label(pack: dict) -> str:
    return f"{pack['pack_id']}@{pack['version']}"


def _error_detail(exc: BaseException) -> str:
    if isinstance(exc, PortFailure):
        return str(exc.body.get("code") or exc.label)
    return type(exc).__name__


def fit_detail(parts: list[str], limit: int) -> str:
    """Ghép các cặp khóa=giá_trị; giữ phần đầu vừa giới hạn (phần đầu luôn có, kể cả khi dài hơn giới hạn)."""
    kept = [parts[0]]
    for part in parts[1:]:
        if len(DETAIL_SEPARATOR.join(kept + [part])) > limit:
            break
        kept.append(part)
    return DETAIL_SEPARATOR.join(kept)


class _Session:
    """Một phiên: trạng thái, hàng đợi dịch không giới hạn (L5), luồng dịch, bộ đếm."""

    def __init__(self, session_id: str, request: SessionStartRequest, tuning: SessionTuning, tier: str) -> None:
        self.session_id = session_id
        self.request = request
        self.tuning = tuning
        self.tier = tier
        self.state = STATE_STARTING
        self.accepting = True
        self.mt_enabled = False
        self.log_path = ""
        self.started: dict | None = None
        self.summary: dict | None = None
        self.failing = False
        self.final_count = 0
        self.translated_count = 0
        self.lock = threading.Lock()
        self.stop_lock = threading.Lock()
        self.ready = threading.Event()
        self.done = threading.Event()
        self.cancel = threading.Event()
        self.queue: queue.Queue = queue.Queue()
        self.translator: threading.Thread | None = None


class TranslateLiveService:
    def __init__(self, config: TranslateLiveConfig, event_log, pipeline, clock, id_source) -> None:
        self._config = config
        self._events = event_log
        self._pipe = pipeline
        self._clock = clock
        self._ids = id_source
        self._lock = threading.Lock()
        self._profile: MachineProfile | None = None
        self._current: _Session | None = None
        self._last_summary: dict | None = None
        self._warned: set[str] = set()

    # ---- điểm giao tiếp (L9, L10) ----

    def apply_profile(self, profile: MachineProfile) -> None:
        with self._lock:
            self._profile = profile

    def get_state(self) -> dict:
        with self._lock:
            session = self._current
        if session is None or session.state not in (STATE_RUNNING, STATE_STOPPING):
            return {"active": False, "current": None}
        return {"active": True, "current": copy.deepcopy(session.started)}

    def start(self, request: SessionStartRequest) -> dict:
        with self._lock:
            profile = self._profile
        if profile is None:
            raise NotReady("no machine profile")
        session = self._open(request, profile.tuning, profile.tier)
        return copy.deepcopy(session.started)

    def stop(self, session_id: str) -> dict:
        with self._lock:
            session, last = self._current, self._last_summary
        if session is not None and session.session_id == session_id:
            summary = self._stop(session, ENDED_USER_STOP, None)
            if summary is None:
                raise SessionNotFound("session did not start")
        elif last is not None and last["session_id"] == session_id:
            summary = last
        else:
            raise SessionNotFound("no such session")
        with self._lock:
            if self._last_summary is summary:
                self._last_summary = None
        return summary

    def run_file(self, request: SessionStartRequest) -> dict:
        session = self._open(request, request.tuning, TIER_NONE)
        try:
            while not session.done.wait(self._config.wait_poll_ms / MS_PER_SECOND):
                pass
        except KeyboardInterrupt:
            self._stop(session, ENDED_USER_STOP, None)
            raise
        with self._lock:
            if self._last_summary is session.summary:
                self._last_summary = None
        return session.summary

    # ---- đầu nhận từ workflow khác (L7, L8); False = nhãn 409 ----

    def on_partial(self, segment: dict) -> bool:
        session = self._event_session(segment["session_id"], recognition=True)
        if session is None:
            return False
        self._pipe.publish_item(make_display_item(
            session.session_id, KIND_PARTIAL, segment["segment_id"], segment["language"], segment["text"],
            segment["stable_prefix_chars"], segment["start_stream_ms"],
        ))
        return True

    def on_final(self, segment: dict) -> bool:
        session = self._event_session(segment["session_id"], recognition=True)
        if session is None:
            return False
        self._pipe.publish_item(make_display_item(
            session.session_id, KIND_FINAL, segment["segment_id"], segment["language"], segment["text"],
            None, segment["end_stream_ms"],
        ))
        if segment["text"].strip():
            with session.lock:
                session.final_count += 1
            if session.mt_enabled:
                session.queue.put((segment["segment_id"], segment["text"], segment["end_stream_ms"]))
        return True

    def on_capture_notice(self, notice: dict) -> bool:
        session = self._event_session(notice["session_id"], recognition=False)
        if session is None:
            return False
        level = CAPTURE_NOTICE_LEVELS.get(notice["code"], LEVEL_WARN)
        self._pipe.publish_notice(make_session_notice(
            session.session_id, level, notice["code"], notice["detail"], notice["stream_ms"],
        ))
        if notice["code"] == "source_ended" and session.state in (STATE_STARTING, STATE_RUNNING):
            self._spawn_stop(session, ENDED_SOURCE, None)
        return True

    def on_recognition_failure(self, failure: dict) -> bool:
        session = self._event_session(failure["session_id"], recognition=True)
        if session is None:
            return False
        self._fail(session, "recognition_failed", failure["detail"], failure["stream_ms"])
        return True

    # ---- bắt đầu (L3) ----

    def _open(self, request: SessionStartRequest, tuning: SessionTuning, tier: str) -> _Session:
        with self._lock:
            if self._current is not None:
                raise SessionConflict("a session is already active")
            self._last_summary = None
            session = _Session(self._ids.new(), request, tuning, tier)
            self._current = session
        try:
            self._begin(session)
        except BaseException:
            session.accepting = False
            session.state = STATE_ENDED
            with self._lock:
                if self._current is session:
                    self._current = None
            session.ready.set()
            raise
        return session

    def _begin(self, session: _Session) -> None:
        request, tuning, sid = session.request, session.tuning, session.session_id
        route = parse_pack_route(self._pipe.resolve_route(request.direction.as_dict()))
        session.mt_enabled = bool(route.mt_hops)
        undo: list = []
        session.log_path = self._events.begin_session(sid, request.log_text)
        undo.append(self._events.end_session)
        try:
            self._log(session, "session_start", detail=self._start_detail(session, route))
            if session.mt_enabled:
                self._pipe.begin_translation({
                    "session_id": sid, "hops": list(route.mt_hops), "tuning": tuning.as_dict(), "log_text": request.log_text,
                })
                undo.append(lambda: self._pipe.end_translation({"session_id": sid}))
            self._pipe.begin_recognition({
                "session_id": sid, "language": request.direction.source_lang, "vad_pack": route.vad_pack,
                "asr_pack": route.asr_pack, "tuning": tuning.as_dict(), "log_text": request.log_text,
            })
            undo.append(lambda: self._pipe.end_recognition({"session_id": sid}))
            if session.mt_enabled:
                self._start_translator(session)
                undo.append(lambda: self._join_translator(session))
            self._pipe.start_capture({"session_id": sid, "source": request.source.as_dict()})
        except BaseException as exc:
            session.accepting = False
            self._log(session, "session_error", detail=_error_detail(exc))
            for action in reversed(undo):
                try:
                    action()
                except Exception as undo_exc:
                    _warn(f"rollback step failed ({type(undo_exc).__name__})")
            raise
        if session.tier != TIER_NONE:
            session.started = make_session_started(
                sid, request.direction, route.pivot_used, tuning.partials_enabled, session.tier, session.log_path,
            )
        session.state = STATE_RUNNING
        self._pipe.publish_notice(make_session_notice(sid, LEVEL_INFO, "session_ready", None, None))
        session.ready.set()

    def _start_detail(self, session: _Session, route: PackRoute) -> str:
        mt = ",".join(_pack_label(hop["pack"]) for hop in route.mt_hops) or "none"
        parts = [
            f"engine_version={self._config.engine_version}",
            f"app_version={self._config.app_version}",
            f"tier={session.tier}",
            f"vad={_pack_label(route.vad_pack)}",
            f"asr={_pack_label(route.asr_pack)}",
            f"mt={mt}",
            f"asr_threads={session.tuning.asr_threads}",
            f"mt_threads={session.tuning.mt_threads}",
            f"partials={int(session.tuning.partials_enabled)}",
        ]
        return fit_detail(parts, self._config.detail_max_chars)

    # ---- dừng (L4) ----

    def _spawn_stop(self, session: _Session, reason: str, error_code: str | None) -> None:
        # Không bao giờ dừng trên luồng của capture_audio/recognize_speech: chúng sẽ chờ chính luồng đang gọi.
        threading.Thread(
            target=self._stop, args=(session, reason, error_code), name=f"translate-live-stop-{session.session_id}", daemon=True,
        ).start()

    def _stop(self, session: _Session, reason: str, error_code: str | None) -> dict | None:
        session.ready.wait()
        with session.stop_lock:
            if session.summary is not None:
                return session.summary
            if session.state == STATE_ENDED:
                return None
            session.state = STATE_STOPPING
            sid = session.session_id
            report = {"chunks_total": 0, "chunks_dropped": 0}
            report = self._attempt("stop_capture", lambda: self._pipe.stop_capture({"session_id": sid}), report)
            self._attempt("end_recognition", lambda: self._pipe.end_recognition({"session_id": sid}), None)
            session.accepting = False
            self._drain(session)
            if session.mt_enabled:
                self._attempt("end_translation", lambda: self._pipe.end_translation({"session_id": sid}), None)
            if session.failing:
                reason, error_code = ENDED_ERROR, ERROR_CODE_INTERNAL
            self._log(session, "session_end", detail=f"ended_reason={reason}")
            with session.lock:
                finals, translated = session.final_count, session.translated_count
            summary = make_session_summary(
                sid, reason, error_code, report["chunks_total"] * self._config.chunk_ms, finals, translated,
                report["chunks_dropped"], session.log_path,
            )
            self._events.end_session()
            session.summary = summary
            session.state = STATE_ENDED
            with self._lock:
                if self._current is session:
                    self._current = None
                self._last_summary = summary
            session.done.set()
            return summary

    def _drain(self, session: _Session) -> None:
        thread = session.translator
        if thread is None:
            return
        session.queue.put(None)
        thread.join(self._config.drain_timeout_ms / MS_PER_SECOND)
        if thread.is_alive():
            session.cancel.set()
            self._log(session, "session_error", detail="drain_timeout")
            _warn("translation queue did not drain within drain_timeout_ms")

    def _attempt(self, what: str, action, default):
        try:
            return action()
        except Exception as exc:
            self._warn_once(what, f"{what} failed ({_error_detail(exc)}); continuing to stop")
            return default

    # ---- luồng dịch (L5) ----

    def _start_translator(self, session: _Session) -> None:
        session.translator = threading.Thread(
            target=self._translate_loop, args=(session,), name=f"translate-live-mt-{session.session_id}", daemon=True,
        )
        session.translator.start()

    def _join_translator(self, session: _Session) -> None:
        thread = session.translator
        if thread is not None:
            session.queue.put(None)
            thread.join(self._config.drain_timeout_ms / MS_PER_SECOND)

    def _translate_loop(self, session: _Session) -> None:
        sid = session.session_id
        while True:
            item = session.queue.get()
            if item is None or session.cancel.is_set():
                return
            segment_id, text, stream_ms = item
            try:
                translated = self._pipe.translate_sentence({"session_id": sid, "segment_id": segment_id, "text": text})
            except Exception as exc:
                self._fail(session, "translation_failed", _error_detail(exc), stream_ms)
                return
            if session.cancel.is_set():
                return
            if not translated["text"].strip():
                continue
            self._pipe.publish_item(make_display_item(
                sid, KIND_TRANSLATION, segment_id, translated["target_lang"], translated["text"], None, stream_ms,
            ))
            with session.lock:
                session.translated_count += 1

    # ---- lỗi (L8) ----

    def _fail(self, session: _Session, code: str, detail: str | None, stream_ms: int | None) -> None:
        with session.lock:
            if session.failing:
                return
            session.failing = True
        self._pipe.publish_notice(make_session_notice(session.session_id, LEVEL_ERROR, code, detail, stream_ms))
        self._log(session, "session_error", detail=code)
        self._spawn_stop(session, ENDED_ERROR, ERROR_CODE_INTERNAL)

    # ---- tiện ích ----

    def _event_session(self, session_id: str, *, recognition: bool) -> _Session | None:
        """Phiên nhận sự kiện: đúng mã và còn nhận. Chữ nhận dạng dừng nhận sau end_recognition; thông báo nhận tới khi phiên kết thúc."""
        with self._lock:
            session = self._current
        if session is None or session.session_id != session_id:
            return None
        if recognition and not session.accepting:
            return None
        if session.state == STATE_ENDED:
            return None
        return session

    def _log(self, session: _Session, event: str, *, detail: str | None) -> None:
        try:
            self._events.emit(STAGE_SESSION, event, session_id=session.session_id, detail=detail)
        except Exception as exc:
            self._warn_once("event_log", f"event log failed ({type(exc).__name__}); further failures are silent")

    def _warn_once(self, key: str, message: str) -> None:
        if key not in self._warned:
            self._warned.add(key)
            _warn(message)
