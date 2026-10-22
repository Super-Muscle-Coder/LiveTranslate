from __future__ import annotations

import os
import time
from pathlib import Path

from pr_support import SESSION_A, SESSION_B, make_config
from workflows.prepare_runtime.adapters import LogFiles, SystemClock
from workflows.prepare_runtime.services import PrepareRuntimeService

MB = 1048576
DAY = 86400


def make_file(directory: Path, name: str, size: int, age_days: float = 0.0) -> Path:
    path = directory / name
    path.write_bytes(b"x" * size)
    stamp = time.time() - age_days * DAY
    os.utime(path, (stamp, stamp))
    return path


def prepare(log_dir: Path, **overrides):
    return PrepareRuntimeService(make_config(log_dir, **overrides), LogFiles(), SystemClock()).prepare()


def test_old_files_removed_recent_kept(log_dir):
    old = make_file(log_dir, "s20250101T000000-aaaa.jsonl", 10, age_days=31)
    old_process = make_file(log_dir, "engine-20250101T000000Z-1234.jsonl", 10, age_days=45)
    recent = make_file(log_dir, "s20261020T000000-bbbb.jsonl", 10, age_days=29)
    prepare(log_dir).close()
    assert not old.exists() and not old_process.exists()
    assert recent.exists()


def test_over_limit_removes_oldest_down_to_target(log_dir):
    files = [make_file(log_dir, f"s2026101{i}T000000-aaa{i}.jsonl", MB // 4, age_days=10 - i) for i in range(6)]
    # 6 x 0.25 MB = 1.5 MB, limit 1 MB, target 0.8 MB -> keep at most 3 files (0.75 MB), the newest ones.
    prepare(log_dir, log_max_total_mb=1).close()
    assert [f.exists() for f in files] == [False, False, False, True, True, True]
    assert sum(f.stat().st_size for f in files if f.exists()) <= 0.8 * MB


def test_under_limit_nothing_removed(log_dir):
    files = [make_file(log_dir, f"s2026101{i}T000000-aaa{i}.jsonl", 100, age_days=i) for i in range(3)]
    prepare(log_dir, log_max_total_mb=1).close()
    assert all(f.exists() for f in files)


def test_files_with_other_names_are_never_touched(log_dir):
    notes = make_file(log_dir, "notes.txt", MB, age_days=400)
    foo = make_file(log_dir, "foo.jsonl", MB, age_days=400)
    near = make_file(log_dir, "s20261020T000000-ZZZZ.jsonl", MB, age_days=400)
    nested = log_dir / "sub"
    nested.mkdir()
    inner = make_file(nested, "s20250101T000000-aaaa.jsonl", MB, age_days=400)
    prepare(log_dir, log_max_total_mb=1).close()
    assert all(p.exists() for p in (notes, foo, near, inner))


def test_active_process_file_is_never_removed_but_ended_session_files_are_fair_game(log_dir):
    log = prepare(log_dir, log_max_total_mb=1)
    log.emit("machine", "hardware_inspected")
    process_path = Path(log.current_path())
    old_stamp = time.time() - 100 * DAY
    os.utime(process_path, (old_stamp, old_stamp))
    make_file(log_dir, "s20250101T000000-aaaa.jsonl", MB, age_days=50)
    session_path = Path(log.begin_session(SESSION_A, log_text=False))
    os.utime(session_path, (old_stamp, old_stamp))
    make_file(log_dir, "s20250101T000000-bbbb.jsonl", MB, age_days=20)
    log.end_session()
    log.begin_session(SESSION_B, log_text=False)
    assert process_path.exists()
    assert not session_path.exists()
    assert (log_dir / f"{SESSION_B}.jsonl").exists()
    assert not (log_dir / "s20250101T000000-aaaa.jsonl").exists()
    assert not (log_dir / "s20250101T000000-bbbb.jsonl").exists()
    log.close()


def test_begin_session_prunes_when_over_limit(log_dir):
    log = prepare(log_dir, log_max_total_mb=1)
    files = [make_file(log_dir, f"s2026101{i}T000000-aaa{i}.jsonl", MB // 4, age_days=10 - i) for i in range(6)]
    log.begin_session(SESSION_A, log_text=False)
    assert sum(f.exists() for f in files) == 3
    assert files[-1].exists()
    log.close()
