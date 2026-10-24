"""E-007b Việc 3: hai điểm giao tiếp giao diện của publish_subtitles (render_ack, clock/probe), mức Router/Services."""
from __future__ import annotations

import pytest
from ps_support import OTHER_SESSION_ID, SESSION_ID, FakeEventLog, make_router

CLIENT = "web-1"


def ack(**overrides) -> dict:
    return {"client_id": CLIENT, "session_id": SESSION_ID, "seq": 7, "rendered_wall_ms": 1_700_000_000_123, **overrides}


def probe(**overrides) -> dict:
    return {"client_id": CLIENT, "client_wall_ms": 1_000_250, **overrides}


def test_valid_render_ack_logs_exactly_one_ui_rendered_with_the_contract_fields():
    router, log = make_router()
    assert router.acknowledge_render(ack()) == (200, None)
    (event,) = log.events
    assert (event["stage"], event["event"]) == ("ui", "ui_rendered")
    assert event["session_id"] == SESSION_ID and event["count"] == 7
    assert event["peer_wall_ms"] == 1_700_000_000_123 and event["client_id"] == CLIENT
    assert event["text"] is None


def test_render_ack_uses_the_session_of_the_ack_not_of_the_latest_publish():
    router, log = make_router()
    router.acknowledge_render(ack(session_id=OTHER_SESSION_ID))
    assert log.events[0]["session_id"] == OTHER_SESSION_ID


BAD_ACKS = {
    "missing key": lambda: {k: v for k, v in ack().items() if k != "seq"},
    "extra key": lambda: ack(extra=1),
    "not an object": lambda: ["client_id"],
    "none": lambda: None,
    "seq bool": lambda: ack(seq=True),
    "seq string": lambda: ack(seq="7"),
    "seq float": lambda: ack(seq=7.0),
    "seq negative": lambda: ack(seq=-1),
    "wall bool": lambda: ack(rendered_wall_ms=True),
    "wall string": lambda: ack(rendered_wall_ms="1"),
    "wall negative": lambda: ack(rendered_wall_ms=-5),
    "client upper": lambda: ack(client_id="Web-1"),
    "client empty": lambda: ack(client_id=""),
    "client long": lambda: ack(client_id="a" * 65),
    "client space": lambda: ack(client_id="web 1"),
    "client number": lambda: ack(client_id=1),
    "session bad": lambda: ack(session_id="s2026"),
    "session none": lambda: ack(session_id=None),
}


@pytest.mark.parametrize("name", list(BAD_ACKS))
def test_malformed_render_ack_is_rejected_and_logs_nothing(name):
    router, log = make_router()
    with pytest.raises(ValueError):
        router.acknowledge_render(BAD_ACKS[name]())
    assert log.events == []


def test_render_ack_log_failure_never_raises_and_warns_once(capsys):
    router, _ = make_router(log=FakeEventLog(fail=True))
    assert router.acknowledge_render(ack()) == (200, None)
    assert router.acknowledge_render(ack(seq=8)) == (200, None)
    err = capsys.readouterr().err
    assert err.count("event log failed") == 1 and CLIENT not in err and SESSION_ID not in err


def test_probe_reply_has_exactly_the_contract_keys_and_echoes_the_client_clock_verbatim():
    router, _ = make_router()
    label, body = router.probe_clock(probe())
    assert label == 200 and list(body) == ["client_wall_ms", "engine_wall_ms"]
    assert body["client_wall_ms"] == 1_000_250
    assert body["engine_wall_ms"] == 1_000_000  # đồng hồ giả tiêm vào, lần hỏi đầu tiên


def test_probe_logs_clock_offset_as_client_minus_engine():
    router, log = make_router()
    router.probe_clock(probe(client_wall_ms=1_000_250))  # engine_wall_ms = 1_000_000
    router.probe_clock(probe(client_wall_ms=999_000))    # engine_wall_ms = 1_000_001
    first, second = log.of("clock_offset_estimated")
    assert (first["stage"], first["client_id"], first["clock_offset_ms"]) == ("session", CLIENT, 250)
    assert second["clock_offset_ms"] == 999_000 - 1_000_001
    for event in (first, second):
        assert "session_id" not in event  # event_log gắn phiên đang mở, hoặc null khi không có phiên


@pytest.mark.parametrize("payload", [
    {"client_id": CLIENT}, {"client_wall_ms": 1}, probe(extra=1), probe(client_wall_ms=True), probe(client_wall_ms="5"),
    probe(client_wall_ms=1.5), probe(client_wall_ms=-1), probe(client_id="UP"), probe(client_id=""), probe(client_id="a" * 65),
    probe(client_id=None), [], None, "x",
])
def test_malformed_probe_is_400_err_validation_and_logs_nothing(payload):
    router, log = make_router()
    label, body = router.probe_clock(payload)
    assert label == 400 and set(body) == {"code", "message", "details"} and body["code"] == "ERR_VALIDATION"
    assert log.events == []


def test_probe_log_failure_still_answers_200(capsys):
    router, _ = make_router(log=FakeEventLog(fail=True))
    label, body = router.probe_clock(probe())
    assert label == 200 and body["client_wall_ms"] == 1_000_250
    assert capsys.readouterr().err.count("event log failed") == 1
