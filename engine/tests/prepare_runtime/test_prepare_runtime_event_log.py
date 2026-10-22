from __future__ import annotations

import dataclasses
import json
import os
import threading
import time
from pathlib import Path

import pytest

from pr_support import SESSION_A, SESSION_B, make_config, read_lines
from contract_types import object_keys
from workflows.prepare_runtime.entities import EventLogStateError, EventShapeError, LogEvent

LOG_EVENT_KEYS = object_keys("log_event")


def test_entity_fields_match_contract_log_event():
    assert [f.name for f in dataclasses.fields(LogEvent)] == LOG_EVENT_KEYS


def test_valid_event_has_15_keys_in_order_with_right_types(make_log):
    log = make_log()
    log.emit("capture", "chunk_dropped", stream_ms=120, count=3, value_ms=1.5, detail="x", client_id="c-1")
    (line,) = read_lines(log.current_path())
    record = json.loads(line)
    assert list(record) == LOG_EVENT_KEYS
    assert record["v"] == 1
    assert type(record["wall_ms"]) is int and type(record["mono_ms"]) is int
    assert (record["stage"], record["event"]) == ("capture", "chunk_dropped")
    assert record["session_id"] is None and record["segment_id"] is None
    assert record["stream_ms"] == 120 and record["count"] == 3 and record["value_ms"] == 1.5
    assert record["text"] is None and record["peer_wall_ms"] is None and record["clock_offset_ms"] is None
    log.close()


def test_non_ascii_detail_is_written_as_utf8(make_log):
    log = make_log()
    log.emit("pack", "pack_loaded", detail="gói tiếng Việt")
    raw = Path(log.current_path()).read_bytes()
    assert "gói tiếng Việt".encode("utf-8") in raw
    log.close()


@pytest.mark.parametrize(
    "args, kwargs",
    [
        (("nonsense", "session_start"), {}),
        (("session", "partial_emitted"), {}),
        (("session", "session_start"), {"session_id": "bad-id"}),
        (("session", "session_start"), {"session_id": 5}),
        (("asr", "final_emitted"), {"segment_id": 0}),
        (("asr", "final_emitted"), {"segment_id": True}),
        (("asr", "final_emitted"), {"stream_ms": -1}),
        (("asr", "final_emitted"), {"stream_ms": 1.5}),
        (("capture", "chunk_dropped"), {"count": 1.5}),
        (("session", "clock_offset_estimated"), {"clock_offset_ms": "1"}),
        (("ui", "ui_rendered"), {"peer_wall_ms": 1.5}),
        (("mt", "translate_done"), {"value_ms": "fast"}),
        (("mt", "translate_done"), {"value_ms": float("nan")}),
        (("asr", "final_emitted"), {"text": "hello"}),
        (("pack", "pack_loaded"), {"detail": "x" * 201}),
        (("pack", "pack_loaded"), {"detail": 5}),
        (("ui", "ui_rendered"), {"client_id": 7}),
    ],
)
def test_bad_event_is_rejected_and_nothing_written(make_log, log_dir, args, kwargs):
    log = make_log()
    with pytest.raises(EventShapeError):
        log.emit(*args, **kwargs)
    assert list(log_dir.iterdir()) == []
    log.close()


def test_event_shape_error_is_value_error():
    assert issubclass(EventShapeError, ValueError)


def test_detail_at_limit_is_accepted(make_log):
    log = make_log()
    log.emit("pack", "pack_loaded", detail="x" * 200)
    log.close()


def test_text_rejected_when_session_has_log_text_false(make_log):
    log = make_log()
    log.begin_session(SESSION_A, log_text=False)
    with pytest.raises(EventShapeError):
        log.emit("asr", "final_emitted", segment_id=1, text="hello")
    log.close()


def test_text_written_when_session_has_log_text_true(make_log):
    log = make_log()
    path = log.begin_session(SESSION_A, log_text=True)
    log.emit("asr", "final_emitted", segment_id=1, text="xin chào")
    record = json.loads(read_lines(path)[0])
    assert record["text"] == "xin chào"
    assert record["session_id"] == SESSION_A and record["segment_id"] == 1
    log.end_session()
    with pytest.raises(EventShapeError):
        log.emit("asr", "final_emitted", segment_id=1, text="after end")
    log.close()


