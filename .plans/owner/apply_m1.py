"""Owner-run diagnostic (Orchestrator, 30/10/2026). NOT product code.

Applies mitigation M1 (turn OFF Windows power throttling / EcoQoS for execution speed) to the running
Live Translate engine started with:  engine\\.venv\\Scripts\\python engine\\main.py --mode web ...
It finds the engine processes by command line (python.exe whose command line contains "main.py" and
"--mode web"), applies M1 to every match (the venv launcher AND the real interpreter), then reads the
setting back. It does not stop, kill or change anything else. Restarting the engine undoes it.

Run (second cmd window, while the engine is running):
    engine\\.venv\\Scripts\\python .plans\\owner\\apply_m1.py
"""
import ctypes
import json
import subprocess
import sys
from ctypes import wintypes

PROCESS_POWER_THROTTLING = 4          # PROCESS_INFORMATION_CLASS.ProcessPowerThrottling
THROTTLE_EXECUTION_SPEED = 0x1        # PROCESS_POWER_THROTTLING_EXECUTION_SPEED
PROCESS_SET_INFORMATION = 0x0200
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


class State(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]


k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k32.OpenProcess.restype = wintypes.HANDLE
k32.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
k32.SetProcessInformation.restype = wintypes.BOOL
k32.GetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
k32.GetProcessInformation.restype = wintypes.BOOL
k32.CloseHandle.argtypes = [wintypes.HANDLE]


def engine_processes():
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
          "Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json -Compress")
    out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, check=True).stdout.strip()
    if not out:
        return []
    items = json.loads(out)
    items = items if isinstance(items, list) else [items]
    return [p for p in items if p.get("CommandLine") and "main.py" in p["CommandLine"] and "--mode web" in p["CommandLine"]]


def apply(pid: int) -> str:
    h = k32.OpenProcess(PROCESS_SET_INFORMATION | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return f"OpenProcess failed, win32 error {ctypes.get_last_error()}"
    try:
        s = State(1, THROTTLE_EXECUTION_SPEED, 0)
        if not k32.SetProcessInformation(h, PROCESS_POWER_THROTTLING, ctypes.byref(s), ctypes.sizeof(s)):
            return f"SetProcessInformation failed, win32 error {ctypes.get_last_error()}"
        r = State(1, 0, 0)
        if not k32.GetProcessInformation(h, PROCESS_POWER_THROTTLING, ctypes.byref(r), ctypes.sizeof(r)):
            return f"applied; read-back failed, win32 error {ctypes.get_last_error()}"
        return f"applied; read-back ControlMask={r.ControlMask} StateMask={r.StateMask} (expect 1 and 0)"
    finally:
        k32.CloseHandle(h)


def main() -> int:
    procs = engine_processes()
    if not procs:
        print("No running engine found (python.exe ... main.py --mode web). Start the engine first.")
        return 1
    for p in procs:
        print(f"PID {p['ProcessId']} (parent {p['ParentProcessId']}): {apply(int(p['ProcessId']))}")
    print("Done. M1 stays until the engine is restarted.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
