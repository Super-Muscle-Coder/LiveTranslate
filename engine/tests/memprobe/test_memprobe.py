"""E-009g Việc 1: phần phân tích số (mẫu CẤU TRÚC, không phải số đo), cây tiến trình, và bộ đo chỉ kết thúc tiến trình do chính nó mở."""
from __future__ import annotations

import subprocess
import sys
import textwrap
import time

import pytest

import memprobe_analysis as analysis
import memprobe_run as run
import memprobe_win as win

windows_only = pytest.mark.skipif(not win.IS_WINDOWS, reason="đọc bộ nhớ tiến trình bằng API Windows")
MB = analysis.MB


def row(label, run_no, private, ws, commit):
    return {"kind": "milestone", "label": label, "run": run_no, "tree": {"private": private * MB, "working_set": ws * MB, "commit": commit * MB}}


def test_summarize_gives_median_min_max_and_spread_per_label():
    rows = [row("m1", 1, 100, 50, 120), row("m1", 2, 110, 55, 130), row("m1", 3, 120, 60, 140), {"kind": "sample", "tree": {}}]
    summary = analysis.summarize(rows)
    assert set(summary) == {"m1"} and summary["m1"]["runs"] == 3
    assert summary["m1"]["private"] == {"median": 110, "min": 100, "max": 120, "spread": pytest.approx(20 / 110)}
    assert summary["m1"]["commit"]["median"] == 130


def test_unstable_labels_flags_only_wide_spread_with_at_least_two_runs():
    rows = [row("tight", 1, 100, 100, 100), row("tight", 2, 105, 100, 100), row("wide", 1, 100, 100, 100), row("wide", 2, 200, 100, 100), row("single", 1, 1, 1, 1)]
    assert analysis.unstable_labels(analysis.summarize(rows)) == ["wide"]


def test_peak_of_uses_the_instantaneous_samples_only():
    samples = [{"kind": "sample", "tree": {"private": 3 * MB}}, {"kind": "sample", "tree": {"private": 9 * MB}}, {"kind": "milestone", "tree": {"private": 99 * MB}}]
    assert analysis.peak_of(samples, "private") == 9


@pytest.mark.parametrize("mb,bucket", [(0.5, "<1MB"), (4, "1-8MB"), (20, "8-31MB"), (32, "32MB"), (31.5, "32MB"), (40, "33-64MB"), (100, "64-256MB"), (900, ">=256MB")])
def test_size_bucket_isolates_the_32mb_per_thread_blocks(mb, bucket):
    assert win.size_bucket(int(mb * MB)) == bucket


@windows_only
def test_counters_of_the_current_process_are_plausible_and_a_dead_pid_gives_none():
    import os

    counters = win.process_counters(os.getpid())
    assert counters["private"] > 1 << 20 and counters["peak_working_set"] >= counters["working_set"] > 0
    assert win.process_counters(0x7FFFFFF0) is None


@windows_only
def test_thread_counts_includes_this_process():
    import os
    import threading

    gate = threading.Event()
    extra = [threading.Thread(target=gate.wait) for _ in range(3)]
    before = win.thread_counts()[os.getpid()]
    for t in extra:
        t.start()
    try:
        assert win.thread_counts()[os.getpid()] >= before + 3
    finally:
        gate.set()


@windows_only
def test_scan_regions_accounts_for_a_known_allocation():
    import ctypes

    size = 64 * MB
    buf = ctypes.create_string_buffer(size)  # commit; chạm nửa đầu
    ctypes.memset(buf, 1, size // 2)
    import os

    scan = win.scan_regions(os.getpid())
    big = [g for g in scan["top"] if g["type"] == "private" and g["commit"] >= size]
    assert big, scan["top"][:3]
    assert scan["by_type"]["private"]["commit"] >= size
    assert big[0]["resident"] <= big[0]["commit"]
    del buf


@windows_only
def test_descendants_finds_the_grandchild_but_not_unrelated_processes():
    code = "import subprocess,sys,time;c=subprocess.Popen([sys.executable,'-c','import time;time.sleep(30)']);print(c.pid,flush=True);time.sleep(30)"
    parent = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
    bystander = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(30)"])
    try:
        grandchild = int(parent.stdout.readline())
        found = win.descendants(parent.pid)
        assert grandchild in found and bystander.pid not in found and parent.pid not in found
    finally:
        for p in (parent, bystander):
            p.kill()
            p.wait()


FAKE_ENGINE = textwrap.dedent(
    """
    import subprocess, sys, time
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    sys.stderr.write("listening: http://127.0.0.1:4321/#api=http%3A%2F%2F127.0.0.1%3A4321&token=abc_DEF-123\\n")
    sys.stderr.flush()
    time.sleep(60)
    """
)


@windows_only
def test_engine_stop_ends_its_own_tree_and_leaves_a_bystander_alone(tmp_path):
    script = tmp_path / "fake_main.py"
    script.write_text(FAKE_ENGINE, encoding="utf-8")
    bystander = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(60)"])
    engine = run.Engine(script, tmp_path / "data", tmp_path / "decoy")
    try:
        assert (engine.port, engine.token) == (4321, "abc_DEF-123")
        time.sleep(1.5)
        pids = engine.tree_pids()
        assert len(pids) >= 2 and bystander.pid not in pids  # bộ chuyển tiếp venv nhân đôi mỗi tiến trình python
        engine.stop()
        deadline = time.monotonic() + 10
        while any(win.process_counters(pid) is not None for pid in pids if pid != engine.proc.pid) and time.monotonic() < deadline:
            time.sleep(0.25)
        assert engine.proc.poll() is not None  # tiến trình gốc đã thoát (Popen còn giữ tay cầm nên không dùng bộ đếm của nó)
        assert all(win.process_counters(pid) is None for pid in pids if pid != engine.proc.pid)
        assert bystander.poll() is None
    finally:
        bystander.kill()
        bystander.wait()
        if engine.proc.poll() is None:
            engine.proc.kill()
