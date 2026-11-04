# ===WCA-CHECKPOINT-START===
# workflow: tests.spikes
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-11-02#E013
# last_updated_at: 2026-11-02T20:00:00+07:00
#
# EXPERIENCES:
#   - id: spikes-EXP-001
#     content: >
#       recognize_speech._process đặt vị trí khối theo stream_ms và đệm số 0 từ mẫu đã nhận tới vị trí đó. Một lần nhận dạng mới bắt đầu giữa dòng
#       (stream_ms của capture_audio vẫn tăng liên tục) sẽ đệm số 0 cho TOÀN BỘ phần đã trôi qua. Công cụ này trừ gốc stream_ms theo khối đầu của mỗi
#       lần chạy (rebase); phép đo zeropad_probe cho biết cái giá nếu không trừ.
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Công cụ đo E-013: cách hiện tại (current), nguyên mẫu P1 (đổi tại chỗ, p1 = không giữ khối trong lúc đổi, p1b = giữ khối và phát lại) và P2
#       (hai run có cổng, mô hình dùng chung). Không sửa mã sản phẩm: mọi bọc/thay nằm ở đây. Chữ nhận dạng/bản dịch chỉ tồn tại trong bộ nhớ để
#       so với chữ tham chiếu (cũng nhận dạng ngay trong tiến trình); jsonl chỉ có số đếm, độ giống, thời gian. Chạy: xem --help.
#     written_at: 2026-11-02
# ===WCA-CHECKPOINT-END===
"""E-013: đo cách đổi chiều hiện tại và hai nguyên mẫu đổi làn trong một phiên (không đổi mã sản phẩm)."""
from __future__ import annotations

import argparse
import difflib
import json
import os
import queue
import re
import statistics
import sys
import threading
import time
from pathlib import Path

SPIKES = Path(__file__).resolve().parent
sys.path.insert(0, str(SPIKES.parents[1]))   # engine/
sys.path.insert(0, str(SPIKES))
sys.path.insert(0, str(SPIKES.parent / "memprobe"))

import main  # noqa: E402  (đặt OPENBLAS_NUM_THREADS trước numpy, như sản phẩm)
from cross_cutting import process_qos  # noqa: E402

import spike_env as se  # noqa: E402

MONO = time.monotonic
DRAIN_TIMEOUT_S = 30.0
END_WAIT_S = 120.0
WORD_RE = re.compile(r"\w+", re.UNICODE)
RATIO_OK, RATIO_FOUND = 0.9, 0.5
TURN_MATCH_SLACK_MS = 600


def words(text: str) -> list[str]:
    return WORD_RE.findall(text.lower())


def similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, words(a), words(b)).ratio()


# ---- nhật ký sự kiện thật, bọc để ghi nhớ (không chữ) ----

class TeeLog:
    def __init__(self, inner) -> None:
        self._inner = inner
        self.events: list[dict] = []
        self._lock = threading.Lock()

    def emit(self, stage, event, **fields):
        record = {"t": MONO(), "stage": stage, "event": event}
        record.update({k: v for k, v in fields.items() if k != "text" and v is not None})
        with self._lock:
            self.events.append(record)
        return self._inner.emit(stage, event, **fields)

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def count(self, event: str, since: float = 0.0, until: float = float("inf")) -> int:
        with self._lock:
            return sum(1 for e in self.events if e["event"] == event and since <= e["t"] <= until)


class SharedModels:
    """Bọc model_factory: một mô hình cho mỗi khóa (pack_id, version, files_dir, threads), dùng chung giữa các Router. Đếm số lần nạp thật."""

    def __init__(self, factory) -> None:
        self._factory = factory
        self._models: dict = {}
        self._lock = threading.Lock()
        self.loads: list[dict] = []

    def __call__(self, pack, required_files, threads, config):
        key = (pack.pack_id, pack.version, pack.files_dir, threads)
        with self._lock:
            if key in self._models:
                return self._models[key]
            started = MONO()
            model = self._factory(pack, required_files, threads, config)
            self._models[key] = model
            self.loads.append({"pack": pack.pack_id, "threads": threads, "ms": round((MONO() - started) * 1000, 1), "t": MONO()})
            return model


class Env:
    """Gói thật đã nhập, cấu hình Router đã dựng như Main, nhật ký thật được bọc."""

    def __init__(self, limit_cores: bool) -> None:
        engine_toml = main.read_toml(main.ENGINE_TOML)
        process_qos.apply_process_qos(process_qos.ProcessQosConfig.from_values(engine_toml.get("process_qos")))
        self.limit = se.apply_core_limit(limit_cores)
        data_root = se.ensure_packs_imported()
        self.config = main.build_config(engine_toml, str(data_root))
        Path(self.config.log_dir).mkdir(parents=True, exist_ok=True)
        self.log = TeeLog(main.build_event_log(self.config))
        self.context = main.EngineContext(config=self.config, event_log=self.log)
        shared = main.read_toml(main.SHARED_VALUES_TOML)
        self.pcm, self.layouts = shared["audio_pcm_format"], shared["pack_file_layouts"]
        self.chunk_ms = self.pcm["chunk_ms"]
        from workflows.capture_audio import adapters as capture_adapters
        from workflows.capture_audio.entities import CaptureAudioConfig
        from workflows.manage_glossary import adapters as glossary_adapters
        from workflows.manage_glossary.entities import ManageGlossaryConfig
        from workflows.manage_glossary.routers import ManageGlossaryRouter
        from workflows.manage_settings import adapters as settings_adapters
        from workflows.manage_settings.entities import ManageSettingsConfig
        from workflows.manage_settings.routers import ManageSettingsRouter
        from workflows.recognize_speech import adapters as recognize_adapters
        from workflows.recognize_speech.entities import RecognizeSpeechConfig
        from workflows.translate_text import adapters as text_adapters
        from workflows.translate_text.entities import TranslateTextConfig

        self.packs = main.build_manage_packs_router(self.context)
        glossary = ManageGlossaryRouter(ManageGlossaryConfig.from_values(self.config.glossary_file, glossary_adapters.read_workflow_configs()))
        settings = ManageSettingsRouter(ManageSettingsConfig.from_values(
            self.config.settings_file, shared["subtitle_font_scale_range"], settings_adapters.read_workflow_configs()))
        self.glossary_lookup, self.settings_lookup = glossary.get_glossary_local, settings.get_settings_local
        self.rec_config = RecognizeSpeechConfig.from_values(self.pcm, self.layouts, recognize_adapters.read_workflow_configs())
        self.mt_config = TranslateTextConfig.from_values(self.layouts, text_adapters.read_workflow_configs())
        self.cap_config = CaptureAudioConfig.from_values(self.pcm, capture_adapters.read_workflow_configs())
        self.machine = se.machine_info(self.limit)
        from workflows.translate_live.adapters import SessionIdSource, SystemClock

        self._ids = SessionIdSource(SystemClock())
        self._id_lock = threading.Lock()

    def new_id(self) -> str:
        with self._id_lock:
            return self._ids.new()

    def route(self, lang: str):
        from workflows.translate_live.entities import parse_pack_route

        label, body = self.packs.resolve_route({"source_lang": lang, "target_lang": se.OTHER[lang]})
        if label != 200:
            raise se.SpikeError(f"resolve_route {lang} failed: {label}")
        return parse_pack_route(body)

    warm = True

    def routerset(self, kind: str) -> RouterSet:
        sets = self.__dict__.setdefault("_sets", {})
        if kind not in sets:
            sets[kind] = rs = RouterSet(self, kind)
            if self.warm:  # nạp thử hai chiều một lần: bộ đệm mô hình ấm, như Router sống lâu của sản phẩm
                warm_rig = Rig(self, kind, rs=rs)
                for lang in ("vi", "en"):
                    run = LaneRun(warm_rig, lang)
                    run.begin()
                    run.end()
        return sets[kind]

    def close(self) -> None:
        self.log.close()


