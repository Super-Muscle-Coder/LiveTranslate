"""Vỏ khởi động engine cho thí nghiệm che cửa sổ (E-009d). Không phải test (tên không bắt đầu bằng test_).

Chạy (do occlusion_experiment.py gọi, trong cửa sổ chủ của nó):
  python occlusion_launcher.py --run-dir <thư mục> --mitigation none|M1|M2|M3|M4 [--owner-pid N] -- <đối số của engine\\main.py>

Việc vỏ làm, và chỉ có vậy:
  1. áp biện pháp thí nghiệm lên CHÍNH tiến trình này (M1-M4), ghi kết quả vào <run-dir>\\mitigation.json;
  2. thay sys.stderr bằng bộ lọc: dòng `listening:` được ghi vào <run-dir>\\ready.json (tệp tạm + os.replace; công cụ đọc rồi xóa ngay)
     và KHÔNG in ra cửa sổ; mọi dòng khác đi qua nguyên vẹn. Nhờ vậy công cụ lấy được cổng và token mà không cần chuyển hướng
     stderr ra tệp (tệp đang mở không xóa được trên Windows);
  3. theo dõi tệp <run-dir>\\stop.flag (tắt êm: phát SIGBREAK cho chính mình, như Ctrl+Break) và tiến trình chủ (--owner-pid):
     chủ biến mất thì tự tắt, để không có engine mồ côi;
  4. chạy engine\\main.py bằng runpy như thể chạy trực tiếp.
Với --mitigation none vỏ không đổi gì trong tiến trình (dùng cho engine đã sửa ở Pha C).
"""
from __future__ import annotations

import ctypes
import json
import os
import re
import runpy
import signal
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = ENGINE_DIR / "main.py"

LISTEN_RE = re.compile(r"listening: http://127\.0\.0\.1:(\d+)/#\S*?token=([A-Za-z0-9_\-]+)")
MASKED_LISTEN_LINE = "listening: (address hidden by the experiment launcher)\n"
POLL_S = 0.2
HARD_EXIT_AFTER_S = 15.0

PROCESS_POWER_THROTTLING = 4
THROTTLE_EXECUTION_SPEED = 0x1
ABOVE_NORMAL_PRIORITY_CLASS = 0x8000
POWER_REQUEST_EXECUTION_REQUIRED = 3
POWER_REQUEST_CONTEXT_VERSION = 0
POWER_REQUEST_CONTEXT_SIMPLE_STRING = 0x1
SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 0x102

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class PowerThrottlingState(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]


class ReasonContext(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("Flags", wintypes.DWORD), ("SimpleReasonString", wintypes.LPWSTR)]


def _result(ok: bool) -> dict:
    return {"ok": True} if ok else {"ok": False, "win32_error": ctypes.get_last_error()}


def disable_power_throttling() -> dict:
    state = PowerThrottlingState(1, THROTTLE_EXECUTION_SPEED, 0)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel32.SetProcessInformation.restype = wintypes.BOOL
    return _result(kernel32.SetProcessInformation(kernel32.GetCurrentProcess(), PROCESS_POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)))


def raise_priority() -> dict:
    kernel32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.SetPriorityClass.restype = wintypes.BOOL
    return _result(kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), ABOVE_NORMAL_PRIORITY_CLASS))


_power_request_handle = None  # giữ tay cầm tới khi tiến trình thoát


def require_execution() -> dict:
    global _power_request_handle
    context = ReasonContext(POWER_REQUEST_CONTEXT_VERSION, POWER_REQUEST_CONTEXT_SIMPLE_STRING, "LiveTranslate engine")
    kernel32.PowerCreateRequest.argtypes = [ctypes.POINTER(ReasonContext)]
    kernel32.PowerCreateRequest.restype = wintypes.HANDLE
    handle = kernel32.PowerCreateRequest(ctypes.byref(context))
    if not handle or handle == wintypes.HANDLE(-1).value:
        return {"ok": False, "api": "PowerCreateRequest", "win32_error": ctypes.get_last_error()}
    kernel32.PowerSetRequest.argtypes = [wintypes.HANDLE, ctypes.c_int]
    kernel32.PowerSetRequest.restype = wintypes.BOOL
    if not kernel32.PowerSetRequest(handle, POWER_REQUEST_EXECUTION_REQUIRED):
        return {"ok": False, "api": "PowerSetRequest", "win32_error": ctypes.get_last_error()}
    _power_request_handle = handle
    return {"ok": True}


