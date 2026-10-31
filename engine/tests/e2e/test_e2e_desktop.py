"""E-010 Việc 8.3: chạy thật --mode desktop trên Windows (cửa sổ WebView2 thật, không giả). Cần LT_DESKTOP_E2E=1 (mở một cửa sổ thật, ~15 s).

Bằng Win32 qua ctypes: cửa sổ có tiêu đề đã đặt hiện ra; GET / trả 200 không token, GET /settings không token trả 401; WM_CLOSE thì tiến trình thoát 0
trong hạn và không còn tiến trình nào còn nhắc data_root tạm (kể cả msedgewebview2); dữ liệu WebView2 nằm trong data_root; LOCALAPPDATA mồi không bị chạm.
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from ctypes import wintypes
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = ENGINE_DIR / "main.py"
WINDOW_TITLE = "Live Translate"
WM_CLOSE = 0x0010
APPEAR_TIMEOUT_S = 60
EXIT_TIMEOUT_S = 30

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(sys.platform != "win32", reason="desktop mode needs Windows"),
    pytest.mark.skipif(os.environ.get("LT_DESKTOP_E2E") != "1", reason="set LT_DESKTOP_E2E=1 to open a real window"),
]


def windows_with_title(title: str) -> list[tuple[int, int]]:
    """[(hwnd, pid)] của cửa sổ cấp cao nhất hiện ra có đúng tiêu đề."""
    user32 = ctypes.windll.user32
    found: list[tuple[int, int]] = []
    proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def visit(hwnd, _):
        length = user32.GetWindowTextLengthW(hwnd)
        if length and user32.IsWindowVisible(hwnd):
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            if buffer.value == title:
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                found.append((hwnd, pid.value))
        return True

    user32.EnumWindows(proc_type(visit), 0)
    return found


def powershell(script: str) -> str:
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, text=True, timeout=60,
    ).stdout.strip()


def listening_port(pid: int) -> int | None:
    out = powershell(f"(Get-NetTCPConnection -OwningProcess {pid} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).LocalPort")
    return int(out) if out.isdigit() else None


def processes_mentioning(text: str) -> list[str]:
    script = (
        "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and -not $_.CommandLine.Contains('Win32_Process') -and $_.CommandLine.Contains('" + text.replace("'", "''")
        + "') } | ForEach-Object { \"$($_.ProcessId) $($_.Name)\" }"
    )
    return [line for line in powershell(script).splitlines() if line.strip()]


def http_status(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return response.status
    except urllib.error.HTTPError as exc:
        return exc.code


def test_real_desktop_window_serves_ui_and_closes_cleanly(tmp_path):
    data_root = tmp_path / "data root"
    decoy = tmp_path / "decoy_localappdata"
    decoy.mkdir()
    env = dict(os.environ, LOCALAPPDATA=str(decoy))
    env.pop("PYTHONPATH", None)
    process = subprocess.Popen(
        [sys.executable, str(MAIN_PY), "--mode", "desktop", "--data-root", str(data_root)], env=env,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8",
    )
    try:
        deadline = time.monotonic() + APPEAR_TIMEOUT_S
        windows: list[tuple[int, int]] = []
        while not windows and time.monotonic() < deadline and process.poll() is None:
            windows = windows_with_title(WINDOW_TITLE)
            time.sleep(0.5)
        assert windows, f"no window titled {WINDOW_TITLE!r}; exit={process.poll()}"
        hwnd, pid = windows[0]
        port = None
        while port is None and time.monotonic() < deadline:
            port = listening_port(pid)
            time.sleep(0.5)
        assert port, "the engine process has no listening port"
        base = f"http://127.0.0.1:{port}"
        assert http_status(base + "/") == 200
        assert http_status(base + "/settings") == 401
        assert (data_root / "webview2").is_dir(), "WebView2 user data must live under data_root"
        time.sleep(3)  # cho trang nạp xong trước khi đóng
        ctypes.windll.user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
        exit_code = process.wait(timeout=EXIT_TIMEOUT_S)
        assert exit_code == 0, process.stderr.read()
        time.sleep(2)
        assert processes_mentioning(str(data_root)) == [], "orphan processes still mention data_root"
        assert list(decoy.iterdir()) == []
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        report = {"port": locals().get("port"), "exit_code": process.returncode}
        print(json.dumps(report))