class RouterSet:
    """Router nhận dạng/dịch BỀN qua nhiều hội thoại (như Main: Router sống suốt tiến trình, bộ đệm mô hình sống cùng).
    kind 'p1': một cặp dùng chung (đổi tại chỗ, cách hiện tại); 'p2': một cặp cho mỗi làn + mô hình dùng chung (SharedModels)."""

    def __init__(self, env: "Env", kind: str) -> None:
        from workflows.recognize_speech.adapters import SherpaOfflineTransducer, SileroVad
        from workflows.recognize_speech.routers import RecognizeSpeechRouter
        from workflows.translate_text.routers import TranslateTextRouter, _default_model_factory

        self.kind, self.rig = kind, None
        self.asr_models = SharedModels(SherpaOfflineTransducer.load) if kind == "p2" else None
        self.mt_models = SharedModels(_default_model_factory) if kind == "p2" else None
        rec_args = (env.rec_config, env.log, self._on_partial, self._on_final, self._on_failure)
        mt_args = (env.mt_config, env.log, env.glossary_lookup, env.settings_lookup)
        keys = ("vi", "en") if kind == "p2" else ("shared",)
        self.rec = {k: RecognizeSpeechRouter(*rec_args, model_factory=self.asr_models, vad_factory=SileroVad.create) for k in keys}
        self.mt = {k: TranslateTextRouter(*mt_args, model_factory=self.mt_models) for k in keys}

    def _on_partial(self, payload: dict):
        return 200, None

    def _on_final(self, payload: dict):
        rig = self.rig
        return rig._on_final(payload) if rig is not None else (200, None)

    def _on_failure(self, payload: dict):
        raise se.SpikeError(f"recognition failure {payload}")


class LaneRun:
    """Một lần chạy của một làn: nhận dạng + dịch + luồng dịch. Mỗi run có mã riêng (formats.id) dùng cho cả hai khâu."""

    def __init__(self, rig: "Rig", lang: str) -> None:
        self.rig, self.lang = rig, lang
        self.route = rig.routes[lang]
        self.sid = rig.env.new_id()
        self.rec, self.mt = rig.rec_for(lang), rig.mt_for(lang)
        self.finals: list[dict] = []
        self.translations: list[dict] = []
        self.queue: queue.Queue = queue.Queue()
        self.thread: threading.Thread | None = None
        self.origin_ms: int | None = None
        self.origin_seq = 0
        self.t_first_chunk: float | None = None
        self.t: dict[str, float] = {}
        self.chunks = 0
        self.ended = False
        rig.runs[self.sid] = self

    def begin(self) -> None:
        tuning, route = se.TUNING, self.route
        self.t["begin0"] = MONO()
        label, body = self.mt.begin_translation({"session_id": self.sid, "hops": list(route.mt_hops), "tuning": tuning, "log_text": False})
        if label != 200:
            raise se.SpikeError(f"begin_translation {label} {body}")
        self.t["begin_mt"] = MONO()
        label, body = self.rec.begin_recognition({
            "session_id": self.sid, "language": self.lang, "vad_pack": route.vad_pack, "asr_pack": route.asr_pack, "tuning": tuning, "log_text": False,
        })
        if label != 200:
            raise se.SpikeError(f"begin_recognition {label} {body}")
        self.t["begin_rec"] = MONO()
        self.thread = threading.Thread(target=self._translate_loop, name=f"e013-mt-{self.sid}", daemon=True)
        self.thread.start()

    def on_final(self, payload: dict) -> None:
        now = MONO()
        record = {"t": now, "segment_id": payload["segment_id"], "start": payload["start_stream_ms"], "end": payload["end_stream_ms"], "text": payload["text"], "forced": payload["forced_cut"]}
        self.finals.append(record)
        if payload["text"].strip():
            self.queue.put((payload["segment_id"], payload["text"], now))

    def _translate_loop(self) -> None:
        while True:
            item = self.queue.get()
            if item is None:
                return
            segment_id, text, t_final = item
            started = MONO()
            label, body = self.mt.translate_sentence({"session_id": self.sid, "segment_id": segment_id, "text": text})
            done = MONO()
            self.translations.append({"label": label, "t_final": t_final, "t_start": started, "t_done": done,
                                      "empty": not (isinstance(body, dict) and str(body.get("text", "")).strip())})

    def end(self) -> None:
        """Dừng đúng thứ tự EXP-002: end_recognition (xả câu cuối) -> chờ hàng đợi dịch xả -> end_translation."""
        if self.ended:
            return
        self.ended = True
        self.t["end0"] = MONO()
        label, body = self.rec.end_recognition({"session_id": self.sid})
        if label != 200:
            raise se.SpikeError(f"end_recognition {label} {body}")
        self.t["end_rec"] = MONO()
        self.queue.put(None)
        if self.thread is not None:
            self.thread.join(DRAIN_TIMEOUT_S)
        self.t["drained"] = MONO()
        label, body = self.mt.end_translation({"session_id": self.sid})
        if label != 200:
            raise se.SpikeError(f"end_translation {label} {body}")
        self.t["end_mt"] = MONO()


