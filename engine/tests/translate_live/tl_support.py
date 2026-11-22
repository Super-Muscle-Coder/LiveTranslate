"""Bản giả và dụng cụ chung cho test translate_live: mọi cổng là Router giả ghi lại thứ tự lời gọi."""
from __future__ import annotations

import threading
import time
import tomllib
from pathlib import Path

from workflows.translate_live.adapters import PipelinePorts, read_workflow_configs
from workflows.translate_live.entities import TranslateLiveConfig
from workflows.translate_live.routers import TranslateLiveRouter

ENGINE_DIR = Path(__file__).resolve().parents[2]
SESSION_ID = "s20261020T095300-a1b2"
OTHER_SESSION_ID = "s20261020T095399-c3d4"
VI_EN = {"source_lang": "vi", "target_lang": "en"}
VI_VI = {"source_lang": "vi", "target_lang": "vi"}
CHUNK_MS = 30


def shared_toml() -> dict:
    with open(ENGINE_DIR / "configs" / "shared_values.toml", "rb") as f:
        return tomllib.load(f)


def make_config(*, max_lanes: int | None = None, sentence_assembly: bool = False, **overrides) -> TranslateLiveConfig:
    return TranslateLiveConfig.from_values(
        shared_toml()["audio_pcm_format"], "9.9.9-test", "8.8.8-test", {**read_workflow_configs(), **overrides},
        max_lanes=max_lanes if max_lanes is not None else shared_toml()["max_lanes"], sentence_assembly=sentence_assembly,
    )


def pack_dict(pack_id: str, kind: str, engine_type: str, directions=()) -> dict:
    return {
        "pack_id": pack_id, "version": "1.0.0", "kind": kind, "engine_type": engine_type, "directions": list(directions),
        "languages": [], "commit_mode": None, "needs_punctuation": False, "recommended_threads": 1,
        "files_dir": "C:\\packs\\" + pack_id, "glossary_file": None,
    }


def route_dict(direction=VI_EN, mt: bool = True, pivot: bool = False, punct: bool = False) -> dict:
    hops = []
    if mt:
        hops = [{"hop_direction": dict(direction), "pack": pack_dict("mt-test", "mt", "ct2_seq2seq", [dict(direction)])}]
    return {
        "direction": dict(direction), "pivot_used": pivot, "vad_pack": pack_dict("vad-test", "vad", "silero_vad"),
        "asr_pack": pack_dict("asr-test", "asr", "sherpa_offline_transducer"), "punct_pack": pack_dict("punct-test", "punct", "onnx_token_classifier") if punct else None, "mt_hops": hops,
    }


def tuning(**overrides) -> dict:
    base = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
    return {**base, **overrides}


def profile(**overrides) -> dict:
    base = {
        "tier": "minimum", "tier_source": "calibration", "tuning": tuning(), "measurements": None, "advice": [],
        "calibrated_wall_ms": 1_700_000_000_000, "pack_fingerprint": "abc",
    }
    return {**base, **overrides}


def file_source(path: str = "C:\\audio\\in.wav", factor: float = 1.0) -> dict:
    return {"kind": "file", "device_name": None, "host_api": None, "file_path": path, "realtime_factor": factor}


def mic_source() -> dict:
    return {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0}


def lane_of(direction=VI_EN) -> dict:
    """Một lane_request từ một direction (đích trùng nguồn = chỉ phụ đề)."""
    return {"source_lang": direction["source_lang"], "target_langs": [direction["target_lang"]]}


def session_request(direction=VI_EN, source=None, log_text=False, lanes=None) -> dict:
    """session_request 2.0.0; mặc định một làn dựng từ direction."""
    return {"source": source or mic_source(), "lanes": lanes if lanes is not None else [lane_of(direction)], "log_text": log_text}


def file_request(direction=VI_EN, source=None, log_text=True, tuning_value=None) -> dict:
    return {"source": source or file_source(), "direction": dict(direction), "log_text": log_text, "tuning": tuning_value or tuning()}


def partial(session_id, segment_id=1, text="xin", prefix=1, start_ms=500, update_index=1, language="vi") -> dict:
    return {
        "session_id": session_id, "lane_id": 1, "segment_id": segment_id, "language": language, "text": text,
        "stable_prefix_chars": prefix, "start_stream_ms": start_ms, "update_index": update_index,
    }


def final(session_id, segment_id=1, text="xin chào.", start_ms=500, end_ms=1500, language="vi", forced=False) -> dict:
    return {
        "session_id": session_id, "lane_id": 1, "segment_id": segment_id, "language": language, "text": text,
        "start_stream_ms": start_ms, "end_stream_ms": end_ms, "forced_cut": forced,
    }


def capture_notice(session_id, code, detail=None, stream_ms=0) -> dict:
    return {"session_id": session_id, "code": code, "detail": detail, "stream_ms": stream_ms}


def wait_until(predicate, timeout: float = 5.0, message: str = "condition not reached") -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.005)
    raise AssertionError(message)


class Timeline:
    """Một danh sách sự kiện có thứ tự dùng chung cho cổng giả và nhật ký giả."""

    def __init__(self):
        self._lock = threading.Lock()
        self.entries: list[tuple] = []

    def add(self, *entry) -> None:
        with self._lock:
            self.entries.append(entry)

    def names(self, kinds=None) -> list[str]:
        with self._lock:
            return [e[1] for e in self.entries if kinds is None or e[0] in kinds]


