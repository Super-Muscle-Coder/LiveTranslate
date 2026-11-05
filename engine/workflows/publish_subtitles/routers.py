from __future__ import annotations

import re

from .adapters import SystemClock
from .entities import (
    CLOCK_PROBE_KEYS,
    DISPLAY_ITEM_KEYS,
    DISPLAY_KINDS,
    KIND_PARTIAL,
    NOTICE_CODES,
    NOTICE_LEVELS,
    RENDER_ACK_KEYS,
    SESSION_NOTICE_KEYS,
    SUBSCRIBER_WAIT_KEYS,
    PublishSubtitlesConfig,
)
from .services import PublishSubtitlesService, Subscriber


ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_READY = "ERR_NOT_READY"


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _exact_keys(value, keys: tuple, what: str) -> None:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{what} must be an object with exactly the keys {', '.join(keys)}")


class PublishSubtitlesRouter:
    """Khuôn Routers của plan E-006: mỗi điểm giao tiếp là một phương thức, nhận dict, trả (nhãn, thân).

    Hợp đồng chỉ có nhãn 200 cho hai điểm trong tiến trình: đầu vào sai hình dạng là lỗi lập trình (ValueError).
    subscribe/unsubscribe là API nội bộ cho lớp HTTP/WebSocket của E-007, không phải điểm giao tiếp.
    """

    def __init__(self, config: PublishSubtitlesConfig, event_log, *, clock=None) -> None:
        self._session_re = re.compile(config.session_id_pattern)
        self._language_re = re.compile(config.language_code_pattern)
        self._client_re = re.compile(config.client_id_pattern)
        self._service = PublishSubtitlesService(config, event_log, clock or SystemClock())

    # address: "publish_display_item"
    def publish_item(self, payload: dict) -> tuple[int, None]:
        self._check_item(payload)
        self._service.publish_item(payload)
        return 200, None

    # address: "publish_session_notice"
    def publish_notice(self, payload: dict) -> tuple[int, None]:
        self._check_notice(payload)
        self._service.publish_notice(payload)
        return 200, None

    # address: "WS-MSG render_ack" (hợp đồng chỉ có nhãn 200: bản tin sai hình dạng là ValueError, lớp WebSocket bỏ và ghi một dòng)
    def acknowledge_render(self, payload: dict) -> tuple[int, None]:
        _exact_keys(payload, RENDER_ACK_KEYS, "render_ack")
        self._client_id(payload["client_id"])
        self._session_id(payload["session_id"])
        if not _is_int(payload["seq"]) or payload["seq"] < 0:
            raise ValueError("seq must be an integer >= 0")
        if not _is_int(payload["rendered_wall_ms"]) or payload["rendered_wall_ms"] < 0:
            raise ValueError("rendered_wall_ms must be an integer >= 0")
        self._service.acknowledge_render(payload)
        return 200, None

    # address: "POST /clock/probe"
    def probe_clock(self, payload: dict) -> tuple[int, dict]:
        try:
            _exact_keys(payload, CLOCK_PROBE_KEYS, "clock_probe")
            self._client_id(payload["client_id"])
            if not _is_int(payload["client_wall_ms"]) or payload["client_wall_ms"] < 0:
                raise ValueError("client_wall_ms must be an integer >= 0")
        except ValueError as exc:
            return 400, {"code": ERR_VALIDATION, "message": "invalid clock_probe", "details": str(exc)}
        return 200, self._service.probe_clock(payload)

    # address: "GET /subtitles/transcript" (hợp đồng 1.3.0, input none: query lạ bị lớp HTTP từ chối 400 như mọi GET input none)
    def get_transcript(self) -> tuple[int, dict]:
        return 200, self._service.get_transcript()

    # address: "wait_for_subscriber" (engine replay-web). Đầu vào sai hình dạng là lỗi lập trình (ValueError); hết hạn là 503.
    def wait_for_subscriber(self, payload: dict) -> tuple[int, dict]:
        _exact_keys(payload, SUBSCRIBER_WAIT_KEYS, "subscriber_wait")
        if not _is_int(payload["timeout_ms"]) or payload["timeout_ms"] < 0:
            raise ValueError("timeout_ms must be an integer >= 0")
        info = self._service.wait_for_subscriber(payload["timeout_ms"])
        if info is None:
            return 503, {"code": ERR_NOT_READY, "message": "no UI connected", "details": "no UI opened the subtitle stream and probed the clock"}
        return 200, info

    # ---- API nội bộ cho E-007 ----
    def subscribe(self, client_id: str, last_seq: int) -> Subscriber:
        self._client_id(client_id)
        if not _is_int(last_seq) or last_seq < 0:
            raise ValueError("last_seq must be an integer >= 0")
        return self._service.subscribe(client_id, last_seq)

    def unsubscribe(self, subscriber: Subscriber) -> None:
        self._service.unsubscribe(subscriber)

    @property
    def last_seq(self) -> int:
        return self._service.last_seq

    # ---- kiểm hình dạng ----
    def _client_id(self, value) -> None:
        if not isinstance(value, str) or not self._client_re.fullmatch(value):
            raise ValueError("client_id must be 1 to 64 characters of a-z, 0-9 and '-'")

    def _session_id(self, value) -> None:
        if not isinstance(value, str) or not self._session_re.fullmatch(value):
            raise ValueError("session_id does not match formats.id")

    def _check_item(self, item) -> None:
        _exact_keys(item, DISPLAY_ITEM_KEYS, "display_item")
        self._session_id(item["session_id"])
        if not _is_int(item["lane_id"]) or item["lane_id"] < 1:
            raise ValueError("lane_id must be an integer >= 1")
        if item["kind"] not in DISPLAY_KINDS:
            raise ValueError("kind is not a display_item kind")
        if not _is_int(item["segment_id"]) or item["segment_id"] < 1:
            raise ValueError("segment_id must be an integer >= 1")
        if not isinstance(item["language"], str) or not self._language_re.fullmatch(item["language"]):
            raise ValueError("language is not a language code")
        if not isinstance(item["text"], str):
            raise ValueError("text must be a string")
        prefix = item["stable_prefix_chars"]
        if item["kind"] == KIND_PARTIAL:
            if not _is_int(prefix) or prefix < 0:
                raise ValueError("stable_prefix_chars must be an integer >= 0 for source_partial")
        elif prefix is not None:
            raise ValueError("stable_prefix_chars must be null unless kind is source_partial")
        if not _is_int(item["stream_ms"]) or item["stream_ms"] < 0:
            raise ValueError("stream_ms must be an integer >= 0")

    def _check_notice(self, notice) -> None:
        _exact_keys(notice, SESSION_NOTICE_KEYS, "session_notice")
        self._session_id(notice["session_id"])
        if notice["level"] not in NOTICE_LEVELS:
            raise ValueError("level is not a notice level")
        if notice["code"] not in NOTICE_CODES:
            raise ValueError("code is not a notice_code")
        if notice["detail"] is not None and not isinstance(notice["detail"], str):
            raise ValueError("detail must be a string or null")
        stream_ms = notice["stream_ms"]
        if stream_ms is not None and (not _is_int(stream_ms) or stream_ms < 0):
            raise ValueError("stream_ms must be an integer >= 0 or null")