class Rig:
    """Một lần chạy hội thoại: capture_audio thật (nguồn tệp, thời gian thực) -> bộ định tuyến chunk -> run của làn -> dịch."""

    def __init__(self, env: Env, mode: str, *, preload: bool = True, rs: RouterSet | None = None) -> None:
        from workflows.capture_audio.routers import CaptureAudioRouter

        self.env, self.mode, self.preload = env, mode, preload
        kind = "p2" if mode == "p2" else "p1"
        self.rs = rs or env.routerset(kind)
        self.rs.rig = self
        self.routes = {lang: env.route(lang) for lang in se.OTHER}
        self.runs: dict[str, LaneRun] = {}
        self.gate = threading.RLock()
        self.target: LaneRun | None = None
        self.pending: list[dict] = []
        self.buffer_mode = mode == "p1b"
        self.arrivals: list[float] = []
        self.notices: list[dict] = []
        self.dropped_unrouted = 0
        self.switch_q: queue.Queue = queue.Queue()
        self.plan: list[tuple[int, str]] = []
        self.switches: list[dict] = []
        self.current_switch: dict | None = None
        self.ended = threading.Event()
        self.t_capture_start = 0.0
        self.last_stream_ms = 0
        self.asr_models, self.mt_models = self.rs.asr_models, self.rs.mt_models
        self.capture = CaptureAudioRouter(env.cap_config, env.log, self.chunk_sink, self._on_notice)
        self.cap_sid = env.new_id()
        self.standby: dict[str, LaneRun] = {}
        self._standby_ready: dict[str, threading.Event] = {}
        self.background: list[threading.Thread] = []
        self.bg_load: dict | None = None

    def rec_for(self, lang: str):
        return self.rs.rec[lang if self.mode == "p2" else "shared"]

    def mt_for(self, lang: str):
        return self.rs.mt[lang if self.mode == "p2" else "shared"]

    # ---- đầu nhận từ RouterSet / capture_audio ----

    def _on_final(self, payload: dict):
        run = self.runs.get(payload["session_id"])
        if run is not None:
            run.on_final(payload)
        return 200, None

    def _on_notice(self, payload: dict):
        self.notices.append({"t": MONO(), "code": payload["code"], "detail": payload["detail"]})
        if payload["code"] == "source_ended":
            self.ended.set()
        return 200, None

    # ---- đường chunk: bộ định tuyến ----

    def chunk_sink(self, chunk: dict):
        now = MONO()
        self.arrivals.append(now)
        with self.gate:
            self.last_stream_ms = chunk["stream_ms"]
            while self.plan and chunk["stream_ms"] >= self.plan[0][0]:
                trigger, to_lang = self.plan.pop(0)
                self.switch_q.put((now, trigger, to_lang))
            target = self.target
            if target is None:
                if self.buffer_mode and self.current_switch is not None:
                    self.pending.append(chunk)
                    return 200, None
                self.dropped_unrouted += 1
                if self.current_switch is not None:
                    self.current_switch["dropped_unrouted"] = self.current_switch.get("dropped_unrouted", 0) + 1
                return 409, {"code": "ERR_CONFLICT", "message": "no lane", "details": None}
            return self._deliver(target, chunk, now)

    def _deliver(self, run: LaneRun, chunk: dict, now: float):
        if run.origin_ms is None:
            run.origin_ms, run.origin_seq, run.t_first_chunk = chunk["stream_ms"], chunk["seq"], now
        run.chunks += 1
        payload = {"session_id": run.sid, "seq": chunk["seq"] - run.origin_seq, "stream_ms": chunk["stream_ms"] - run.origin_ms, "pcm": chunk["pcm"]}
        return run.rec.accept_audio(payload)

    # ---- đổi làn ----

    def _activate(self, run: LaneRun | None) -> None:
        with self.gate:
            self.target = run

    def switch_p1(self, t_cmd: float, trigger: int, to_lang: str) -> dict:
        old = self.target
        info = {"from": old.lang if old else None, "to": to_lang, "trigger_ms": trigger, "t_cmd": t_cmd}
        with self.gate:
            self.current_switch = info
            self.target = None
        if old is not None:
            old.end()
            info["old_run"] = old.sid
        new = LaneRun(self, to_lang)
        new.begin()
        with self.gate:
            if self.pending:
                info["buffered_chunks"] = len(self.pending)
                replay0 = MONO()
                for chunk in self.pending:
                    self._deliver(new, chunk, MONO())
                self.pending = []
                info["replay_ms"] = round((MONO() - replay0) * 1000, 1)
            self.target = new
            self.current_switch = None
        info["new_run"] = new.sid
        return info

    def switch_p2(self, t_cmd: float, trigger: int, to_lang: str) -> dict:
        ready = self._standby_ready.get(to_lang)
        waited = 0.0
        if ready is not None and not ready.is_set():
            w0 = MONO()
            ready.wait(DRAIN_TIMEOUT_S)
            waited = MONO() - w0
        with self.gate:
            old = self.target
            new = self.standby.pop(to_lang)
            self.target = new
            t_flip = MONO()
        info = {"from": old.lang if old else None, "to": to_lang, "trigger_ms": trigger, "t_cmd": t_cmd, "t_flip": t_flip,
                "waited_standby_ms": round(waited * 1000, 1), "new_run": new.sid, "old_run": old.sid if old else None}
        if old is not None:
            thread = threading.Thread(target=self._retire_and_restandby, args=(old,), name=f"e013-retire-{old.sid}", daemon=True)
            self._standby_ready[old.lang] = threading.Event()
            thread.start()
            self.background.append(thread)
        return info

    def _retire_and_restandby(self, old: LaneRun) -> None:
        ready = self._standby_ready[old.lang]
        try:
            old.end()
            fresh = LaneRun(self, old.lang)
            fresh.begin()
            self.standby[old.lang] = fresh
        finally:
            ready.set()

    def _controller(self) -> None:
        while True:
            item = self.switch_q.get()
            if item is None:
                return
            t_cmd, trigger, to_lang = item
            try:
                info = self.switch_p2(t_cmd, trigger, to_lang) if self.mode == "p2" else self.switch_p1(t_cmd, trigger, to_lang)
                info["os_threads"] = os_threads()
                info["mem"] = se.memory_mb() if self.sample_memory else None
                self.switches.append(info)
            except Exception as exc:  # noqa: BLE001
                self.error = f"{type(exc).__name__}: {exc}"
                self.ended.set()
                return

    # ---- chạy một hội thoại ----

    sample_memory = False
    error: str | None = None

    def start_lanes(self, first_lang: str, *, standby_lang: str | None) -> None:
        first = LaneRun(self, first_lang)
        first.begin()
        self.target = first
        self.first_run = first
        if self.mode == "p2" and standby_lang is not None:
            if self.preload:
                self._begin_standby(standby_lang)
            else:
                self._standby_ready[standby_lang] = threading.Event()
                thread = threading.Thread(target=self._bg_standby, args=(standby_lang,), name="e013-bg-load", daemon=True)
                self._pending_bg = thread

    def _begin_standby(self, lang: str) -> None:
        run = LaneRun(self, lang)
        run.begin()
        self.standby[lang] = run
        self._standby_ready[lang] = threading.Event()
        self._standby_ready[lang].set()

    bg_delay_s = 0.0

    def _bg_standby(self, lang: str) -> None:
        if self.bg_delay_s:
            time.sleep(self.bg_delay_s)
        t0 = MONO()
        try:
            self._begin_standby(lang)
        finally:
            self._standby_ready[lang].set()
        self.bg_load = {"lang": lang, "t0": t0, "t1": MONO()}

    def play(self, wav: Path, turns: list[se.Turn], *, switch_offset_ms: int = 0, switching: bool = True) -> None:
        controller = threading.Thread(target=self._controller, name="e013-controller", daemon=True)
        controller.start()
        if switching:
            self.plan = [(turns[i].end_ms + switch_offset_ms, turns[i + 1].lang) for i in range(len(turns) - 1)]
        source = {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0}
        bg = getattr(self, "_pending_bg", None)
        self.t_capture_start = MONO()
        label, body = self.capture.start_capture({"session_id": self.cap_sid, "source": source})
        if label != 200:
            raise se.SpikeError(f"start_capture {label} {body}")
        if bg is not None:
            bg.start()
        finished = self.ended.wait(turns[-1].end_ms / 1000 + se.TAIL_SILENCE_MS / 1000 + END_WAIT_S)
        label, report = self.capture.stop_capture({"session_id": self.cap_sid})
        self.report = report if label == 200 else {}
        self.switch_q.put(None)
        controller.join(30)
        for thread in list(self.background):
            thread.join(DRAIN_TIMEOUT_S)
        if bg is not None:
            bg.join(DRAIN_TIMEOUT_S)
        if self.error:
            raise se.SpikeError(self.error)
        if not finished:
            raise se.SpikeError("conversation did not finish")
        with self.gate:
            last, self.target = self.target, None
        if last is not None:
            last.end()
        for run in list(self.standby.values()):
            run.end()
        self.t_capture_end = MONO()


