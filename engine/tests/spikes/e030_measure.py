r"""E-030: công cụ đo, chạy tay (không phải test). Windows, venv của engine, KHÔNG dùng bộ test v5test-*.

  prepare  <work_dir>                       dựng data_root (nhập gói) và hai tệp âm thanh trong work_dir
  ram      <work_dir> <flag 0|1>            G10: một phiên 3 làn vi/en/ru (nguồn tệp, một luồng chung), lấy mẫu RAM mỗi giây
  qos      <work_dir> <fg|bg> [qos_off]     D-7: 5 phút clip vi, 1 làn vi->en, cờ bật; engine trong cửa sổ console ở trước (fg) hoặc thu nhỏ (bg)

Đường chạy: engine --mode web --no-browser (đường có sẵn, hợp đồng hiện hành; viết từ 2.7.0, POST /machine/assess rồi POST /session/start với lanes).
Số thô ghi vào results/engine/e030_<tên>_<dấu thời gian>.* (không bao giờ ghi đè).
"""
from __future__ import annotations

import ctypes
import http.client
import json
import os
import re
import subprocess
import sys
import threading
import time
import wave
from ctypes import wintypes
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
MAIN_PY = REPO / "engine" / "main.py"
RESULTS = REPO / "results" / "engine"
DATASETS = Path(os.environ.get("LT_DATASETS_DIR", r"E:\LiveTranslateData\datasets"))
V4 = Path(r"E:\LiveTranslate_models\packs_release_v4")
V5 = Path(r"E:\LiveTranslate_models\packs_v5")
ARCHIVES = [V4 / n for n in ("vad-silero-1.0.0.zip", "asr-vi-zipformer-1.0.0.zip", "asr-en-parakeet-1.0.0.zip", "asr-ru-vosk-1.0.0.zip",
                             "mt-envit5-1.1.0.zip", "mt-opus-en-ru-1.0.0.zip", "mt-opus-ru-en-1.0.0.zip")] + [V5 / "punct-horizon-small-1.0.0.zip"]
LISTENING = re.compile(r"^listening: http://127\.0\.0\.1:(\d+)/#api=http%3A%2F%2F127\.0\.0\.1%3A\1&token=([A-Za-z0-9_-]+)$")
LANES_3 = [{"source_lang": "vi", "target_langs": ["en"]}, {"source_lang": "en", "target_langs": ["vi"]}, {"source_lang": "ru", "target_langs": ["en"]}]
LANE_VI = [{"source_lang": "vi", "target_langs": ["en"]}]
STAMP = time.strftime("%Y%m%d_%H%M%S")


def clips(lang: str) -> list[Path]:
    return sorted((DATASETS / f"v5dev-{lang}-longform-v3" / "audio").glob("*.wav"))


def build_wav(out: Path, parts: list[tuple[str, float]]) -> float:
    """Ghép clip dev (16 kHz mono s16) theo (ngôn ngữ, số giây mục tiêu): lấy clip nguyên cho tới khi đủ số giây."""
    frames, rate = [], 16000
    for lang, seconds in parts:
        got = 0.0
        for clip in clips(lang):
            if got >= seconds:
                break
            with wave.open(str(clip)) as w:
                assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, rate)
                frames.append(w.readframes(w.getnframes()))
                got += w.getnframes() / rate
    data = b"".join(frames)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(data)
    return len(data) / 2 / rate


def prepare(work: Path) -> None:
    work.mkdir(parents=True, exist_ok=True)
    root = work / "data_root"
    for archive in ARCHIVES:
        assert archive.is_file(), archive
        done = subprocess.run([sys.executable, str(MAIN_PY), "--mode", "cli", "--data-root", str(root), "import-pack", "--archive_path", str(archive)],
                              capture_output=True, text=True, encoding="utf-8")
        print(archive.name, done.returncode, done.stdout.strip()[-120:], done.stderr.strip()[-200:])
        assert done.returncode == 0
    # G10: một luồng 10 phút (đủ ba ngôn ngữ, mỗi làn đều nhận cả luồng như mic thật); D-7: ~5 phút vi.
    print("mix10", build_wav(work / "mix10.wav", [("vi", 200), ("en", 200), ("ru", 200)]))
    print("vi5", build_wav(work / "vi5.wav", [("vi", 300)]))


