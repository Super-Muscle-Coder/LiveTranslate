"""Thí nghiệm phép đo máy (E-009c Việc 1, và Việc 4 với --label confirm). Không phải test (tên không bắt đầu bằng test_).

Chạy:  engine\\.venv\\Scripts\\python engine\\tests\\assess_machine\\calibration_experiment.py [--dry-run] [--conditions a,b] [--runs 8]

Mỗi điều kiện khởi động MỘT tiến trình `engine --mode web --no-browser` (thư mục dữ liệu tạm ngoài kho), đặt thiết lập tiến trình lên tiến
trình con TRƯỚC lần đo đầu, gọi `POST /machine/assess {"force_recalibration": true}` N lần (nghỉ giữa hai lần), rồi dừng engine bằng
CTRL_BREAK theo PID. Mỗi lần đo ghi một dòng jsonl (số đo từ nhật ký `logs\\engine-*.jsonl` của thư mục tạm). Token chỉ ở bộ nhớ:
không ghi ra tệp hay màn hình. Không có chữ trong kết quả. Đồng hồ: perf_counter (đơn điệu) cho khoảng thời gian, time.time cho mốc.
`affinity4*` là GIẢ LẬP máy mức tối thiểu (SetProcessAffinityMask 4 luồng logic đầu), không dùng để chọn.
"""
from __future__ import annotations

import argparse
import ctypes
import glob
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from ctypes import wintypes
from datetime import datetime, timedelta
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = ENGINE_DIR.parent
MAIN_PY = ENGINE_DIR / "main.py"
RESULTS_DIR = REPO_DIR / "results" / "engine"
PACKS_DIR = Path(r"E:\LiveTranslate_models\packs")
PACK_ZIPS = ("vad-silero-1.0.0.zip", "asr-vi-zipformer-1.0.0.zip", "asr-en-parakeet-1.0.0.zip", "mt-envit5-1.0.0.zip")

CONDITIONS = ("default", "no_throttling", "high_priority", "affinity4", "no_throttling_affinity4")
SIMULATED = frozenset({"affinity4", "no_throttling_affinity4"})
AFFINITY_LOGICAL_THREADS = 4

LISTEN_RE = re.compile(r"listening: http://127\.0\.0\.1:(\d+)/#\S*?token=([A-Za-z0-9_\-]+)")
LISTEN_TIMEOUT_S = 60
ASSESS_TIMEOUT_S = 600
STOP_TIMEOUT_S = 30
PAUSE_S = 10
RUNS = 8
DRYRUN_RUNS = 2
EST_RUN_S_LOW, EST_RUN_S_HIGH = 35, 60

PROCESS_POWER_THROTTLING = 4
THROTTLE_EXECUTION_SPEED = 0x1
HIGH_PRIORITY_CLASS = 0x80

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class PowerThrottlingState(ctypes.Structure):
    _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]


class PowerStatus(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte), ("BatteryLifePercent", ctypes.c_ubyte),
                ("SystemStatusFlag", ctypes.c_ubyte), ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]


def _result(ok: bool) -> dict:
    return {"ok": True} if ok else {"ok": False, "win32_error": ctypes.get_last_error()}


def set_no_throttling(handle: int) -> dict:
    state = PowerThrottlingState(1, THROTTLE_EXECUTION_SPEED, 0)
    kernel32.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel32.SetProcessInformation.restype = wintypes.BOOL
    return _result(kernel32.SetProcessInformation(handle, PROCESS_POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)))


def set_high_priority(handle: int) -> dict:
    kernel32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    kernel32.SetPriorityClass.restype = wintypes.BOOL
    return _result(kernel32.SetPriorityClass(handle, HIGH_PRIORITY_CLASS))


def set_affinity(handle: int, logical_threads: int) -> dict:
    kernel32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
    kernel32.SetProcessAffinityMask.restype = wintypes.BOOL
    return _result(kernel32.SetProcessAffinityMask(handle, (1 << logical_threads) - 1))


def apply_condition(handle: int, condition: str) -> dict:
    applied = {}
    if condition in ("no_throttling", "no_throttling_affinity4"):
        applied["no_throttling"] = set_no_throttling(handle)
    if condition == "high_priority":
        applied["high_priority"] = set_high_priority(handle)
    if condition in SIMULATED:
        applied["affinity4"] = set_affinity(handle, AFFINITY_LOGICAL_THREADS)
    return applied


def power_source() -> str:
    status = PowerStatus()
    if not kernel32.GetSystemPowerStatus(ctypes.byref(status)):
        return "unknown"
    return {0: "battery", 1: "ac"}.get(status.ACLineStatus, "unknown")