def os_threads() -> int | None:
    try:
        import memprobe_win

        return memprobe_win.thread_counts().get(os.getpid())
    except Exception:  # noqa: BLE001
        return None


# ---- chữ tham chiếu (trong bộ nhớ) ----

def decode_map(env: Env, since: int) -> dict:
    """(mã run, segment_id) -> decode_ms của câu chốt, lấy từ sự kiện final_emitted thật (detail 'decode_ms=...')."""
    out = {}
    for e in env.log.events[since:]:
        if e["event"] == "final_emitted" and "detail" in e and "segment_id" in e and e.get("session_id"):
            m = re.search(r"decode_ms=([0-9.]+)", e["detail"])
            if m:
                out[(e["session_id"], e["segment_id"])] = float(m.group(1))
    return out


def reference_texts(env: Env, mode: str, file_keys: list[str]) -> dict[str, dict]:
    """Nhận dạng từng tệp MỘT mình (không đổi làn) bằng cùng chuỗi và cùng bộ Router: câu kỳ vọng và finalize_ms của chúng. Chỉ trong bộ nhớ."""
    refs: dict[str, dict] = {}
    for key in file_keys:
        lang = "vi" if key in se.AUDIO_POOL["vi"] else "en"
        wav, turns = se.build_conversation(f"ref_{abs(hash(key)) % 10**6}", [(lang, key)], 0)
        before = len(env.log.events)
        rig = Rig(env, mode)
        rig.start_lanes(lang, standby_lang=None)
        rig.play(wav, turns, switching=False)
        run = rig.first_run
        finals = [f for f in run.finals if f["text"].strip()]
        decodes = decode_map(env, before)
        refs[key] = {"decode": [decodes.get((run.sid, f["segment_id"])) for f in finals], "texts": [f["text"] for f in finals],
                     "finalize": [max(0.0, (f["t"] - rig.t_capture_start) * 1000 - (run.origin_ms + f["end"])) for f in finals]}
        wav.unlink(missing_ok=True)
    return refs


def evaluate(rig: Rig, turns: list[se.Turn], refs: dict[str, dict], decodes: dict) -> dict:
    """Gán câu chốt vào lượt theo giữa-điểm thời gian trên dòng thời gian hội thoại; so với câu tham chiếu."""
    per_turn: list[dict] = [{"finals": [], "wrong_lang": 0} for _ in turns]
    stray = 0
    for run in rig.runs.values():
        if run.origin_ms is None:
            continue
        for final in run.finals:
            if not final["text"].strip():
                continue
            start, end = run.origin_ms + final["start"], run.origin_ms + final["end"]
            mid = (start + end) / 2
            best, best_d = None, None
            for index, turn in enumerate(turns):
                d = 0 if turn.start_ms <= mid <= turn.end_ms else min(abs(mid - turn.start_ms), abs(mid - turn.end_ms))
                if best_d is None or d < best_d:
                    best, best_d = index, d
            if best is None or best_d > TURN_MATCH_SLACK_MS:
                stray += 1
                continue
            record = {"text": final["text"], "lang": run.lang, "run": run.sid, "t": final["t"], "end_conv": end, "segment_id": final["segment_id"],
                      "flush_emitted": final["t"] >= run.t.get("end0", float("inf")), "decode_ms": decodes.get((run.sid, final["segment_id"])),
                      "finalize": max(0.0, (final["t"] - rig.t_capture_start) * 1000 - end)}
            per_turn[best]["finals"].append(record)
    result_turns = []
    for index, turn in enumerate(turns):
        refs_turn = refs[turn.file_key]["texts"]
        pool = [f for f in per_turn[index]["finals"] if f["lang"] == turn.lang]
        wrong = len(per_turn[index]["finals"]) - len(pool)
        used: set[int] = set()
        sentences = []
        for ref in refs_turn:
            best_i, best_r = None, 0.0
            for i, f in enumerate(pool):
                if i in used:
                    continue
                r = similarity(ref, f["text"])
                if r > best_r:
                    best_i, best_r = i, r
            if best_i is not None and best_r >= RATIO_FOUND:
                used.add(best_i)
            sentences.append({"ratio": round(best_r, 3), "status": "ok" if best_r >= RATIO_OK else ("degraded" if best_r >= RATIO_FOUND else "lost")})
        first = min(pool, key=lambda f: f["t"]) if pool else None
        ref_dec = next((d for d in refs[turn.file_key]["decode"] if d is not None), None)
        overlap = None
        if first is not None and first["decode_ms"] is not None:
            t1, t0 = first["t"], first["t"] - first["decode_ms"] / 1000
            overlap = any(w.sid != first["run"] and "end_mt" in w.t and w.t["end0"] <= t1 and t0 <= w.t["end_mt"] for w in rig.runs.values())
        result_turns.append({
            "lang": turn.lang, "expected": len(refs_turn), "produced": len(pool), "wrong_lang": wrong, "sentences": sentences,
            "first_finalize_ms": None if first is None else round(first["finalize"], 1), "first_flush_emitted": None if first is None else first["flush_emitted"],
            "first_decode_ms": None if first is None else first["decode_ms"], "alone_decode_ms": ref_dec, "first_decode_overlaps_other_flush": overlap,
        })
    return {"turns": result_turns, "stray_finals": stray}