def test_no_event_means_no_process_file(make_log, log_dir):
    log = make_log()
    assert log.current_path() is None
    log.close()
    assert list(log_dir.iterdir()) == []


def test_process_file_name_and_lazy_creation(make_log, log_dir):
    log = make_log()
    log.emit("machine", "hardware_inspected")
    name = Path(log.current_path()).name
    import re

    assert re.fullmatch(rf"engine-\d{{8}}T\d{{6}}Z-{os.getpid()}\.jsonl", name)
    assert [p.name for p in log_dir.iterdir()] == [name]
    log.close()


def test_begin_session_creates_file_immediately_and_returns_path(make_log, log_dir):
    log = make_log()
    path = log.begin_session(SESSION_A, log_text=False)
    assert Path(path) == log_dir / f"{SESSION_A}.jsonl"
    assert Path(path).exists() and Path(path).read_text() == ""
    assert log.current_path() == path
    log.close()


def test_events_follow_session_then_return_to_process_file(make_log, log_dir):
    log = make_log()
    log.emit("machine", "hardware_inspected")
    process_path = log.current_path()
    session_path = log.begin_session(SESSION_A, log_text=False)
    log.emit("session", "session_start")
    log.end_session()
    assert log.current_path() == process_path
    log.emit("machine", "tier_chosen")
    assert len(read_lines(process_path)) == 2
    assert len(read_lines(session_path)) == 1
    assert json.loads(read_lines(session_path)[0])["session_id"] == SESSION_A
    assert json.loads(read_lines(process_path)[1])["session_id"] is None
    log.close()


def test_begin_session_while_open_is_an_error(make_log):
    log = make_log()
    log.begin_session(SESSION_A, log_text=False)
    with pytest.raises(EventLogStateError):
        log.begin_session(SESSION_B, log_text=False)
    log.end_session()
    log.begin_session(SESSION_B, log_text=False)
    log.close()


def test_begin_session_rejects_bad_id(make_log):
    log = make_log()
    with pytest.raises(EventShapeError):
        log.begin_session("nope", log_text=False)
    log.close()


def test_end_session_without_session_is_noop(make_log):
    log = make_log()
    log.end_session()
    log.close()


def test_close_twice_is_fine_and_emit_after_close_fails(make_log):
    log = make_log()
    log.emit("machine", "hardware_inspected")
    log.close()
    log.close()
    with pytest.raises(EventLogStateError):
        log.emit("machine", "hardware_inspected")
    with pytest.raises(EventLogStateError):
        log.begin_session(SESSION_A, log_text=False)


def test_active_file_over_half_of_limit_drops_events(make_log):
    log = make_log(log_max_total_mb=1)
    cap = 0.5 * 1048576
    for _ in range(4000):
        log.emit("capture", "chunk_dropped", detail="x" * 100)
    assert log.dropped_count > 0
    assert os.path.getsize(log.current_path()) <= cap
    written = len(read_lines(log.current_path()))
    assert written + log.dropped_count == 4000
    log.close()


def test_session_file_also_obeys_active_cap(make_log):
    log = make_log(log_max_total_mb=1)
    path = log.begin_session(SESSION_A, log_text=False)
    for _ in range(4000):
        log.emit("capture", "chunk_dropped", detail="x" * 100)
    assert log.dropped_count > 0
    assert os.path.getsize(path) <= 0.5 * 1048576
    log.close()


def test_eight_threads_write_whole_lines(make_log):
    log = make_log()
    barrier = threading.Barrier(8)

    def work(n: int):
        barrier.wait()
        for i in range(1000):
            log.emit("capture", "chunk_dropped", count=n * 1000 + i, detail="t" * 50)

    threads = [threading.Thread(target=work, args=(n,)) for n in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    lines = read_lines(log.current_path())
    assert len(lines) == 8000
    counts = {json.loads(line)["count"] for line in lines}
    assert counts == set(range(8000))
    log.close()


def test_ten_thousand_events_under_five_seconds(make_log, capsys):
    log = make_log()
    started = time.perf_counter()
    for i in range(10_000):
        log.emit("asr", "partial_emitted", segment_id=1, stream_ms=i, value_ms=1.25, count=i)
    elapsed = time.perf_counter() - started
    log.close()
    with capsys.disabled():
        print(f"\n[measure] 10000 events in {elapsed:.3f}s (dev machine, not an official benchmark)")
    assert elapsed < 5.0
