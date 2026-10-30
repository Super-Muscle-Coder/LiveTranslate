"""Thí nghiệm che cửa sổ (E-009d Việc 1, 2, 4, 5). Không phải test (tên không bắt đầu bằng test_).

Chạy:  engine\\.venv\\Scripts\\python engine\\tests\\assess_machine\\occlusion_experiment.py --specs W-V,W-O --runs 5 --label phaseA [--out ...]
       engine\\.venv\\Scripts\\python engine\\tests\\assess_machine\\occlusion_experiment.py --selftest W-O
       engine\\.venv\\Scripts\\python engine\\tests\\assess_machine\\occlusion_experiment.py --sessions W-V,W-O --runs 3 --direction en-vi

Điều kiện đo = <chủ>-<hiển thị>[:<biện pháp>]:
  chủ      W  Windows Terminal chạy cmd (wt.exe -w new)      C  console cổ điển (conhost.exe)      N  không cửa sổ (như E-009c)
  hiển thị V  hiện, không bị che (đặt trên cùng, màn hình chính)   M  thu nhỏ   O  bị che hoàn toàn bởi cửa sổ phủ toàn màn hình
  biện pháp none|M1|M2|M3|M4 (xem occlusion_launcher.py); N không có hiển thị (viết `N`).

Mỗi điều kiện: một engine trong cửa sổ chủ của nó (qua occlusion_launcher.py), N lần `POST /machine/assess {"force_recalibration": true}`
nghỉ giữa hai lần, rồi tắt engine theo PID tìm bằng chuỗi duy nhất của lần chạy (L10: không theo tên). Token đi qua tệp ready.json trong thư
mục tạm của lần chạy, đọc rồi xóa ngay, chỉ ở bộ nhớ sau đó; không vào kết quả, màn hình hay nhật ký của công cụ.
Cửa sổ phủ (tkinter) luôn đóng trong `finally`; Esc hủy (mã thoát 3). Đồng hồ: perf_counter cho khoảng thời gian, time.time cho mốc.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from ctypes import wintypes
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calibration_experiment import LogReader, import_packs, machine_info, power_source, summarize_events  # noqa: E402

ENGINE_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = ENGINE_DIR.parent
LAUNCHER_PY = Path(__file__).resolve().parent / "occlusion_launcher.py"
MAIN_PY = ENGINE_DIR / "main.py"
RESULTS_DIR = REPO_DIR / "results" / "engine"
CALIBRATION_DIR = ENGINE_DIR / "calibration"

MITIGATIONS = ("none", "M1", "M2", "M3", "M4")
HOSTS = ("W", "C", "N")
VISIBILITIES = ("V", "M", "O")
READY_TIMEOUT_S = 90
ASSESS_TIMEOUT_S = 600
PAUSE_S = 10
SETTLE_S = 3.0
STOP_GRACE_S = 15
EST_RUN_S = 110
EST_START_S = 40
DEADLINE_FACTOR = 1.5
HOST_W_MAX, HOST_H_MAX, HOST_X, HOST_Y = 1000, 560, 40, 170
STRIP_W, STRIP_H = 520, 120
EXIT_ABORTED = 3
SESSION_TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
SESSION_TIMEOUT_S = 240

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
ntdll = ctypes.WinDLL("ntdll")
user32.SetProcessDPIAware()

SM_CXSCREEN, SM_CYSCREEN = 0, 1
SW_MINIMIZE_NOACTIVE, SW_RESTORE = 7, 9
HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
SWP_SHOWWINDOW, SWP_NOACTIVATE = 0x40, 0x10
WM_CLOSE = 0x10
VK_ESCAPE = 0x1B
PROCESS_QUERY_LIMITED_INFORMATION, SYNCHRONIZE = 0x1000, 0x00100000
PROCESS_POWER_THROTTLING = 4
CREATE_NEW_CONSOLE, CREATE_NEW_PROCESS_GROUP, CREATE_NO_WINDOW = 0x10, 0x200, 0x08000000
WAIT_OBJECT_0 = 0


class Aborted(Exception):
    pass


class Spec:
    def __init__(self, text: str) -> None:
        body, _, mitigation = text.partition(":")
        self.text = text
        self.mitigation = mitigation or "none"
        if self.mitigation not in MITIGATIONS:
            raise ValueError(f"unknown mitigation in {text}")
        self.host = body[0]
        self.visibility = body[2] if len(body) > 2 else None
        if self.host not in HOSTS or (self.host != "N" and self.visibility not in VISIBILITIES) or (self.host == "N" and len(body) != 1):
            raise ValueError(f"bad condition {text}")

    @property
    def code(self) -> str:
        return self.host if self.host == "N" else f"{self.host}-{self.visibility}"


# ------------------------------------------------------------------ Win32

EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def screen_size() -> tuple[int, int]:
    return user32.GetSystemMetrics(SM_CXSCREEN), user32.GetSystemMetrics(SM_CYSCREEN)


def find_window(title: str) -> int | None:
    found: list[int] = []
    buffer = ctypes.create_unicode_buffer(512)

    def visit(hwnd, _lparam):
        user32.GetWindowTextW(hwnd, buffer, 512)
        if buffer.value == title:
            found.append(hwnd)
        return True

    user32.EnumWindows(EnumProc(visit), 0)
    return found[0] if found else None


def window_state(hwnd: int) -> dict:
    return {"visible": bool(user32.IsWindowVisible(hwnd)), "iconic": bool(user32.IsIconic(hwnd))}


def place_host(hwnd: int, visibility: str) -> None:
    width, height = screen_size()
    x, y = HOST_X, HOST_Y
    w, h = min(HOST_W_MAX, width - 2 * HOST_X), min(HOST_H_MAX, height - HOST_Y - 40)
    if visibility == "M":
        user32.ShowWindow(hwnd, SW_MINIMIZE_NOACTIVE)
        return
    user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetWindowPos(hwnd, HWND_TOPMOST if visibility == "V" else HWND_NOTOPMOST, x, y, w, h, SWP_SHOWWINDOW | SWP_NOACTIVATE)


def close_window(hwnd: int | None) -> None:
    if hwnd:
        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)


class PowerThrottlingState(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]


def throttle_state(pid: int) -> dict:
    kernel32.OpenProcess.restype = wintypes.HANDLE
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return {"ok": False, "api": "OpenProcess", "win32_error": ctypes.get_last_error()}
    try:
        state = PowerThrottlingState(1, 0, 0)
        kernel32.GetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        kernel32.GetProcessInformation.restype = wintypes.BOOL
        if not kernel32.GetProcessInformation(handle, PROCESS_POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)):
            return {"ok": False, "api": "GetProcessInformation", "win32_error": ctypes.get_last_error()}
        priority = kernel32.GetPriorityClass(handle)
        return {"ok": True, "control_mask": state.ControlMask, "state_mask": state.StateMask, "priority_class": priority}
    finally:
        kernel32.CloseHandle(handle)


def wait_pid_gone(pid: int, timeout_s: float) -> bool:
    kernel32.OpenProcess.restype = wintypes.HANDLE
    handle = kernel32.OpenProcess(SYNCHRONIZE, False, pid)
    if not handle:
        return True
    try:
        return kernel32.WaitForSingleObject(handle, int(timeout_s * 1000)) == WAIT_OBJECT_0
    finally:
        kernel32.CloseHandle(handle)


def pid_alive(pid: int) -> bool:
    return not wait_pid_gone(pid, 0)


# ------------------------------------------------------------------ lõi P/E (H-B)

class _CpuSetRecord(ctypes.Structure):
    _fields_ = [("Size", wintypes.DWORD), ("Type", ctypes.c_int), ("Id", wintypes.DWORD), ("Group", wintypes.WORD), ("LogicalProcessorIndex", ctypes.c_ubyte),
                ("CoreIndex", ctypes.c_ubyte), ("LastLevelCacheIndex", ctypes.c_ubyte), ("NumaNodeIndex", ctypes.c_ubyte),
                ("EfficiencyClass", ctypes.c_ubyte), ("AllFlags", ctypes.c_ubyte), ("Reserved", wintypes.DWORD), ("AllocationTag", ctypes.c_uint64)]


def efficiency_classes() -> dict[int, int]:
    """{chỉ số luồng logic (nhóm 0): EfficiencyClass}. Lớp cao hơn = nhân hiệu năng (P)."""
    kernel32.GetSystemCpuSetInformation.argtypes = [ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG), wintypes.HANDLE, wintypes.ULONG]
    kernel32.GetSystemCpuSetInformation.restype = wintypes.BOOL
    needed = wintypes.ULONG(0)
    kernel32.GetSystemCpuSetInformation(None, 0, ctypes.byref(needed), None, 0)
    if needed.value == 0:
        return {}
    buffer = (ctypes.c_ubyte * needed.value)()
    if not kernel32.GetSystemCpuSetInformation(buffer, needed.value, ctypes.byref(needed), None, 0):
        return {}
    result, offset = {}, 0
    while offset + ctypes.sizeof(_CpuSetRecord) <= needed.value:
        record = _CpuSetRecord.from_buffer(buffer, offset)
        if record.Size == 0:
            break
        if record.Type == 0 and record.Group == 0:
            result[record.LogicalProcessorIndex] = record.EfficiencyClass
        offset += record.Size
    return result


class _ProcPerf(ctypes.Structure):
    _fields_ = [("Idle", ctypes.c_int64), ("Kernel", ctypes.c_int64), ("User", ctypes.c_int64), ("Dpc", ctypes.c_int64),
                ("Interrupt", ctypes.c_int64), ("InterruptCount", ctypes.c_ulong)]


def _read_busy(count: int) -> list[int]:
    buffer = (_ProcPerf * count)()
    returned = wintypes.ULONG(0)
    status = ntdll.NtQuerySystemInformation(8, buffer, ctypes.sizeof(buffer), ctypes.byref(returned))  # SystemProcessorPerformanceInformation
    if status != 0:
        return []
    return [row.Kernel + row.User - row.Idle for row in buffer]  # Kernel đã gồm Idle


class CoreSampler:
    """Cộng thời gian bận (hệ thống, mọi tiến trình) theo lớp nhân P/E trong lúc đo."""

    def __init__(self) -> None:
        self.count = os.cpu_count() or 1
        self.classes = efficiency_classes()
        self.top = max(self.classes.values()) if self.classes else 0
        self._first = _read_busy(self.count)

    def finish(self) -> dict | None:
        last = _read_busy(self.count)
        if not self._first or not last or not self.classes or len(set(self.classes.values())) < 2:
            return None
        busy = [(b - a) / 1e7 for a, b in zip(self._first, last)]  # 100 ns -> s
        p = sum(v for i, v in enumerate(busy) if self.classes.get(i) == self.top)
        e = sum(v for i, v in enumerate(busy) if self.classes.get(i) != self.top)
        total = p + e
        return {"p_busy_s": round(p, 2), "e_busy_s": round(e, 2), "e_fraction": round(e / total, 4) if total else None,
                "logical_p": sum(1 for c in self.classes.values() if c == self.top), "logical_e": sum(1 for c in self.classes.values() if c != self.top),
                "busy_s_per_logical": [round(v, 2) for v in busy]}


# ------------------------------------------------------------------ engine trong cửa sổ chủ

def list_engine_pids(tag: str) -> list[tuple[int, int]]:
    """[(pid, ppid)] của python.exe có dòng lệnh chứa chuỗi duy nhất của lần chạy (ngoại lệ 2: không theo tên, không theo mẫu tên)."""
    script = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object { '{0}|{1}|{2}' -f $_.ProcessId,$_.ParentProcessId,$_.CommandLine }")
    done = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, text=True, encoding="utf-8", timeout=60)
    pids = []
    for line in done.stdout.splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3 and tag in parts[2]:
            pids.append((int(parts[0]), int(parts[1])))
    return pids


def leaf_pid(pids: list[tuple[int, int]]) -> int | None:
    """Venv của Windows dựng python.exe làm bộ chuyển tiếp rồi chạy thông dịch viên thật làm con: lấy lá của cây."""
    parents = {ppid for _pid, ppid in pids}
    leaves = [pid for pid, _ppid in pids if pid not in parents]
    return leaves[0] if leaves else None


class EngineHost:
    """Một engine web trong cửa sổ chủ `host`. Token chỉ ở thuộc tính trong bộ nhớ."""

    def __init__(self, spec: Spec, session_dir: Path, data_root: Path, serial: int, owner_pid: int, tag: str,
                 engine_args: list[str] | None = None, stdout_file: bool = False) -> None:
        self.spec, self.tag, self.data_root = spec, tag, data_root
        self.run_dir = session_dir / f"run-{serial}"
        self.run_dir.mkdir()
        self.title = f"LT-E009D-{tag[-8:]}-{serial}"
        self.hwnd: int | None = None
        self.port: int | None = None
        self.token: str | None = None
        self.proc: subprocess.Popen | None = None
        self.engine_args = engine_args or ["--mode", "web", "--data-root", str(data_root), "--no-browser"]
        launcher = [sys.executable, str(LAUNCHER_PY), "--run-dir", str(self.run_dir), "--mitigation", spec.mitigation, "--owner-pid", str(owner_pid), "--", *self.engine_args]
        if spec.host == "N":
            self.proc = subprocess.Popen(launcher, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                         creationflags=CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP)
            return
        quoted = " ".join(f'"{part}"' for part in launcher)
        redirect = f' > "{self.run_dir / "stdout.txt"}"' if stdout_file else ""
        bat = self.run_dir / "run.bat"
        bat.write_text(f"@echo off\r\ntitle {self.title}\r\n{quoted}{redirect}\r\necho %errorlevel%> \"{self.run_dir / 'done.flag'}\"\r\nexit 0\r\n", encoding="ascii")
        if spec.host == "W":
            command = ["wt.exe", "-w", "new", "--title", self.title, "--suppressApplicationTitle", "cmd.exe", "/c", str(bat)]
            self.proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            command = ["conhost.exe", "cmd.exe", "/c", str(bat)]
            # không chuyển hướng tay cầm chuẩn: có STARTF_USESTDHANDLES thì cửa sổ console cổ điển không hiện (đã thử)
            self.proc = subprocess.Popen(command, creationflags=CREATE_NEW_CONSOLE)
        deadline = time.monotonic() + 30
        while self.hwnd is None and time.monotonic() < deadline:
            self.hwnd = find_window(self.title)
            time.sleep(0.2)
        if self.hwnd is None:
            raise RuntimeError("host window not found")

    def wait_ready(self, abort: threading.Event) -> None:
        ready = self.run_dir / "ready.json"
        deadline = time.monotonic() + READY_TIMEOUT_S
        while time.monotonic() < deadline:
            if abort.is_set():
                raise Aborted()
            if ready.exists():
                data = json.loads(ready.read_text(encoding="utf-8"))
                self.port, self.token = data["port"], data["token"]
                os.remove(ready)
                if ready.exists():
                    raise RuntimeError("ready file with the token could not be deleted")
                return
            if (self.run_dir / "done.flag").exists():
                raise RuntimeError("engine exited before it listened")
            time.sleep(0.2)
        raise RuntimeError("engine did not listen in time")

    def pids(self) -> list[tuple[int, int]]:
        return list_engine_pids(self.tag)

    def request(self, method: str, path: str, body: dict | None, timeout: float) -> tuple[int, dict | None]:
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=None if body is None else json.dumps(body).encode(), method=method,
                                         headers={"Content-Type": "application/json", "X-LT-Token": self.token})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, None

    def kill(self) -> None:
        """Dùng khi hủy: dừng cây tiến trình theo PID tìm bằng chuỗi duy nhất."""
        for pid, _ppid in self.pids():
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)

    def stop(self) -> dict:
        report = {"graceful": False}
        (self.run_dir / "stop.flag").write_text("1", encoding="ascii")
        deadline = time.monotonic() + STOP_GRACE_S
        while time.monotonic() < deadline:
            if not self.pids():
                report["graceful"] = True
                break
            time.sleep(0.5)
        if not report["graceful"]:
            for flags in ([], ["/F"]):
                for pid, _ppid in self.pids():
                    subprocess.run(["taskkill", "/PID", str(pid), "/T", *flags], capture_output=True)
                time.sleep(STOP_GRACE_S if not flags else 2)
                if not self.pids():
                    break
        close_window(self.hwnd)
        deadline = time.monotonic() + 8
        while self.hwnd and find_window(self.title) and time.monotonic() < deadline:
            time.sleep(0.3)
        report["window_closed"] = not (self.hwnd and find_window(self.title))
        report["leftover_pids"] = [pid for pid, _ in self.pids()]
        return report


# ------------------------------------------------------------------ cửa sổ phủ

class Overlay:
    """Cửa sổ trạng thái / phủ toàn màn hình chính, chạy ở luồng chính. Worker gọi mode()/text() từ luồng khác."""

    def __init__(self, deadline_mono: float, on_abort) -> None:
        import tkinter as tk

        self._tk = tk
        self.root = tk.Tk()
        self.root.withdraw()
        self.win = tk.Toplevel(self.root)
        self.win.overrideredirect(True)
        self.win.configure(bg="black")
        self.label = tk.Label(self.win, text="", fg="#d0d0d0", bg="black", font=("Segoe UI", 14), justify="left", anchor="nw", wraplength=STRIP_W - 20)
        self.label.pack(fill="both", expand=True, padx=10, pady=8)
        self.win.withdraw()
        self.queue: queue.Queue = queue.Queue()
        self.abort = threading.Event()
        self.deadline = deadline_mono
        self._on_abort = on_abort
        self._started = time.monotonic()
        self.root.after(100, self._pump)

    def _pump(self) -> None:
        while True:
            try:
                fn, done = self.queue.get_nowait()
            except queue.Empty:
                break
            fn()
            if done:
                done.set()
        escape = bool(user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000) and time.monotonic() - self._started > 2
        if (escape or time.monotonic() > self.deadline) and not self.abort.is_set():
            self.abort.set()
            threading.Thread(target=self._on_abort, daemon=True).start()
        self.root.after(100, self._pump)

    def post(self, fn, wait: bool = False) -> None:
        done = threading.Event() if wait else None
        self.queue.put((fn, done))
        if done:
            done.wait(10)

    def show(self, full: bool, text: str) -> None:
        def apply():
            width, height = screen_size()
            self.label.configure(text=text, font=("Segoe UI", 20 if full else 12), wraplength=(width - 100) if full else STRIP_W - 20)
            self.win.geometry(f"{width}x{height}+0+0" if full else f"{STRIP_W}x{STRIP_H}+{width - STRIP_W - 10}+10")
            self.win.deiconify()
            self.win.attributes("-topmost", True)
            self.win.lift()
        self.post(apply, wait=True)

    def set_text(self, text: str) -> None:
        self.post(lambda: self.label.configure(text=text))

    def close(self) -> None:
        def apply():
            try:
                self.win.destroy()
                self.root.quit()
            except Exception:
                pass
        self.post(apply)

    def run(self, worker: threading.Thread) -> None:
        worker.start()
        self.root.mainloop()
        worker.join()
        try:
            self.root.destroy()
        except Exception:
            pass


# ------------------------------------------------------------------ chạy

class Runner:
    def __init__(self, args, overlay: Overlay) -> None:
        self.args, self.overlay = args, overlay
        self.tag = f"lt-e009d-{uuid.uuid4().hex}"
        self.session_dir = Path(tempfile.gettempdir()) / self.tag
        self.data_root = self.session_dir / "data"
        self.serial = 0
        self.current: EngineHost | None = None
        self.info: dict = {}
        self.finish_at = datetime.now()

    def prepare(self) -> None:
        self.session_dir.mkdir()
        self.data_root.mkdir()
        self.info = machine_info()
        import_packs(self.data_root)

    def start_host(self, spec: Spec) -> EngineHost:
        self.serial += 1
        host = EngineHost(spec, self.session_dir, self.data_root, self.serial, os.getpid(), self.tag)
        self.current = host
        host.wait_ready(self.overlay.abort)
        return host

    def arrange(self, host: EngineHost, spec: Spec, status: str) -> dict:
        if spec.host == "N":
            self.overlay.show(False, status)
            return {}
        if spec.visibility == "O":
            place_host(host.hwnd, "O")
            self.overlay.show(True, status)
        else:
            self.overlay.show(False, status)
            place_host(host.hwnd, spec.visibility)
        time.sleep(SETTLE_S)
        return window_state(host.hwnd)

    def status(self, spec: Spec, index: int, runs: int, extra: str = "") -> str:
        return f"E-009d  {spec.text}  lần đo {index}/{runs}  {extra}\nXong dự kiến {self.finish_at:%H:%M}\nEsc để dừng"

    def check_abort(self) -> None:
        if self.overlay.abort.is_set():
            raise Aborted()

    def run_assess_condition(self, spec: Spec, runs: int, out, label: str) -> None:
        host = self.start_host(spec)
        try:
            reader = LogReader(self.data_root)
            reader.new_events()
            window = self.arrange(host, spec, self.status(spec, 0, runs, "(khởi động)"))
            pids = host.pids()
            leaf = leaf_pid(pids)
            for index in range(runs):
                self.check_abort()
                self.overlay.set_text(self.status(spec, index + 1, runs))
                sampler = CoreSampler()
                state_before = throttle_state(leaf) if leaf else None
                t0 = time.perf_counter()
                status, profile = host.request("POST", "/machine/assess", {"force_recalibration": True}, ASSESS_TIMEOUT_S)
                elapsed = time.perf_counter() - t0
                self.check_abort()
                record = {
                    "label": label, "phase": label, "condition": spec.code, "host": spec.host, "visibility": spec.visibility, "mitigation": spec.mitigation,
                    "mitigation_applied": json.loads((host.run_dir / "mitigation.json").read_text(encoding="utf-8")).get("applied"),
                    "run_index": index, "wall_ms": int(time.time() * 1000), "mono_ms": int(time.perf_counter() * 1000),
                    "http_status": status, "tier": profile["tier"] if profile else None, "measurements": profile["measurements"] if profile else None,
                    "elapsed_s": round(elapsed, 2), "power_source": power_source(), "window": window,
                    "engine_pids": [{"pid": p, "ppid": q} for p, q in pids], "leaf_pid": leaf,
                    "throttle_before": state_before, "throttle_after": throttle_state(leaf) if leaf else None,
                    "core_share": sampler.finish(), **self.info, **summarize_events(reader.new_events()),
                }
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                out.flush()
                print(f"[{spec.text}] run {index}: status={status} tier={record['tier']} elapsed={elapsed:.1f}s m={record['measurements']}", flush=True)
                if index + 1 < runs:
                    deadline = time.monotonic() + PAUSE_S
                    while time.monotonic() < deadline:
                        self.check_abort()
                        time.sleep(0.5)
        finally:
            print(f"[{spec.text}] stop: {json.dumps(host.stop())}", flush=True)

    def run_session_condition(self, spec: Spec, runs: int, out, label: str, direction: dict, wav: Path) -> None:
        """Việc 5: mỗi lần là một `engine replay` (cli) thật trong cửa sổ chủ; số đo đọc từ nhật ký của lần đó."""
        for index in range(runs):
            self.check_abort()
            request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0},
                       "direction": direction, "log_text": False, "tuning": SESSION_TUNING}
            order = self.session_dir / f"order-{self.serial + 1}.json"
            order.write_text(json.dumps(request), encoding="utf-8")
            self.serial += 1
            host = EngineHost(spec, self.session_dir, self.data_root, self.serial, os.getpid(), self.tag,
                              engine_args=["--mode", "cli", "--data-root", str(self.data_root), "replay", "--input", str(order)], stdout_file=True)
            self.current = host
            reader = LogReader(self.data_root)
            reader.new_events()
            try:
                window = self.arrange(host, spec, self.status(spec, index + 1, runs, "(phiên thật)"))
                t0 = time.perf_counter()
                done = host.run_dir / "done.flag"
                while not done.exists():
                    self.check_abort()
                    if time.perf_counter() - t0 > SESSION_TIMEOUT_S:
                        raise RuntimeError("session did not finish in time")
                    time.sleep(0.5)
                elapsed = time.perf_counter() - t0
                exit_code = done.read_text(encoding="ascii").strip()
                events = reader.new_events()
                record = {"label": label, "phase": label, "condition": spec.code, "host": spec.host, "visibility": spec.visibility, "mitigation": spec.mitigation,
                          "direction": direction, "run_index": index, "wall_ms": int(time.time() * 1000), "mono_ms": int(time.perf_counter() * 1000),
                          "exit_code": exit_code, "elapsed_s": round(elapsed, 2), "power_source": power_source(), "window": window,
                          **self.info, **summarize_session(events)}
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
                out.flush()
                print(f"[{spec.text}] session {index}: exit={exit_code} elapsed={elapsed:.1f}s", flush=True)
            finally:
                print(f"[{spec.text}] stop: {json.dumps(host.stop())}", flush=True)
            if index + 1 < runs:
                time.sleep(PAUSE_S)

    def cleanup(self) -> list[str]:
        problems = []
        if self.current is not None:
            if self.current.pids():
                self.current.kill()
                time.sleep(1)
            if self.current.pids():
                problems.append("engine process left")
        shutil.rmtree(self.session_dir, ignore_errors=True)
        if self.session_dir.exists():
            problems.append("temp dir left")
        return problems


def summarize_session(events: list[dict]) -> dict:
    """Phiên thật: finalize (value_ms) và decode_ms của final_emitted, translate_done, độ trễ chữ tạm đầu nếu có. Không có chữ."""
    finals, decodes, translates, partials = [], [], [], []
    for event in events:
        name, value = event.get("event"), event.get("value_ms")
        if name == "final_emitted" and value is not None:
            finals.append(round(value, 1))
            import re
            match = re.search(r"decode_ms=([0-9.]+)", event.get("detail") or "")
            if match:
                decodes.append(float(match.group(1)))
        elif name == "translate_done" and value is not None:
            translates.append(round(value, 1))
        elif name == "partial_emitted" and value is not None:
            partials.append(round(value, 1))
    return {"finalize_ms": finals, "decode_ms": decodes, "translate_ms": translates, "partial_ms": partials}


def read_wav_pair() -> dict[str, Path]:
    return {"vi": CALIBRATION_DIR / "cal_vi.wav", "en": CALIBRATION_DIR / "cal_en.wav"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--specs", default=None, help="danh sách điều kiện, ví dụ W-V,W-O,N,W-O:M1")
    parser.add_argument("--sessions", default=None, help="Việc 5: danh sách điều kiện cho phiên thật (không có biện pháp ngoài)")
    parser.add_argument("--selftest", default=None, help="một điều kiện, chạy nhanh: khởi động, GET /machine/hardware, phủ 3 s, tắt, kiểm dọn")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--label", default="phaseA")
    parser.add_argument("--out", default=None)
    parser.add_argument("--direction", default="en-vi", help="nguồn-đích của phiên thật, ví dụ en-vi (đoạn cal_<nguồn>.wav)")
    args = parser.parse_args()

    selftest = Spec(args.selftest) if args.selftest else None
    specs = [selftest] if selftest else [Spec(text) for text in (args.specs or args.sessions or "").split(",") if text]
    if not specs:
        parser.error("give --specs, --sessions or --selftest")
    session_mode = args.sessions is not None
    runs = 1 if selftest else args.runs
    per_condition_s = EST_START_S + runs * (EST_RUN_S + PAUSE_S) if not session_mode else runs * (40 + PAUSE_S)
    estimate_s = 30 if selftest else per_condition_s * len(specs)
    default_out = "e009d_runs.jsonl" if args.specs else "e009d_session.jsonl"
    out_path = Path(args.out) if args.out else RESULTS_DIR / default_out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"{len(specs)} conditions x {runs} runs; expected duration ~{estimate_s / 60:.0f} min (finish ~{datetime.now() + timedelta(seconds=estimate_s):%H:%M}); "
          f"power={power_source()}", flush=True)

    holder: dict = {}
    exit_code = [0]

    def on_abort() -> None:
        runner = holder.get("runner")
        if runner and runner.current:
            runner.current.kill()

    overlay = Overlay(time.monotonic() + max(estimate_s * DEADLINE_FACTOR, 60), on_abort)
    runner = Runner(args, overlay)
    holder["runner"] = runner
    runner.finish_at = datetime.now() + timedelta(seconds=estimate_s)

    def work() -> None:
        try:
            runner.prepare()
            if selftest:
                host = runner.start_host(selftest)
                try:
                    runner.arrange(host, selftest, "E-009d selftest")
                    pids = host.pids()
                    leaf = leaf_pid(pids)
                    status, body = host.request("GET", "/machine/hardware", None, 60)
                    print(f"selftest: hardware status={status} pids={pids} leaf={leaf} throttle={throttle_state(leaf) if leaf else None} "
                          f"window={window_state(host.hwnd) if host.hwnd else None} mitigation={(host.run_dir / 'mitigation.json').read_text(encoding='utf-8')}", flush=True)
                    time.sleep(2)
                finally:
                    print(f"selftest stop: {json.dumps(host.stop())}", flush=True)
                return
            with open(out_path, "a", encoding="utf-8") as out:
                for spec in specs:
                    if session_mode:
                        source, _, target = args.direction.partition("-")
                        runner.run_session_condition(spec, runs, out, args.label, {"source_lang": source, "target_lang": target}, read_wav_pair()[source])
                    else:
                        runner.run_assess_condition(spec, runs, out, args.label)
        except Aborted:
            print("aborted", flush=True)
            exit_code[0] = EXIT_ABORTED
            with open(out_path, "a", encoding="utf-8") as out:
                out.write(json.dumps({"label": args.label, "event": "aborted", "wall_ms": int(time.time() * 1000)}) + "\n")
        except Exception as exc:  # noqa: BLE001
            print(f"error: {type(exc).__name__}: {exc}", flush=True)
            exit_code[0] = 1
        finally:
            overlay.close()

    try:
        overlay.run(threading.Thread(target=work, name="experiment"))
    finally:
        problems = runner.cleanup()
        print(f"cleanup problems: {problems or 'none'}", flush=True)
        if problems and exit_code[0] == 0:
            exit_code[0] = 1
    print(f"done; wrote {out_path}", flush=True)
    return exit_code[0]


if __name__ == "__main__":
    sys.exit(main())