def switch_roles(rig: Rig, turns: list[se.Turn], evaluation: dict) -> list[dict]:
    """Cho mỗi lần đổi k (sau lượt k): trạng thái câu cuối của lượt k (làn cũ) và câu đầu của lượt k+1 (làn mới)."""
    rows = []
    for k, info in enumerate(rig.switches):
        old_turn, new_turn = evaluation["turns"][k], evaluation["turns"][k + 1]
        old_last = old_turn["sentences"][-1]["status"] if old_turn["sentences"] else "none"
        new_first = new_turn["sentences"][0]["status"] if new_turn["sentences"] else "none"
        rows.append({"k": k, "old_last": old_last, "new_first": new_first})
    return rows


def finalize_values(rig: Rig) -> dict:
    """finalize_ms của mỗi câu chốt, định nghĩa như hiệu chuẩn: (lúc câu chốt tới - lúc thu bắt đầu) - vị trí cuối câu trên dòng thời gian.
    steady = câu giữa lượt của run; new_first = câu chốt đầu của run mới sau một lần đổi (during_flush: trong lúc run khác đang xả);
    flush_final = câu chốt ra do xả khi đổi (đo từ lúc câu cũ dứt)."""
    out = {"steady": [], "new_first": [], "during_flush": [], "flush_final": [], "all": []}
    windows = [(r.sid, r.t["end0"], r.t["end_mt"]) for r in rig.runs.values() if "end_mt" in r.t]
    new_ids = {s["new_run"] for s in rig.switches}
    for run in rig.runs.values():
        if run.origin_ms is None:
            continue
        finals = [f for f in run.finals if f["text"].strip()]
        for position, final in enumerate(finals):
            value = max(0.0, (final["t"] - rig.t_capture_start) * 1000 - (run.origin_ms + final["end"]))
            out["all"].append(value)
            if final["t"] >= run.t.get("end0", float("inf")):
                out["flush_final"].append(value)
            elif run.sid in new_ids and position == 0:
                out["new_first"].append(value)
                if any(sid != run.sid and w0 <= final["t"] <= w1 for sid, w0, w1 in windows):
                    out["during_flush"].append(value)
            else:
                out["steady"].append(value)
    return out


def switch_timings(rig: Rig) -> dict:
    """M3 và các thành phần, theo từng lần đổi."""
    rows = []
    for info in rig.switches:
        row = {"k": len(rows)}
        new = rig.runs[info["new_run"]]
        old = rig.runs.get(info.get("old_run") or "")
        cmd = info["t_cmd"]
        row["m3_first_chunk_ms"] = None if new.t_first_chunk is None else round((new.t_first_chunk - cmd) * 1000, 1)
        if "t_flip" in info:
            row["gate_flip_ms"] = round((info["t_flip"] - cmd) * 1000, 1)
            row["waited_standby_ms"] = info["waited_standby_ms"]
        if old is not None and "end_rec" in old.t and rig.mode != "p2":
            row["end_recognition_ms"] = round((old.t["end_rec"] - old.t["end0"]) * 1000, 1)
            row["drain_ms"] = round((old.t["drained"] - old.t["end_rec"]) * 1000, 1)
            row["end_translation_ms"] = round((old.t["end_mt"] - old.t["drained"]) * 1000, 1)
            row["begin_translation_ms"] = round((new.t["begin_mt"] - new.t["begin0"]) * 1000, 1)
            row["begin_recognition_ms"] = round((new.t["begin_rec"] - new.t["begin_mt"]) * 1000, 1)
            row["switch_total_ms"] = round((new.t["begin_rec"] - cmd) * 1000, 1)
        if old is not None and "end_rec" in old.t and rig.mode == "p2":
            row["old_flush_ms"] = round((old.t["end_rec"] - old.t["end0"]) * 1000, 1)
            row["old_drain_ms"] = round((old.t["drained"] - old.t["end_rec"]) * 1000, 1)
            row["old_end_total_after_cmd_ms"] = round((old.t["end_mt"] - cmd) * 1000, 1)
        row["dropped_unrouted"] = info.get("dropped_unrouted", 0)
        row["buffered_chunks"] = info.get("buffered_chunks", 0)
        row["replay_ms"] = info.get("replay_ms")
        row["os_threads"] = info.get("os_threads")
        if info.get("mem"):
            row["mem"] = info["mem"]
        # câu cuối của làn cũ: từ lệnh đổi tới lúc chữ ra
        if old is not None and old.finals:
            texts = [f for f in old.finals if f["text"].strip()]
            if texts:
                row["old_last_final_after_cmd_ms"] = round((texts[-1]["t"] - cmd) * 1000, 1)
        rows.append(row)
    return rows


def audio_dropped_count(rig: Rig) -> tuple[int, int]:
    notices = [n for n in rig.notices if n["code"] == "audio_dropped"]
    return len(notices), sum(int(n["detail"] or 0) for n in notices)


def ratios(evaluation: dict, overlapped) -> list[float]:
    """decode_ms của câu chốt đầu làn mới / decode_ms của chính câu đó khi nhận dạng một mình (ngoài lượt đầu); overlapped lọc theo chồng với xả của làn kia."""
    out = []
    for turn in evaluation["turns"][1:]:
        if turn["first_decode_ms"] is None or not turn["alone_decode_ms"]:
            continue
        if overlapped is not None and bool(turn["first_decode_overlaps_other_flush"]) != overlapped:
            continue
        out.append(turn["first_decode_ms"] / turn["alone_decode_ms"])
    return out


