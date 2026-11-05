"""Bản giả và dụng cụ chung cho test publish_subtitles."""
from __future__ import annotations

import itertools
import threading

from workflows.publish_subtitles.adapters import read_workflow_configs
from workflows.publish_subtitles.entities import PublishSubtitlesConfig
from workflows.publish_subtitles.routers import PublishSubtitlesRouter

SESSION_ID = "s20261020T095300-a1b2"
OTHER_SESSION_ID = "s20261020T095301-c3d4"


class FakeClock:
    """Đồng hồ hệ thống giả: mỗi lần hỏi tăng 1 ms (engine_wall_ms xác định)."""

    def __init__(self, start: int = 1_000_000):
        self._counter = itertools.count(start)
        self._lock = threading.Lock()

    def wall_ms(self) -> int:
        with self._lock:
            return next(self._counter)


class FakeEventLog:
    """event_log giả: text chỉ được nhận khi allow_text (giống event_log thật khi log_text=false thì ném lỗi)."""

    def __init__(self, allow_text: bool = True, fail: bool = False):
        self.events: list[dict] = []
        self.allow_text = allow_text
        self.fail = fail
        self._lock = threading.Lock()

    def emit(self, stage, event, **fields):
        if self.fail:
            raise OSError("log disk gone")
        if fields.get("text") is not None and not self.allow_text:
            raise ValueError("text is only allowed while a session is open with log_text=True")
        with self._lock:
            self.events.append({"stage": stage, "event": event, "text": None, "segment_id": None, **fields})

    def of(self, event: str) -> list[dict]:
        with self._lock:
            return [e for e in self.events if e["event"] == event]


def make_config(**overrides) -> PublishSubtitlesConfig:
    return PublishSubtitlesConfig.from_values({**read_workflow_configs(), **overrides})


def make_router(log=None, **overrides) -> tuple[PublishSubtitlesRouter, FakeEventLog]:
    log = log or FakeEventLog()
    return PublishSubtitlesRouter(make_config(**overrides), log, clock=FakeClock()), log


def item(kind="source_final", segment_id=1, text="xin chào", stream_ms=1000, session_id=SESSION_ID, language="vi", prefix=None, lane_id=1):
    if kind == "source_partial" and prefix is None:
        prefix = 0
    return {
        "session_id": session_id, "lane_id": lane_id, "kind": kind, "segment_id": segment_id, "language": language, "text": text,
        "stable_prefix_chars": prefix, "stream_ms": stream_ms,
    }


def notice(code="session_ready", level="info", detail=None, stream_ms=None, session_id=SESSION_ID):
    return {"session_id": session_id, "level": level, "code": code, "detail": detail, "stream_ms": stream_ms}


def publish(router: PublishSubtitlesRouter, payload: dict) -> None:
    method = router.publish_notice if "level" in payload else router.publish_item
    assert method(payload) == (200, None)
