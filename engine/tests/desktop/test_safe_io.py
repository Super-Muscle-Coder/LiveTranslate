"""E-010 Việc 8.1: chạy không có stdout/stderr (bản đóng băng không cmd) không sập."""
from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

from cross_cutting import safe_io

ENGINE_DIR = Path(__file__).resolve().parents[2]


def test_writes_return_false_when_streams_are_none(monkeypatch):
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    assert safe_io.write_stderr("x") is False and safe_io.write_stdout("x") is False


def test_closed_stream_is_swallowed(tmp_path, monkeypatch):
    handle = open(tmp_path / "f.txt", "w")
    handle.close()
    monkeypatch.setattr(sys, "stderr", handle)
    assert safe_io.write_stderr("x") is False


def test_main_runs_with_stdout_and_stderr_none(tmp_path):
    """Tiến trình thật với sys.stdout = sys.stderr = None: lỗi tham số (đường fail) và chế độ cli không sập."""
    code = textwrap.dedent(
        f"""
        import sys
        sys.path.insert(0, {str(ENGINE_DIR)!r})
        sys.stdout = None
        sys.stderr = None
        import main
        a = main.run(["--mode", "web", "--data-root", {str(tmp_path / 'd')!r}, "bogus"])
        b = main.run(["--mode", "cli", "--data-root", {str(tmp_path / 'd')!r}])
        sys.exit(0 if (a, b) == (2, 2) else 100 + a * 10 + b)
        """
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, (result.returncode, result.stderr[-500:])