def conversation_run(env: Env, mode: str, gap_ms: int, turn_count: int, refs: dict | None, *, sample_memory: bool = False,
                     switch_offset_ms: int = 0, preload: bool = True, tag: str = "") -> dict:
    turn_files = se.alternating_turns(turn_count)
    wav, turns = se.build_conversation(f"conv_{mode}_{gap_ms}_{turn_count}", turn_files, gap_ms)
    if refs is None:
        refs = reference_texts(env, mode, sorted({t.file_key for t in turns}))
    rig = Rig(env, mode, preload=preload)
    rig.sample_memory = sample_memory
    events_before = len(env.log.events)
    idle = se.system_idle_pct(1.0)
    first_lang = turns[0].lang
    rig.start_lanes(first_lang, standby_lang=se.OTHER[first_lang])
    mem_start = se.memory_mb()
    with se.MemorySampler() as sampler:
        rig.play(wav, turns, switch_offset_ms=switch_offset_ms)
    wav.unlink(missing_ok=True)
    evaluation = evaluate(rig, turns, refs, decode_map(env, events_before))
    roles = switch_roles(rig, turns, evaluation)
    timings = switch_timings(rig)
    fin = finalize_values(rig)
    notices_n, notices_chunks = audio_dropped_count(rig)
    pack_loads = [e for e in env.log.events[events_before:] if e["event"] == "pack_loaded"]
    totals = {
        "turns": len(turns), "switches": len(rig.switches),
        "finals_expected": sum(t["expected"] for t in evaluation["turns"]),
        "finals_produced_right_lang": sum(t["produced"] for t in evaluation["turns"]),
        "wrong_lang_finals": sum(t["wrong_lang"] for t in evaluation["turns"]), "stray_finals": evaluation["stray_finals"],
        "lost_sentences": sum(1 for t in evaluation["turns"] for s in t["sentences"] if s["status"] == "lost"),
        "degraded_sentences": sum(1 for t in evaluation["turns"] for s in t["sentences"] if s["status"] == "degraded"),
        "translations_done": sum(1 for r in rig.runs.values() for x in r.translations if x["label"] == 200 and not x["empty"]),
        "finals_total": sum(1 for r in rig.runs.values() for f in r.finals if f["text"].strip()),
        "capture_chunks_total": rig.report.get("chunks_total"), "capture_chunks_dropped": rig.report.get("chunks_dropped"),
        "audio_dropped_notices": notices_n, "audio_dropped_chunks_in_notices": notices_chunks,
        "dropped_unrouted_chunks": rig.dropped_unrouted, "pack_loaded_events": len(pack_loads),
        "asr_loads": len(rig.asr_models.loads) if rig.asr_models else None, "mt_loads": len(rig.mt_models.loads) if rig.mt_models else None,
    }
    record = {
        "kind": "switch_suite", "mode": mode, "gap_ms": gap_ms, "tag": tag, "switch_offset_ms": switch_offset_ms, "preload": preload,
        "tuning": se.TUNING, "machine": env.machine, "idle_pct_before": idle, "totals": totals, "switch_roles": roles, "switch_timings": timings,
        "finalize_ms": {k: se.summarize(v) for k, v in fin.items()}, "mem_start": mem_start, "mem_peak_sampled": sampler.max,
        "m6_decode_ratio_vs_alone": se.summarize(ratios(evaluation, overlapped=None)),
        "m6_decode_ratio_vs_alone_overlapped": se.summarize(ratios(evaluation, overlapped=True)),
        "m6_decode_ratio_vs_alone_not_overlapped": se.summarize(ratios(evaluation, overlapped=False)),
        "first_final_finalize_ms": se.summarize([t["first_finalize_ms"] for t in evaluation["turns"][1:] if t["first_finalize_ms"] is not None]),
        "first_final_finalize_ms_not_flush_emitted": se.summarize([t["first_finalize_ms"] for t in evaluation["turns"][1:]
                                                                    if t["first_finalize_ms"] is not None and not t["first_flush_emitted"]]),
        "mem_end": se.memory_mb(), "wall_s": round(rig.t_capture_end - rig.t_capture_start, 1),
    }
    if rig.bg_load:
        record["bg_load_ms"] = round((rig.bg_load["t1"] - rig.bg_load["t0"]) * 1000, 1)
    return record


# ---- các kịch bản ----

def cfg_label(limit: bool) -> str:
    return "sim4" if limit else "full"


def cmd_suite(args) -> None:
    env = Env(args.config == "sim4")
    print(f"[suite] machine={env.machine}", flush=True)
    keys = sorted({k for lang in se.AUDIO_POOL for k in se.AUDIO_POOL[lang]})
    for mode in args.modes.split(","):
        refs = reference_texts(env, mode, keys)
        print(f"[suite] {mode} refs (sentences per file): {[len(v['texts']) for v in refs.values()]}", flush=True)
        for gap in [int(x) for x in args.gaps.split(",")]:
            record = conversation_run(env, mode, gap, args.turns, refs, switch_offset_ms=args.offset)
            record["config"] = args.config
            se.append_jsonl(record)
            t = record["totals"]
            print(f"[suite] {args.config} {mode} gap={gap}: switches={t['switches']} lost={t['lost_sentences']} degraded={t['degraded_sentences']} "
                  f"dropped_unrouted={t['dropped_unrouted_chunks']} m3_p50={se.summarize([r['m3_first_chunk_ms'] for r in record['switch_timings'] if r['m3_first_chunk_ms'] is not None])['p50']}", flush=True)
    env.close()


def cmd_current(args) -> None:
    """M1/M2 cách hiện tại: TranslateLiveRouter thật; stop_session -> start_session ngược chiều; cổng (ports) được bọc để đo từng khâu."""
    env = Env(args.config == "sim4")
    routers = main.build_pipeline_routers(env.context)
    live = routers["translate_live"]
    ports = live._service._pipe._ports
    calls: list[dict] = []
    for name in ("resolve_route", "start_capture", "stop_capture", "begin_recognition", "end_recognition", "begin_translation", "end_translation"):
        original = getattr(ports, name)

        def wrap(payload, _name=name, _orig=original):
            t0 = MONO()
            result = _orig(payload)
            calls.append({"name": _name, "t0": t0, "t1": MONO(), "label": result[0],
                          "asr_threads": (payload.get("tuning") or {}).get("asr_threads") if isinstance(payload, dict) else None})
            return result
        setattr(ports, name, wrap)
    profile = {"tier": "recommended", "tier_source": "manual", "tuning": se.TUNING, "measurements": None, "advice": [],
               "calibrated_wall_ms": 0, "pack_fingerprint": "e013"}
    label, body = live.apply_profile(profile)
    if label != 200:
        raise se.SpikeError(f"apply_profile {label} {body}")
    wavs = {}
    for lang in ("vi", "en"):
        wavs[lang], _ = se.build_conversation(f"cur_{lang}", [(lang, f) for f in se.AUDIO_POOL[lang][:3]], 300)

    def start(lang: str) -> tuple[str, float, float]:
        t0 = MONO()
        label, body = live.start_session({"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wavs[lang]), "realtime_factor": 1.0},
                                          "direction": {"source_lang": lang, "target_lang": se.OTHER[lang]}, "log_text": False})
        if label != 200:
            raise se.SpikeError(f"start_session {label} {body}")
        return body["session_id"], t0, MONO()

    def stop(sid: str) -> tuple[float, float]:
        t0 = MONO()
        label, body = live.stop_session({"session_id": sid})
        if label != 200:
            raise se.SpikeError(f"stop_session {label} {body}")
        return t0, MONO()

    def dur(name: str, since: float, until: float) -> float | None:
        picked = [c for c in calls if c["name"] == name and since <= c["t0"] and c["t1"] <= until + 1e-6]
        return round(sum(c["t1"] - c["t0"] for c in picked) * 1000, 1) if picked else None

    records = []
    cold = []
    # lạnh: lần đầu mỗi chiều trong tiến trình mới
    for lang in ("vi", "en"):
        sid, s0, s1 = start(lang)
        loaded = env.log.count("pack_loaded", s0, s1)
        cold.append({"lang": lang, "start_total_ms": round((s1 - s0) * 1000, 1), "pack_loaded_events": loaded,
                     "begin_recognition_ms": dur("begin_recognition", s0, s1), "begin_translation_ms": dur("begin_translation", s0, s1)})
        time.sleep(args.hold_s)
        stop(sid)
    # ấm: xen kẽ
    lang_now = "vi"
    sid, _, _ = start(lang_now)
    time.sleep(args.hold_s)
    asr_threads_by_dir: dict[str, set] = {"vi": set(), "en": set()}
    for i in range(args.switches):
        target = se.OTHER[lang_now]
        st0, st1 = stop(sid)
        sid, s0, s1 = start(target)
        loaded = env.log.count("pack_loaded", st0, s1)
        stop_calls = {n: dur(n, st0, st1) for n in ("stop_capture", "end_recognition", "end_translation")}
        er = [c for c in calls if c["name"] == "end_recognition" and st0 <= c["t0"] <= st1]
        et = [c for c in calls if c["name"] == "end_translation" and st0 <= c["t0"] <= st1]
        drain = round((et[0]["t0"] - er[0]["t1"]) * 1000, 1) if er and et else None
        start_calls = {n: dur(n, s0, s1) for n in ("resolve_route", "begin_translation", "begin_recognition", "start_capture")}
        for c in calls:
            if c["name"] == "begin_recognition" and s0 <= c["t0"] <= s1:
                asr_threads_by_dir[target].add(c["asr_threads"])
        records.append({
            "k": i, "to": target, "total_ms": round((s1 - st0) * 1000, 1), "stop_total_ms": round((st1 - st0) * 1000, 1),
            "start_total_ms": round((s1 - s0) * 1000, 1), "stop": stop_calls, "drain_ms": drain, "start": start_calls,
            "pack_loaded_events": loaded,
        })
        lang_now = target
        time.sleep(args.hold_s)
    stop(sid)
    for wav in wavs.values():
        wav.unlink(missing_ok=True)
    record = {"kind": "current", "config": args.config, "machine": env.machine, "tuning": se.TUNING, "cold": cold, "switches": records,
              "asr_threads_by_direction": {k: sorted(v) for k, v in asr_threads_by_dir.items()}, "hold_s": args.hold_s,
              "source": "file (mở lại tệp, KHÔNG phải micro thật)"}
    se.append_jsonl(record)
    totals = [r["total_ms"] for r in records]
    print(f"[current] {args.config}: total_ms {se.summarize(totals)}; cold {cold}; pack_loaded per warm switch {[r['pack_loaded_events'] for r in records]}", flush=True)
    env.close()