def machine_info() -> dict:
    import ctranslate2
    import numpy
    import sherpa_onnx

    cpu = platform.processor()
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    except OSError:
        pass
    return {
        "cpu": cpu, "logical_cores": os.cpu_count(), "platform": platform.platform(), "python": platform.python_version(),
        "sherpa_onnx": sherpa_onnx.__version__, "ctranslate2": ctranslate2.__version__, "numpy": numpy.__version__,
    }


class EngineProcess:
    """Một engine web con. Token chỉ ở thuộc tính trong bộ nhớ."""

    def __init__(self, data_root: Path) -> None:
        self.data_root = data_root
        self.proc = subprocess.Popen(
            [sys.executable, str(MAIN_PY), "--mode", "web", "--data-root", str(data_root), "--no-browser"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8",
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        )
        self.port: int | None = None
        self.token: str | None = None
        self._found = threading.Event()
        threading.Thread(target=self._read_stderr, daemon=True).start()
        if not self._found.wait(LISTEN_TIMEOUT_S):
            self.stop()
            raise RuntimeError("engine did not print its listening line in time")

    def _read_stderr(self) -> None:
        for line in self.proc.stderr:  # luôn rút cạn để engine không bị chặn; không in dòng nào ra màn hình
            match = LISTEN_RE.search(line)
            if match and not self._found.is_set():
                self.port, self.token = int(match.group(1)), match.group(2)
                self._found.set()

    @property
    def handle(self) -> int:
        return int(self.proc._handle)  # noqa: SLF001  (tay cầm đầy đủ quyền do CreateProcess trả)

    def assess(self) -> tuple[int, dict | None]:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/machine/assess", data=json.dumps({"force_recalibration": True}).encode(),
            method="POST", headers={"Content-Type": "application/json", "X-LT-Token": self.token},
        )
        try:
            with urllib.request.urlopen(request, timeout=ASSESS_TIMEOUT_S) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, None

    def stop(self) -> int | None:
        if self.proc.poll() is None:
            try:
                self.proc.send_signal(signal.CTRL_BREAK_EVENT)
                self.proc.wait(STOP_TIMEOUT_S)
            except (subprocess.TimeoutExpired, OSError):
                self.proc.kill()  # PID của chính tiến trình con này (L10)
                self.proc.wait(STOP_TIMEOUT_S)
        return self.proc.returncode


class LogReader:
    """Đọc phần nhật ký mới (theo vị trí byte từng tệp) của thư mục dữ liệu tạm."""

    def __init__(self, data_root: Path) -> None:
        self._pattern = str(data_root / "logs" / "*.jsonl")
        self._offsets: dict[str, int] = {}

    def new_events(self) -> list[dict]:
        events = []
        for path in sorted(glob.glob(self._pattern)):
            with open(path, "rb") as handle:
                handle.seek(self._offsets.get(path, 0))
                data = handle.read()
            complete = data.rfind(b"\n") + 1
            self._offsets[path] = self._offsets.get(path, 0) + complete
            for line in data[:complete].splitlines():
                try:
                    events.append(json.loads(line))
                except ValueError:
                    continue
        return sorted(events, key=lambda e: e.get("mono_ms") or 0)


def summarize_events(events: list[dict]) -> dict:
    """Gom theo phiên đoạn (session_id): ngôn ngữ lấy từ gói nhận dạng đã nạp (pack_loaded, `asr-<ngôn ngữ>-...`)."""
    sessions: dict[str, dict] = {}
    order: list[str] = []
    for event in events:
        sid = event.get("session_id")
        if not sid:
            continue
        entry = sessions.setdefault(sid, {"language": None, "finalize_ms": [], "decode_ms": [], "translate_ms": []})
        if sid not in order:
            order.append(sid)
        if event.get("event") == "pack_loaded":
            match = re.match(r"asr-([a-z]{2})-", event.get("detail") or "")
            if match:
                entry["language"] = match.group(1)
        elif event.get("event") == "final_emitted" and event.get("value_ms") is not None:
            entry["finalize_ms"].append(round(event["value_ms"], 1))
            decode = re.search(r"decode_ms=([0-9.]+)", event.get("detail") or "")
            if decode:
                entry["decode_ms"].append(float(decode.group(1)))
        elif event.get("event") == "translate_done" and event.get("value_ms") is not None:
            entry["translate_ms"].append(round(event["value_ms"], 1))
    clips = []
    for index, sid in enumerate(order):
        entry = sessions[sid]
        if not entry["finalize_ms"] and not entry["translate_ms"]:
            continue
        entry["translate_ms"] = entry["translate_ms"][1:]  # lần dịch đầu của mỗi đoạn là lần khởi động (không đo)
        clips.append({"order": len(clips), **entry})
    tier = next((e.get("detail") for e in events if e.get("event") == "tier_chosen"), None)
    run = next((e for e in events if e.get("event") == "calibration_run"), None)
    # pack_loaded chỉ ghi lần nạp đầu của gói; các lần sau lấy ngôn ngữ theo thứ tự đoạn của calibration_run (`clips=vi,en`), lần lượt theo lượt.
    order_langs = (re.search(r"clips=([a-z,]+)", run.get("detail") or "") if run else None)
    languages = order_langs.group(1).split(",") if order_langs else []
    for clip in clips:
        if clip["language"] is None and languages:
            clip["language"] = languages[clip["order"] % len(languages)]
        clip["pass_index"] = clip["order"] // len(languages) if languages else 0
    return {"clips": clips, "log_tier_detail": tier, "log_calibration_detail": run.get("detail") if run else None}


