"""E-007a Việc 6: khóa hai hành vi của E-006 chưa có test — lỗi đến gần đồng thời (C5) và 'lỗi thắng' khi nguồn kết thúc (C6).

Cách dựng điều kiện đua một cách xác định: cổng stop_capture giả chặn trên một sự kiện, nên phiên đang dừng (STOPPING) nhưng
vẫn còn nhận chữ (accepting) khi sự kiện thứ hai tới; chỉ khi test thả sự kiện thì luồng dừng mới chạy tiếp.
"""
from __future__ import annotations

import threading

from tl_support import SESSION_ID, Harness, capture_notice, final, wait_until

GATE_TIMEOUT_S = 5.0


def gated_stop(h: Harness) -> threading.Event:
    """stop_capture chờ tới khi test thả cổng; trả sự kiện 'đã vào dừng' bằng thuộc tính của h."""
    gate, entered = threading.Event(), threading.Event()
    h.entered_stop = entered
    original = h.ports.stop_capture

    def blocked(payload):
        entered.set()
        assert gate.wait(GATE_TIMEOUT_S), "test never released the stop gate"
        return original(payload)

    h.ports.stop_capture = blocked
    return gate


def started_with_gate() -> tuple[Harness, threading.Event]:
    h = Harness()
    h.ready()
    gate = gated_stop(h)
    h.start_ok()
    return h, gate


def failure(detail="RuntimeError", stream_ms=4200) -> dict:
    return {"session_id": SESSION_ID, "detail": detail, "stream_ms": stream_ms}


def error_notices(h: Harness) -> list[dict]:
    return [n for n in h.ports.notices if n["level"] == "error"]


def test_two_recognition_failures_at_once_give_one_notice_one_end_one_stop():
    h, gate = started_with_gate()
    first = h.router.on_recognition_failure(failure("first"))
    assert first == (200, None) and h.entered_stop.wait(GATE_TIMEOUT_S)
    second = h.router.on_recognition_failure(failure("second"))  # phiên đang dừng mà vẫn còn nhận: lỗi thứ hai tới gần đồng thời
    assert second == (200, None)
    gate.set()
    h.wait_inactive()
    assert [n["detail"] for n in error_notices(h)] == ["first"]
    assert len(h.log.of("session_error")) == 1 and len(h.log.of("session_end")) == 1
    assert h.ports.count("stop_capture") == 1 and h.ports.count("end_recognition") == 1
    label, summary = h.stop()
    assert label == 200 and (summary["ended_reason"], summary["error_code"]) == ("error", "ERR_INTERNAL")


def test_recognition_failure_then_translation_failure_give_one_notice_one_end_one_stop():
    h, gate = started_with_gate()

    def broken(_payload):
        raise RuntimeError("model died")

    h.ports.overrides["translate_sentence"] = broken
    assert h.router.on_recognition_failure(failure("asr")) == (200, None)
    assert h.entered_stop.wait(GATE_TIMEOUT_S)
    assert h.router.on_final_segment(final(SESSION_ID, 1, end_ms=4000)) == (200, None)  # còn nhận: bộ dịch sẽ lỗi lần thứ hai
    wait_until(lambda: h.ports.count("translate_sentence") == 1, message="translator never ran")
    gate.set()
    h.wait_inactive()
    assert [n["code"] for n in error_notices(h)] == ["recognition_failed"]
    assert len(h.log.of("session_error")) == 1 and len(h.log.of("session_end")) == 1
    assert h.ports.count("stop_capture") == 1
    assert h.stop()[1]["ended_reason"] == "error"


def test_translation_failure_then_recognition_failure_give_one_notice_one_end_one_stop():
    h = Harness()
    h.ready()
    gate = gated_stop(h)
    h.ports.overrides["translate_sentence"] = lambda payload: (_ for _ in ()).throw(RuntimeError("model died"))
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1, end_ms=4000))
    assert h.entered_stop.wait(GATE_TIMEOUT_S)
    assert h.router.on_recognition_failure(failure("asr")) == (200, None)
    gate.set()
    h.wait_inactive()
    assert [n["code"] for n in error_notices(h)] == ["translation_failed"]
    assert len(h.log.of("session_error")) == 1 and len(h.log.of("session_end")) == 1
    assert h.ports.count("stop_capture") == 1


def test_error_wins_when_source_ended_arrives_after_the_failure():
    h, gate = started_with_gate()
    h.router.on_recognition_failure(failure("first-error"))
    assert h.entered_stop.wait(GATE_TIMEOUT_S)
    assert h.router.on_capture_notice(capture_notice(SESSION_ID, "source_ended", None, 9000)) == (200, None)
    gate.set()
    h.wait_inactive()
    label, summary = h.stop()
    assert label == 200 and (summary["ended_reason"], summary["error_code"]) == ("error", "ERR_INTERNAL")
    assert [e["detail"] for e in h.log.of("session_end")] == ["ended_reason=error"]
    assert h.ports.count("stop_capture") == 1
    assert "source_ended" in h.ports.notice_codes() and "recognition_failed" in h.ports.notice_codes()


def test_error_wins_when_the_failure_arrives_after_source_ended():
    h, gate = started_with_gate()
    h.router.on_capture_notice(capture_notice(SESSION_ID, "source_ended", None, 9000))
    assert h.entered_stop.wait(GATE_TIMEOUT_S)  # đã đi vào dừng với lý do source_ended
    h.router.on_recognition_failure(failure("late-error"))
    gate.set()
    h.wait_inactive()
    label, summary = h.stop()
    assert label == 200 and (summary["ended_reason"], summary["error_code"]) == ("error", "ERR_INTERNAL")
    assert [e["detail"] for e in h.log.of("session_end")] == ["ended_reason=error"]
    assert h.ports.count("stop_capture") == 1 and len(h.log.of("session_error")) == 1


def test_source_ended_alone_still_ends_with_source_ended_and_no_error_code():
    h, gate = started_with_gate()
    h.router.on_capture_notice(capture_notice(SESSION_ID, "source_ended", None, 9000))
    assert h.entered_stop.wait(GATE_TIMEOUT_S)
    gate.set()
    h.wait_inactive()
    label, summary = h.stop()
    assert (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert h.log.of("session_error") == [] and error_notices(h) == []