def cmd_mem(args) -> None:
    """M7/M8: bộ nhớ và nạp nền. scenario: preload (nạp sẵn cả hai làn), background (nạp làn hai ở nền), fifty (50 lần đổi)."""
    env = Env(args.config == "sim4")
    env.warm = False   # tiến trình mới: bộ đệm mô hình lạnh, nạp đúng lúc kịch bản đo
    m0 = se.memory_mb()
    if args.scenario == "fifty":
        count = args.switches + 1
        record = conversation_run(env, args.mode, args.gap, count, None, sample_memory=True, tag="fifty")
        record["config"] = args.config
        record["m0_after_env"] = m0
        mems = [r["mem"] for r in record["switch_timings"] if r.get("mem")]
        if len(mems) >= 20:
            for key in ("private", "working_set", "commit"):
                first = statistics.median(m[key] for m in mems[:10])
                last = statistics.median(m[key] for m in mems[-10:])
                record.setdefault("mem_trend", {})[key] = {"first10_median": round(first, 1), "last10_median": round(last, 1), "delta": round(last - first, 1)}
        se.append_jsonl(record)
        print(f"[mem fifty] {args.config} {args.mode}: switches={record['totals']['switches']} lost={record['totals']['lost_sentences']} trend={record.get('mem_trend')} peak_commit={record['mem_end']['peak_commit']}", flush=True)
    elif args.scenario == "preload":
        rig = Rig(env, "p2", preload=True)
        t0 = MONO()
        with se.MemorySampler() as sampler:
            rig.start_lanes("vi", standby_lang="en")
        load_s = MONO() - t0
        m1 = se.memory_mb()
        time.sleep(3)
        record = {"kind": "mem_preload", "config": args.config, "machine": env.machine, "m0_after_env": m0, "m1_both_lanes_loaded": m1,
                  "load_both_s": round(load_s, 2), "sampled_max": sampler.max, "asr_loads": rig.asr_models.loads and [{k: v for k, v in x.items() if k != "t"} for x in rig.asr_models.loads],
                  "mt_loads": [{k: v for k, v in x.items() if k != "t"} for x in rig.mt_models.loads]}
        for run in list(rig.runs.values()):
            run.end()
        record["after_end"] = se.memory_mb()
        se.append_jsonl(record)
        print(f"[mem preload] {args.config}: m0={m0} m1={m1} load_both_s={record['load_both_s']} peak_commit={record['after_end']['peak_commit']}", flush=True)
    elif args.scenario == "background":
        # M7 đỉnh khi nạp làn hai ở nền + M8: làn một (vi) chạy hội thoại chỉ có lượt vi trong lúc làn hai (en) nạp.
        turn_files = [("vi", f) for f in se.AUDIO_POOL["vi"]] * 3
        wav, turns = se.build_conversation("bg_vi", turn_files, 800)
        rig = Rig(env, "p2", preload=False)
        rig.bg_delay_s = 8.0   # 8 s đầu làn một chạy một mình (mốc "before"), rồi mới nạp làn hai ở nền
        rig.start_lanes("vi", standby_lang="en")
        m1 = se.memory_mb()
        idle = se.system_idle_pct(1.0)
        with se.MemorySampler() as sampler:
            rig.play(wav, turns, switching=False)
        wav.unlink(missing_ok=True)
        load = rig.bg_load
        fin_rows = []
        run = rig.first_run
        for final in run.finals:
            if not final["text"].strip():
                continue
            end_conv = run.origin_ms + final["end"]
            value = max(0.0, (final["t"] - rig.t_capture_start) * 1000 - end_conv)
            phase = "before" if final["t"] < load["t0"] else ("during" if final["t"] <= load["t1"] else "after")
            fin_rows.append((phase, value))
        record = {
            "kind": "mem_background", "config": args.config, "machine": env.machine, "idle_pct_before": idle, "m0_after_env": m0,
            "m1_lane_one_loaded": m1, "sampled_max_during_play": sampler.max, "mem_end": se.memory_mb(),
            "load_lane_two_ms": round((load["t1"] - load["t0"]) * 1000, 1), "load_started_after_capture_ms": round((load["t0"] - rig.t_capture_start) * 1000, 1),
            "finalize_ms_by_phase": {p: se.summarize([v for ph, v in fin_rows if ph == p]) for p in ("before", "during", "after")},
            "asr_loads": [{k: v for k, v in x.items() if k != "t"} for x in rig.asr_models.loads],
            "mt_loads": [{k: v for k, v in x.items() if k != "t"} for x in rig.mt_models.loads],
        }
        se.append_jsonl(record)
        print(f"[mem background] {args.config}: load2={record['load_lane_two_ms']} ms finalize={record['finalize_ms_by_phase']} peak={record['sampled_max_during_play']} peak_commit_proc={record['mem_end']['peak_commit']}", flush=True)
    env.close()