class FakeEventLog:
    def __init__(self, timeline: Timeline, fail_begin: bool = False):
        self.timeline = timeline
        self.events: list[dict] = []
        self.open_session: str | None = None
        self.fail_begin = fail_begin
        self._lock = threading.Lock()

    def begin_session(self, session_id, log_text):
        if self.fail_begin:
            raise RuntimeError("log cannot open")
        self.open_session = session_id
        self.timeline.add("log", "begin_session", session_id, log_text)
        return f"C:\\logs\\{session_id}.jsonl"

    def end_session(self):
        self.open_session = None
        self.timeline.add("log", "end_session")

    def emit(self, stage, event, **fields):
        with self._lock:
            self.events.append({"stage": stage, "event": event, **fields})
        self.timeline.add("log", event)

    def of(self, event: str) -> list[dict]:
        with self._lock:
            return [e for e in self.events if e["event"] == event]


class FakePorts:
    """Mọi cổng: ghi (kind='port', tên) vào timeline, trả mặc định hoặc kết quả của override[tên](payload)."""

    def __init__(self, timeline: Timeline, route: dict):
        self.timeline = timeline
        self.route = route
        self.routes_by_direction: dict = {}
        self.overrides: dict = {}
        self.payloads: dict[str, list] = {}
        self.threads: dict[str, list] = {}
        self.items: list[dict] = []
        self.notices: list[dict] = []
        self.chunks_total = 100
        self.chunks_dropped = 2
        self._lock = threading.Lock()

    def _call(self, name, payload, default):
        self.timeline.add("port", name)
        with self._lock:
            self.payloads.setdefault(name, []).append(payload)
            self.threads.setdefault(name, []).append(threading.current_thread())
        if name in self.overrides:
            return self.overrides[name](payload)
        return default() if callable(default) else default

    def resolve_route(self, payload):
        # routes_by_direction[(nguồn, đích)] cho test nhiều làn; mặc định mọi chiều trả self.route.
        return self._call("resolve_route", payload, lambda: (200, self.routes_by_direction.get(
            (payload["source_lang"], payload["target_lang"]), self.route)))

    def start_capture(self, payload):
        return self._call("start_capture", payload, (200, None))

    def stop_capture(self, payload):
        return self._call("stop_capture", payload, lambda: (200, {
            "session_id": payload["session_id"], "chunks_total": self.chunks_total,
            "chunks_dropped": self.chunks_dropped, "native_sample_rate": 16000,
        }))

    def begin_recognition(self, payload):
        return self._call("begin_recognition", payload, (200, None))

    def end_recognition(self, payload):
        return self._call("end_recognition", payload, (200, None))

    def set_lane_gate(self, payload):
        return self._call("set_lane_gate", payload, (200, None))

    def begin_translation(self, payload):
        return self._call("begin_translation", payload, (200, None))

    def translate_sentence(self, payload):
        label, body = self._call("translate_sentence", payload, lambda: (200, [{
            "session_id": payload["session_id"], "lane_id": payload["lane_id"], "segment_id": payload["segment_id"],
            "target_lang": "en", "text": "T:" + payload["text"],
        }]))
        if label == 200 and isinstance(body, dict):
            # Các override viết cho một đích trả một translated_segment; hợp đồng 2.0.0 trả list[translated_segment] (một phần tử mỗi đích).
            body = [{**body, "lane_id": payload["lane_id"]}]
        return label, body

    def end_translation(self, payload):
        return self._call("end_translation", payload, (200, None))

    def wait_for_subscriber(self, payload):
        return self._call("wait_for_subscriber", payload, (200, {"client_id": "web-1", "clock_offset_ms": 5}))

    def publish_item(self, payload):
        self.timeline.add("publish", payload["kind"], payload["segment_id"])
        with self._lock:
            self.items.append(payload)
        return 200, None

    def publish_notice(self, payload):
        self.timeline.add("publish", "notice:" + payload["code"])
        with self._lock:
            self.notices.append(payload)
        return 200, None

    def count(self, name: str) -> int:
        with self._lock:
            return len(self.payloads.get(name, []))

    def items_of(self, kind: str) -> list[dict]:
        with self._lock:
            return [i for i in self.items if i["kind"] == kind]

    def notice_codes(self) -> list[str]:
        with self._lock:
            return [n["code"] for n in self.notices]


class SequentialIds:
    def __init__(self):
        self._n = 0

    def new(self) -> str:
        self._n += 1
        return SESSION_ID if self._n == 1 else f"s20261020T0953{self._n:02d}-a1b2"


class Harness:
    def __init__(self, mt: bool = True, direction=VI_EN, clock=None, **config_overrides):
        self.timeline = Timeline()
        self.log = FakeEventLog(self.timeline)
        self.ports = FakePorts(self.timeline, route_dict(direction, mt=mt))
        self.config = make_config(**config_overrides)
        self.router = TranslateLiveRouter(self.config, self.log, self.ports, id_source=SequentialIds(), clock=clock)

    def ready(self) -> None:
        assert self.router.apply_profile(profile()) == (200, None)

    def start(self, **kwargs):
        return self.router.start_session(session_request(**kwargs))

    def start_ok(self, **kwargs) -> dict:
        label, body = self.start(**kwargs)
        assert label == 200, body
        return body

    def stop(self, session_id=SESSION_ID):
        return self.router.stop_session({"session_id": session_id})

    def state(self) -> dict:
        label, body = self.router.get_session_state()
        assert label == 200
        return body

    def wait_inactive(self) -> None:
        wait_until(lambda: not self.state()["active"] and self.timeline.names({"log"}).count("end_session") >= 1, message="session did not end")