def detach_console() -> dict:
    return _result(bool(kernel32.FreeConsole()))


def apply_mitigation(name: str) -> dict:
    applied: dict = {}
    if name in ("M1", "M2", "M3"):
        applied["M1"] = disable_power_throttling()
    if name == "M2":
        applied["M2"] = raise_priority()
    if name == "M3":
        applied["M3"] = require_execution()
    if name == "M4":
        applied["M4"] = detach_console()
    return applied


class FilteredStderr:
    def __init__(self, real, run_dir: Path) -> None:
        self._real = real
        self._run_dir = run_dir
        self._published = False

    def write(self, text: str) -> int:
        match = None if self._published else LISTEN_RE.search(text)
        if match and text.startswith("listening: "):
            self._publish(int(match.group(1)), match.group(2))
            return len(text)
        try:
            return self._real.write(text)
        except OSError:
            return len(text)  # sau FreeConsole (M4) stderr không còn đích

    def _publish(self, port: int, token: str) -> None:
        self._published = True
        target = self._run_dir / "ready.json"
        temp = self._run_dir / "ready.json.tmp"
        temp.write_text(json.dumps({"port": port, "token": token}), encoding="utf-8")
        os.replace(temp, target)
        try:
            self._real.write(MASKED_LISTEN_LINE)
            self._real.flush()
        except OSError:
            pass

    def flush(self) -> None:
        try:
            self._real.flush()
        except OSError:
            pass

    def reconfigure(self, **_kwargs) -> None:  # main.py gọi trong khối __main__; luồng thật đã cấu hình xong ở dưới
        return None

    def __getattr__(self, name: str):
        return getattr(self._real, name)


def _owner_alive(handle) -> bool:
    return kernel32.WaitForSingleObject(handle, 0) == WAIT_TIMEOUT


def _watch(run_dir: Path, owner_pid: int | None) -> None:
    owner_handle = None
    if owner_pid:
        kernel32.OpenProcess.restype = wintypes.HANDLE
        owner_handle = kernel32.OpenProcess(SYNCHRONIZE, False, owner_pid)
    stop_flag = run_dir / "stop.flag"
    while True:
        if stop_flag.exists() or (owner_handle and not _owner_alive(owner_handle)):
            break
        time.sleep(POLL_S)
    signal.raise_signal(signal.SIGBREAK)  # như Ctrl+Break: uvicorn tắt êm, Main dọn dẹp, thoát 0
    time.sleep(HARD_EXIT_AFTER_S)
    os._exit(1)  # không tắt êm được trong hạn


def main() -> int:
    argv = sys.argv[1:]
    if "--" not in argv:
        sys.stderr.write("usage: occlusion_launcher.py --run-dir D --mitigation M [--owner-pid N] -- <engine args>\n")
        return 2
    split = argv.index("--")
    own, engine_args = argv[:split], argv[split + 1:]
    options = {own[i]: own[i + 1] for i in range(0, len(own) - 1, 2)}
    run_dir = Path(options["--run-dir"])
    owner_pid = int(options["--owner-pid"]) if "--owner-pid" in options else None

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    applied = apply_mitigation(options.get("--mitigation", "none"))
    (run_dir / "mitigation.json").write_text(json.dumps({"mitigation": options.get("--mitigation", "none"), "applied": applied}), encoding="utf-8")
    sys.stderr = FilteredStderr(sys.stderr, run_dir)
    threading.Thread(target=_watch, args=(run_dir, owner_pid), daemon=True, name="launcher-watch").start()

    sys.path.insert(0, str(ENGINE_DIR))
    sys.argv = [str(MAIN_PY), *engine_args]
    runpy.run_path(str(MAIN_PY), run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
