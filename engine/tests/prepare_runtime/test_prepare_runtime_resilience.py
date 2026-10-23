from __future__ import annotations

import errno
import json
import sys
import threading
from pathlib import Path

import pytest

from pr_support import SESSION_A, SESSION_B, read_lines
from workflows.prepare_runtime.adapters import LogFiles
from workflows.prepare_runtime.entities import EventShapeError
from workflows.prepare_runtime.services import PrepareRuntimeService

LOG_EVENT_KEYS = 15


class FlakyFiles(LogFiles):
    """Bộ chứa tệp giả: ném OSError ở bước được chọn cho tới khi `error` được đặt về None."""

    def __init__(self, error: OSError | None = None, fail_on: str = "write_line") -> None:
        self.error = error
        self.fail_on = fail_on

    def _maybe_fail(self, step: str) -> None:
        if self.error is not None and self.fail_on == step:
            raise self.error

    def write_line(self, handle, line):
        self._maybe_fail("write_line")
        return super().write_line(handle, line)

    def open_append(self, path):
        self._maybe_fail("open_append")
        return super().open_append(path)


def make_flaky_log(make_config, log_dir, files):
    from workflows.prepare_runtime.adapters import SystemClock

    return PrepareRuntimeService(make_config(log_dir), files, SystemClock()).prepare()


@pytest.fixture
def flaky_log(log_dir):
    from pr_support import make_config

    def make(files):
        return make_flaky_log(make_config, log_dir, files)

    return make


@pytest.mark.parametrize("fail_on", ["write_line", "open_append"])
def test_disk_error_never_propagates_and_is_counted(flaky_log, fail_on, capsys):
    files = FlakyFiles(OSError(errno.ENOSPC, "disk full"), fail_on)
    log = flaky_log(files)
    for _ in range(5):
        log.emit("machine", "hardware_inspected")
    assert log.dropped_count == 5
    err = capsys.readouterr().err
    assert err.count("event_log:") == 1
    assert "errno 28" in err
    log.close()


def test_one_warning_per_error_kind(flaky_log, capsys):
    files = FlakyFiles(OSError(errno.ENOSPC, "disk full"))
    log = flaky_log(files)
    for _ in range(3):
        log.emit("machine", "hardware_inspected")
    files.error = PermissionError(errno.EACCES, "denied")
    for _ in range(3):
        log.emit("machine", "hardware_inspected")
    assert log.dropped_count == 6
    assert capsys.readouterr().err.count("event_log:") == 2
    log.close()


def test_recovers_when_disk_recovers(flaky_log, log_dir, capsys):
    files = FlakyFiles(OSError(errno.ENOSPC, "disk full"))
    log = flaky_log(files)
    log.emit("machine", "hardware_inspected")
    files.error = None
    log.emit("machine", "tier_chosen")
    log.emit("machine", "calibration_run")
    assert log.dropped_count == 1
    lines = read_lines(log.current_path())
    assert [json.loads(x)["event"] for x in lines] == ["tier_chosen", "calibration_run"]
    capsys.readouterr()
    log.close()


def test_session_write_failure_does_not_leak_into_process_file(flaky_log, capsys):
    files = FlakyFiles()
    log = flaky_log(files)
    log.emit("machine", "hardware_inspected")
    process_path = log.current_path()
    session_path = log.begin_session(SESSION_A, False)
    files.error = OSError(errno.EIO, "io")
    log.emit("capture", "device_opened")
    files.error = None
    log.emit("capture", "device_recovered")
    log.end_session()
    assert log.dropped_count == 1
    assert [json.loads(x)["event"] for x in read_lines(session_path)] == ["device_recovered"]
    assert [json.loads(x)["event"] for x in read_lines(process_path)] == ["hardware_inspected"]
    capsys.readouterr()
    log.close()


def test_begin_session_survives_open_failure(flaky_log, capsys):
    files = FlakyFiles(OSError(errno.EACCES, "denied"), "open_append")
    log = flaky_log(files)
    path = log.begin_session(SESSION_A, False)
    assert path.endswith(SESSION_A + ".jsonl")
    log.emit("capture", "device_opened")
    assert log.dropped_count == 1
    files.error = None
    log.emit("capture", "device_recovered")
    log.end_session()
    assert [json.loads(x)["event"] for x in read_lines(path)] == ["device_recovered"]
    capsys.readouterr()
    log.close()


def test_shape_errors_still_raise_even_with_broken_disk(flaky_log):
    files = FlakyFiles(OSError(errno.ENOSPC, "disk full"))
    log = flaky_log(files)
    with pytest.raises(EventShapeError):
        log.emit("machine", "not_an_event")
    assert log.dropped_count == 0
    log.close()


@pytest.fixture
def tiny_switch_interval():
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    yield
    sys.setswitchinterval(old)


THREADS = 8
PER_THREAD = 400


def _emit_many(log, thread_no: int) -> None:
    for i in range(PER_THREAD):
        log.emit("capture", "chunk_dropped", count=thread_no * PER_THREAD + i, detail=f"t{thread_no}")


def _run_threads(target, count: int) -> None:
    threads = [threading.Thread(target=target, args=(n,)) for n in range(count)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def test_eight_threads_keep_every_line_whole_and_counted(make_log, tiny_switch_interval):
    log = make_log()
    _run_threads(lambda n: _emit_many(log, n), THREADS)
    path = log.current_path()
    lines = read_lines(path)
    for line in lines:
        assert len(json.loads(line)) == LOG_EVENT_KEYS
    assert len(lines) == THREADS * PER_THREAD - log.dropped_count
    counts = [json.loads(x)["count"] for x in lines]
    assert len(set(counts)) == len(counts)
    assert Path(path).stat().st_size == log._process_size
    log.close()


def test_session_switching_between_threads_loses_nothing(make_log, log_dir, tiny_switch_interval):
    log = make_log()
    stop = threading.Event()

    def switcher() -> None:
        sessions = [SESSION_A, SESSION_B]
        n = 0
        while not stop.is_set():
            log.begin_session(sessions[n % 2], False)
            log.end_session()
            n += 1

    switch_thread = threading.Thread(target=switcher)
    switch_thread.start()
    _run_threads(lambda n: _emit_many(log, n), THREADS)
    stop.set()
    switch_thread.join()
    log.close()

    total = 0
    seen = []
    for path in log_dir.glob("*.jsonl"):
        for line in read_lines(path):
            record = json.loads(line)
            assert len(record) == LOG_EVENT_KEYS
            seen.append(record["count"])
            total += 1
    assert total == THREADS * PER_THREAD - log.dropped_count
    assert len(set(seen)) == len(seen)
