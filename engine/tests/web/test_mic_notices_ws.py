"""E-009 M1: lỗi micro tới giao diện đầu-cuối qua WebSocket thật.

Chuỗi thật trừ thu âm: capture_audio giả phát thông báo vào TranslateLiveRouter THẬT (đúng đầu nhận on_capture_notice mà Main nối cho
capture_audio), TranslateLive phát qua PublishSubtitlesRouter THẬT, máy chủ uvicorn+wsproto thật, máy khách WebSocket thật trên ổ cắm thô.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TESTS / "publish_subtitles"))
sys.path.insert(0, str(TESTS / "translate_live"))
from tl_support import FakeEventLog, FakePorts, SequentialIds, Timeline, capture_notice, final, make_config as live_config, profile, route_dict, session_request  # noqa: E402
from web_support import make_config, running_server  # noqa: E402
from ws_support import IDLE, WsClient, real_publish_router, routers_with_publish, subtitles_target, wait_until  # noqa: E402

from workflows.translate_live.entities import CAPTURE_NOTICE_LEVELS  # noqa: E402
from workflows.translate_live.routers import TranslateLiveRouter  # noqa: E402

CONTRACT_KEYS = ["seq", "channel", "engine_wall_ms", "subtitle", "notice"]
NOTICE_KEYS = ["session_id", "level", "code", "detail", "stream_ms"]
# (mã, detail, stream_ms): đúng bộ năm mã thu âm mà giao diện phải nhận (mic_silent... low_quality_microphone).
MIC_SEQUENCE = (
    ("mic_silent", "no_signal_5s", 5000),
    ("mic_lost", "device_removed", 8100),
    ("mic_recovered", "reopened", 12300),
    ("audio_dropped", "chunks=4", 13000),
    ("low_quality_microphone", "peak_below_-30dbfs", 14000),
)


class ForwardingPorts(FakePorts):
    """Cổng giả của chuỗi thu/nhận dạng/dịch, nhưng publish_* đi vào Router publish_subtitles thật (như Main nối)."""

    def __init__(self, timeline, route, publish_router):
        super().__init__(timeline, route)
        self._publish = publish_router

    def publish_item(self, payload):
        super().publish_item(payload)
        return self._publish.publish_item(payload)

    def publish_notice(self, payload):
        super().publish_notice(payload)
        return self._publish.publish_notice(payload)


@pytest.fixture
def chain():
    publish_router, _log = real_publish_router()
    timeline = Timeline()
    ports = ForwardingPorts(timeline, route_dict(), publish_router)
    live = TranslateLiveRouter(live_config(), FakeEventLog(timeline), ports, id_source=SequentialIds())
    assert live.apply_profile(profile()) == (200, None)
    with running_server(routers_with_publish(publish_router), make_config()) as (server, _):
        yield server, live, ports


def started(live) -> str:
    label, body = live.start_session(session_request())
    assert label == 200, body
    return body["session_id"]


def test_every_mic_notice_reaches_the_ui_in_order_with_the_right_level_and_shape_and_the_session_survives(chain):
    server, live, ports = chain
    with WsClient(server.port, subtitles_target("web-1", "0")) as ui:
        assert ui.accepted
        sid = started(live)
        for code, detail, stream_ms in MIC_SEQUENCE:
            assert live.on_capture_notice(capture_notice(sid, code, detail, stream_ms)) == (200, None)
        messages = ui.recv_all_json(1 + len(MIC_SEQUENCE))
        assert [m["notice"]["code"] for m in messages] == ["session_ready"] + [c for c, _, _ in MIC_SEQUENCE]
        for message in messages:
            assert list(message) == CONTRACT_KEYS and message["channel"] == "notice" and message["subtitle"] is None
            assert list(message["notice"]) == NOTICE_KEYS and message["notice"]["session_id"] == sid
        assert [m["seq"] for m in messages] == sorted(m["seq"] for m in messages) and len({m["seq"] for m in messages}) == len(messages)
        for message, (code, detail, stream_ms) in zip(messages[1:], MIC_SEQUENCE):
            assert message["notice"] == {
                "session_id": sid, "level": CAPTURE_NOTICE_LEVELS[code], "code": code, "detail": detail, "stream_ms": stream_ms,
            }
        assert {c: CAPTURE_NOTICE_LEVELS[c] for c, _, _ in MIC_SEQUENCE} == {
            "mic_silent": "warn", "mic_lost": "warn", "mic_recovered": "info", "audio_dropped": "warn", "low_quality_microphone": "warn",
        }
        # mic_lost không dừng phiên: không stop_capture/end_recognition, phiên vẫn chạy và phụ đề đi tiếp sau mic_recovered
        assert ports.count("stop_capture") == 0 and ports.count("end_recognition") == 0
        state = live.get_session_state()
        assert state[0] == 200 and state[1]["active"] is True and state[1]["current"]["session_id"] == sid
        assert live.on_final_segment(final(sid, 1, "xin chào.", 0, 1000)) == (200, None)
        subtitle = ui.recv_json()
        assert subtitle["channel"] == "subtitle" and subtitle["subtitle"]["kind"] == "source_final" and subtitle["subtitle"]["text"] == "xin chào."
        label, summary = live.stop_session({"session_id": sid})
        assert label == 200 and summary["ended_reason"] == "user_stop" and summary["error_code"] is None


def test_a_mic_notice_during_the_wrong_session_is_refused_and_not_shown(chain):
    server, live, ports = chain
    with WsClient(server.port, subtitles_target("web-1", "0")) as ui:
        sid = started(live)
        assert ui.recv_json()["notice"]["code"] == "session_ready"
        assert live.on_capture_notice(capture_notice("s20990101T000000-ffff", "mic_lost"))[0] == 409
        assert ui.recv(0.4) is IDLE  # nothing shown for a session that is not the current one
        assert wait_until(lambda: live.get_session_state()[1]["active"])
        live.stop_session({"session_id": sid})


def test_a_notice_without_detail_is_forwarded_with_a_null_detail(chain):
    server, live, _ = chain
    with WsClient(server.port, subtitles_target("web-1", "0")) as ui:
        sid = started(live)
        live.on_capture_notice(capture_notice(sid, "mic_lost", None, 0))
        messages = ui.recv_all_json(2)
        assert messages[1]["notice"] == {"session_id": sid, "level": "warn", "code": "mic_lost", "detail": None, "stream_ms": 0}
        live.stop_session({"session_id": sid})