class Kernel:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t)]

    class PE(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", wintypes.LONG),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]

    class THROTTLE(ctypes.Structure):
        _fields_ = [("Version", wintypes.ULONG), ("ControlMask", wintypes.ULONG), ("StateMask", wintypes.ULONG)]

    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.Process32FirstW.argtypes = k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PE)]
    k32.GetPriorityClass.argtypes = [wintypes.HANDLE]
    k32.GetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]

    @classmethod
    def tree(cls, root_pid: int) -> list[int]:
        snap = cls.k32.CreateToolhelp32Snapshot(0x2, 0)
        entry = cls.PE()
        entry.dwSize = ctypes.sizeof(cls.PE)
        parents: dict[int, int] = {}
        ok = cls.k32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            parents[entry.th32ProcessID] = entry.th32ParentProcessID
            ok = cls.k32.Process32NextW(snap, ctypes.byref(entry))
        cls.k32.CloseHandle(snap)
        found, grew = {root_pid}, True
        while grew:
            grew = False
            for pid, parent in parents.items():
                if parent in found and pid not in found:
                    found.add(pid)
                    grew = True
        return sorted(p for p in found if p in parents or p == root_pid)

    @classmethod
    def memory(cls, pid: int):
        handle = cls.k32.OpenProcess(0x1000 | 0x0400, False, pid)
        if not handle:
            return None
        try:
            pmc = cls.PMC()
            pmc.cb = ctypes.sizeof(cls.PMC)
            return (pmc.WorkingSetSize, pmc.PrivateUsage) if cls.psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb) else None
        finally:
            cls.k32.CloseHandle(handle)

    @classmethod
    def qos_state(cls, pid: int) -> dict:
        handle = cls.k32.OpenProcess(0x1000, False, pid)
        if not handle:
            return {"pid": pid, "error": "open"}
        try:
            state = cls.THROTTLE(1, 0, 0)
            ok = cls.k32.GetProcessInformation(handle, 4, ctypes.byref(state), ctypes.sizeof(state))
            return {"pid": pid, "priority_class": hex(cls.k32.GetPriorityClass(handle)),
                    "throttle_control_mask": state.ControlMask if ok else None, "throttle_state_mask": state.StateMask if ok else None}
        finally:
            cls.k32.CloseHandle(handle)


class Engine:
    def __init__(self, data_root: Path, env_extra: dict, window: str | None = None):
        env = dict(os.environ, **env_extra)
        env.pop("PYTHONPATH", None)
        kwargs: dict = {}
        if window:
            info = subprocess.STARTUPINFO()
            info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            info.wShowWindow = 5 if window == "fg" else 7  # SW_SHOW (kích hoạt, ở trước) / SW_SHOWMINNOACTIVE (thu nhỏ)
            kwargs = {"startupinfo": info, "creationflags": subprocess.CREATE_NEW_CONSOLE}
        self.proc = subprocess.Popen([sys.executable, str(MAIN_PY), "--mode", "web", "--no-browser", "--data-root", str(data_root)],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env, **kwargs)
        self.stderr: list[str] = []
        match = None
        while match is None:
            line = self.proc.stderr.readline()
            assert line, f"engine exited early: {self.stderr!r}"
            self.stderr.append(line.rstrip())
            match = LISTENING.match(line.strip())
        self.port, self.token = int(match.group(1)), match.group(2)
        threading.Thread(target=lambda: [self.stderr.append(x.rstrip()) for x in self.proc.stderr], daemon=True).start()
        threading.Thread(target=lambda: [None for _ in self.proc.stdout], daemon=True).start()

    def call(self, method: str, path: str, body=None, timeout: float = 60):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            conn.putheader("Host", f"127.0.0.1:{self.port}")
            conn.putheader("X-LT-Token", self.token)
            data = json.dumps(body).encode() if body is not None else None
            if data is not None:
                conn.putheader("Content-Type", "application/json")
                conn.putheader("Content-Length", str(len(data)))
            conn.endheaders(data)
            response = conn.getresponse()
            return response.status, json.loads(response.read() or b"null")
        finally:
            conn.close()

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=20)