def cmd_overlap(args) -> None:
    """Xấu nhất về CPU của P2: hai làn cùng nhận dạng một lúc (một xả/giải mã câu dài, một giải mã câu của làn mới). Mỗi làn được nuôi tệp thật theo
    thời gian thực từ luồng riêng; so decode_ms và finalize_ms với khi từng làn chạy MỘT mình (cùng tệp, cùng Router)."""
    env = Env(args.config == "sim4")
    rs = env.routerset("p2")
    rig = Rig(env, "p2", rs=rs)
    pairs = [(se.AUDIO_POOL["en"][0], se.AUDIO_POOL["vi"][1]), (se.AUDIO_POOL["en"][2], se.AUDIO_POOL["vi"][0]), (se.AUDIO_POOL["en"][1], se.AUDIO_POOL["vi"][2])]
    chunk_ms = env.chunk_ms
    rows = []

    def feed(run: LaneRun, pcm: bytes, start_barrier: threading.Barrier) -> None:
        size = chunk_ms * se.SAMPLE_RATE // 1000 * 2
        start_barrier.wait()
        t0 = MONO()
        for i in range(0, len(pcm), size):
            piece = pcm[i:i + size].ljust(size, bytes(1))
            index = i // size
            wait = t0 + index * chunk_ms / 1000 - MONO()
            if wait > 0:
                time.sleep(wait)
            run.rec.accept_audio({"session_id": run.sid, "seq": index, "stream_ms": index * chunk_ms, "pcm": piece})
        run.t["fed_end"] = MONO()

    _packs, models = se.models_dirs()
    for repeat in range(args.repeats):
        for en_key, vi_key in pairs:
            results = {}
            for label, keys in (("alone_en", [en_key]), ("alone_vi", [vi_key]), ("together", [en_key, vi_key])):
                before = len(env.log.events)
                runs, threads = [], []
                barrier = threading.Barrier(len(keys))
                for key in keys:
                    lang = "vi" if key in se.AUDIO_POOL["vi"] else "en"
                    run = LaneRun(rig, lang)
                    run.begin()
                    pcm = se.silence_pcm(500) + se.read_pcm(models / key) + se.silence_pcm(2000)
                    thread = threading.Thread(target=feed, args=(run, pcm, barrier), name="e013-overlap-feed", daemon=True)
                    runs.append((run, key))
                    threads.append(thread)
                t_start = MONO()
                for thread in threads:
                    thread.start()
                for thread in threads:
                    thread.join()
                for run, _key in runs:
                    run.end()
                decodes = decode_map(env, before)
                for run, key in runs:
                    finals = [f for f in run.finals if f["text"].strip()]
                    results.setdefault(label, {})[run.lang] = {
                        "decode_ms": [decodes.get((run.sid, f["segment_id"])) for f in finals],
                        "finalize_ms": [round(max(0.0, (f["t"] - t_start) * 1000 - f["end"]), 1) for f in finals],
                        "files": os.path.basename(key),
                    }
            rows.append({"en_file": en_key.split("/")[-3][:10] + "/" + en_key.split("/")[-1], "vi_file": vi_key.split("/")[-1], "results": results})
        print(f"[overlap] repeat {repeat + 1}/{args.repeats} done", flush=True)
    ratios_decode = {"en": [], "vi": []}
    for row in rows:
        for lang in ("en", "vi"):
            alone = [d for d in row["results"][f"alone_{lang}"][lang]["decode_ms"] if d]
            together = [d for d in row["results"]["together"][lang]["decode_ms"] if d]
            if alone and together:
                ratios_decode[lang].append(max(together) / max(alone))
    record = {"kind": "overlap", "config": args.config, "machine": env.machine, "tuning": se.TUNING, "rows": rows,
              "decode_ratio_together_vs_alone": {k: se.summarize(v) for k, v in ratios_decode.items()}}
    se.append_jsonl(record)
    print(f"[overlap] {args.config}: decode ratio {record['decode_ratio_together_vs_alone']}", flush=True)
    env.close()


def cmd_zeropad(args) -> None:
    """Cái giá nếu một lần nhận dạng bắt đầu giữa dòng mà KHÔNG trừ gốc stream_ms: recognize_speech đệm số 0 cho phần đã trôi."""
    env = Env(args.config == "sim4")
    rig = Rig(env, "p1")
    rows = []
    chunk_pcm = se.silence_pcm(env.chunk_ms)
    for offset_ms in (0, 30_000, 120_000, 600_000):
        run = LaneRun(rig, "vi")
        run.begin()
        label, _ = run.rec.accept_audio({"session_id": run.sid, "seq": offset_ms // env.chunk_ms, "stream_ms": offset_ms, "pcm": chunk_pcm})
        t0 = MONO()
        run.end()
        rows.append({"first_chunk_stream_ms": offset_ms, "accept_label": label, "end_ms": round((MONO() - t0) * 1000, 1)})
    record = {"kind": "zeropad_probe", "config": args.config, "machine": env.machine, "rows": rows}
    se.append_jsonl(record)
    print(f"[zeropad] {rows}", flush=True)
    env.close()


def main_cli() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("suite", "current", "mem", "zeropad", "overlap"):
        p = sub.add_parser(name)
        p.add_argument("--config", choices=("full", "sim4"), default="full")
        if name == "suite":
            p.add_argument("--modes", default="p1,p1b,p2")
            p.add_argument("--gaps", default="0,300,800,1500")
            p.add_argument("--turns", type=int, default=12)
            p.add_argument("--offset", type=int, default=0, help="độ lệch (ms) của lệnh đổi so với lúc câu cũ dứt")
        if name == "current":
            p.add_argument("--switches", type=int, default=20)
            p.add_argument("--hold-s", type=float, default=3.0)
        if name == "overlap":
            p.add_argument("--repeats", type=int, default=4)
        if name == "mem":
            p.add_argument("--scenario", choices=("preload", "background", "fifty"), required=True)
            p.add_argument("--mode", choices=("p1", "p2"), default="p2")
            p.add_argument("--switches", type=int, default=50)
            p.add_argument("--gap", type=int, default=300)
    args = parser.parse_args()
    {"suite": cmd_suite, "current": cmd_current, "mem": cmd_mem, "zeropad": cmd_zeropad, "overlap": cmd_overlap}[args.command](args)


if __name__ == "__main__":
    main_cli()