def import_packs(data_root: Path) -> None:
    for name in PACK_ZIPS:
        done = subprocess.run(
            [sys.executable, str(MAIN_PY), "--mode", "cli", "--data-root", str(data_root), "import-pack", "--archive_path", str(PACKS_DIR / name)],
            capture_output=True, text=True, encoding="utf-8",
        )
        if done.returncode != 0:
            raise RuntimeError(f"import-pack {name} exit {done.returncode}")


def run_condition(condition: str, runs: int, pause_s: float, data_root: Path, info: dict, label: str, out) -> None:
    engine = EngineProcess(data_root)
    reader = LogReader(data_root)
    try:
        applied = apply_condition(engine.handle, condition)
        print(f"[{condition}] settings: {json.dumps(applied)}", flush=True)
        reader.new_events()  # bỏ phần nhật ký khởi động
        for index in range(runs):
            t0 = time.perf_counter()
            status, profile = engine.assess()
            elapsed = time.perf_counter() - t0
            record = {
                "label": label, "condition": condition, "simulated": condition in SIMULATED, "settings_applied": applied,
                "run_index": index, "wall_ms": int(time.time() * 1000), "mono_ms": int(time.perf_counter() * 1000),
                "http_status": status, "tier": profile["tier"] if profile else None,
                "measurements": profile["measurements"] if profile else None,
                "elapsed_s": round(elapsed, 2), "power_source": power_source(), **info, **summarize_events(reader.new_events()),
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()
            print(f"[{condition}] run {index}: status={status} tier={record['tier']} elapsed={elapsed:.1f}s m={record['measurements']}", flush=True)
            if index + 1 < runs:
                time.sleep(pause_s)
    finally:
        print(f"[{condition}] engine exit code {engine.stop()}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--conditions", default=None)
    parser.add_argument("--runs", type=int, default=None)
    parser.add_argument("--pause-s", type=float, default=PAUSE_S)
    parser.add_argument("--label", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--data-root", default=None, help="dùng lại thư mục dữ liệu đã nhập gói (không xóa khi xong)")
    args = parser.parse_args()
    conditions = tuple(args.conditions.split(",")) if args.conditions else (("default",) if args.dry_run else CONDITIONS)
    unknown = [c for c in conditions if c not in CONDITIONS]
    if unknown:
        parser.error(f"unknown condition {unknown}")
    runs = args.runs or (DRYRUN_RUNS if args.dry_run else RUNS)
    label = args.label or ("dryrun" if args.dry_run else "experiment")
    out_path = Path(args.out) if args.out else RESULTS_DIR / ("e009c_calibration_dryrun.jsonl" if args.dry_run else "e009c_calibration_runs.jsonl")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    total = len(conditions) * runs
    print(f"{total} runs; expected duration {total * (EST_RUN_S_LOW + args.pause_s) / 60:.0f}-{total * (EST_RUN_S_HIGH + args.pause_s) / 60:.0f} min "
          f"(finish {datetime.now() + timedelta(seconds=total * (EST_RUN_S_LOW + args.pause_s)):%H:%M}-"
          f"{datetime.now() + timedelta(seconds=total * (EST_RUN_S_HIGH + args.pause_s)):%H:%M}); power={power_source()}", flush=True)
    info = machine_info()
    own_root = args.data_root is None
    data_root = Path(args.data_root) if args.data_root else Path(tempfile.gettempdir()) / f"lt-e009c-{datetime.now():%Y%m%dT%H%M%S}"
    if own_root:
        data_root.mkdir(parents=True)
        import_packs(data_root)
    try:
        with open(out_path, "a", encoding="utf-8") as out:
            for condition in conditions:
                run_condition(condition, runs, args.pause_s, data_root, info, label, out)
    finally:
        if own_root:
            shutil.rmtree(data_root, ignore_errors=True)
    print(f"done; wrote {out_path}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