def run_session(engine: Engine, wav: Path, lanes: list, sample_ram: bool, qos_probe: bool = False) -> dict:
    status, profile = engine.call("POST", "/machine/assess", {"force_recalibration": False}, timeout=900)
    assert status == 200, (status, profile)
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0}, "lanes": lanes, "log_text": False}
    began = time.monotonic()
    status, started = engine.call("POST", "/session/start", request, timeout=300)
    assert status == 200, (status, started)
    samples, qos = [], []
    while True:
        status, current = engine.call("GET", "/session/current")
        if not current["active"]:
            break
        now = round(time.monotonic() - began, 1)
        if sample_ram:
            ws = pv = 0
            pids = Kernel.tree(engine.proc.pid)
            for pid in pids:
                mem = Kernel.memory(pid)
                if mem:
                    ws, pv = ws + mem[0], pv + mem[1]
            samples.append({"t_s": now, "working_set_mb": round(ws / 2**20, 1), "commit_mb": round(pv / 2**20, 1), "processes": len(pids)})
        if qos_probe and len(qos) < 3 and now > 30 * (len(qos) + 1):
            qos.append([Kernel.qos_state(pid) for pid in Kernel.tree(engine.proc.pid)])
        time.sleep(1.0)
    status, summary = engine.call("POST", "/session/stop", {"session_id": started["session_id"]})
    return {"profile_tier": profile.get("tier"), "started": started, "summary": summary, "samples": samples, "qos": qos}


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))] if ordered else float("nan")


def log_stats(log_path: str) -> dict:
    events = [json.loads(line) for line in Path(log_path).read_text(encoding="utf-8").splitlines() if line.strip()]
    applied = [e["value_ms"] for e in events if e["event"] == "punct_applied" and e.get("value_ms") is not None]
    loaded = [e["detail"] for e in events if e["event"] == "pack_loaded"]
    return {"punct_applied_count": len(applied), "punct_p50_ms": round(percentile(applied, 0.5), 1), "punct_p95_ms": round(percentile(applied, 0.95), 1),
            "punct_max_ms": round(max(applied), 1) if applied else None,
            "pack_loaded_details": loaded, "punct_pack_loaded_count": sum(1 for d in loaded if d and d.startswith("punct")),
            "sentence_committed": sum(1 for e in events if e["event"] == "sentence_committed")}


def system_cpu() -> tuple[int, int, int]:
    idle, kern, user = (wintypes.FILETIME() for _ in range(3))
    Kernel.k32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
    return tuple((f.dwHighDateTime << 32) | f.dwLowDateTime for f in (idle, kern, user))


def machine_note() -> dict:
    import platform
    mem = ctypes.c_ulonglong()
    Kernel.k32.GetPhysicallyInstalledSystemMemory(ctypes.byref(mem))
    return {"cpu_count_logical": os.cpu_count(), "platform": platform.platform(), "python": sys.version.split()[0], "ram_gb": round(mem.value / 2**20, 1)}


def save(name: str, payload: dict) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"e030_{name}_{STAMP}.json"
    assert not path.exists()
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    return path


def main() -> None:
    cmd, work = sys.argv[1], Path(sys.argv[2])
    if cmd == "prepare":
        prepare(work)
        return
    t0 = system_cpu()
    if cmd == "ram":
        flag = sys.argv[3]
        engine = Engine(work / "data_root", {"LT_SENTENCE_ASSEMBLY": flag})
        try:
            result = run_session(engine, work / "mix10.wav", LANES_3, sample_ram=True)
        finally:
            engine.stop()
        ws = [s["working_set_mb"] for s in result["samples"]]
        pv = [s["commit_mb"] for s in result["samples"]]
        stats = {"flag": flag, "duration_s": len(ws), "working_set_peak_mb": max(ws), "working_set_mean_mb": round(sum(ws) / len(ws), 1),
                 "commit_peak_mb": max(pv), "commit_mean_mb": round(sum(pv) / len(pv), 1), **log_stats(result["started"]["log_path"])}
        print(json.dumps(stats))
        result["stats"] = stats
        t1 = system_cpu()
        result["machine"] = machine_note() | {"system_cpu_busy_fraction": round(1 - (t1[0] - t0[0]) / max(1, (t1[1] - t0[1]) + (t1[2] - t0[2])), 3)}
        print(save(f"ram_flag{flag}", result))
    elif cmd == "qos":
        window, qos_off = sys.argv[3], len(sys.argv) > 4
        engine = Engine(work / "data_root", {"LT_SENTENCE_ASSEMBLY": "1"}, window=window)
        try:
            result = run_session(engine, work / "vi5.wav", LANE_VI, sample_ram=False, qos_probe=True)
        finally:
            engine.stop()
        stats = {"window": window, "qos_off": qos_off, **log_stats(result["started"]["log_path"])}
        print(json.dumps(stats))
        result["stats"] = stats
        t1 = system_cpu()
        result["machine"] = machine_note() | {"system_cpu_busy_fraction": round(1 - (t1[0] - t0[0]) / max(1, (t1[1] - t0[1]) + (t1[2] - t0[2])), 3)}
        print(save(f"qos_{window}{'_qosoff' if qos_off else ''}", result))


if __name__ == "__main__":
    main()
