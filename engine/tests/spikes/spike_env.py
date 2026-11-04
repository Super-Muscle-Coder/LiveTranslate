# ===WCA-CHECKPOINT-START===
# workflow: tests.spikes
# clause: clause_b_engine
# component: adapters
# last_updated_by: coding-agent@2026-11-02#E013
# last_updated_at: 2026-11-02T20:00:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Công cụ thăm dò E-013 (KHÔNG phải test, KHÔNG nằm trong đường import của sản phẩm; tên tệp không bắt đầu bằng test_). Dựng môi trường đo trong
#       một tiến trình: nhập gói thật vào thư mục dữ liệu làm việc NẰM TRONG KHO (engine/tests/spikes/_e013_work, xóa khi xong), ráp lại các Router thật
#       của recognize_speech, translate_text, capture_audio (như main.build_pipeline_routers) nhưng với đầu nhận (sink) của công cụ, nhật ký sự kiện thật
#       được bọc để ghi nhớ trong bộ nhớ (không chữ). Không sửa mã sản phẩm: mô hình dùng chung giữa hai làn là một lớp bọc model_factory ở đây.
#       Âm thanh: ghép từ test_wavs THẬT của nhà phát hành (điều cấm 4); chữ nhận dạng chỉ nằm trong bộ nhớ (quy ước 6).
#     written_at: 2026-11-02
# ===WCA-CHECKPOINT-END===
"""Môi trường đo E-013: gói thật, Router thật, âm thanh thật; giới hạn nhân giả lập; đếm bộ nhớ; thống kê."""
from __future__ import annotations

import ctypes
import json
import os
import platform
import subprocess
import sys
import threading
import time
import wave
from ctypes import wintypes
from pathlib import Path

SPIKES_DIR = Path(__file__).resolve().parent
ENGINE_DIR = SPIKES_DIR.parents[1]
REPO_DIR = ENGINE_DIR.parent
MAIN_PY = ENGINE_DIR / "main.py"
WORK_DIR = SPIKES_DIR / "_e013_work"
DATA_ROOT = WORK_DIR / "data_root"
AUDIO_DIR = WORK_DIR / "audio"
RESULTS_JSONL = Path(os.environ.get("E013_OUT") or REPO_DIR / "results" / "engine" / "e013_runs.jsonl")
PACKS = ("vad-silero", "asr-vi-zipformer", "asr-en-parakeet", "mt-envit5")
IMPORTED_MARK = DATA_ROOT / ".e013_packs_imported"

VI_WAVS = "zipformer_vi_int8_2025_04_20/sherpa-onnx-zipformer-vi-int8-2025-04-20/test_wavs"
EN_PARAKEET_WAVS = "parakeet_tdt_0.6b_v2_int8/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/test_wavs"
EN_MOONSHINE_BASE = "moonshine_base_en_int8/sherpa-onnx-moonshine-base-en-int8/test_wavs"
EN_MOONSHINE_TINY = "moonshine_tiny_en_int8/sherpa-onnx-moonshine-tiny-en-int8/test_wavs"
AUDIO_POOL = {
    "vi": [f"{VI_WAVS}/{n}.wav" for n in (0, 1, 2)],
    "en": [f"{EN_PARAKEET_WAVS}/0.wav", f"{EN_MOONSHINE_BASE}/0.wav", f"{EN_MOONSHINE_BASE}/1.wav",
           f"{EN_MOONSHINE_TINY}/0.wav", f"{EN_MOONSHINE_TINY}/1.wav"],
}
OTHER = {"vi": "en", "en": "vi"}
SAMPLE_RATE = 16000
LEAD_SILENCE_MS = 1000
TAIL_SILENCE_MS = 3000
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
SIMULATED_LOGICAL = 4


class SpikeError(Exception):
    pass


def models_dirs() -> tuple[Path, Path]:
    packs = Path(os.environ.get("LT_PACKS_DIR", r"E:\LiveTranslate_models\packs"))
    models = Path(os.environ.get("LT_MODELS_DIR", r"E:\LiveTranslate_models"))
    for pack in PACKS:
        if not (packs / f"{pack}-1.0.0.zip").is_file():
            raise SpikeError(f"pack archive missing: {pack}")
    return packs, models


# ---- giới hạn nhân giả lập, bộ nhớ, máy yên ----

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.GetCurrentProcess.restype = wintypes.HANDLE
_k32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
_k32.SetProcessAffinityMask.restype = wintypes.BOOL


def apply_core_limit(limited: bool) -> dict:
    """limited=True: GIẢ LẬP máy 4 luồng logic (SetProcessAffinityMask, 4 luồng logic đầu), như phép đo S-001b/E-009c."""
    if not limited:
        return {"cores": os.cpu_count(), "simulated": False}
    mask = (1 << SIMULATED_LOGICAL) - 1
    ok = bool(_k32.SetProcessAffinityMask(_k32.GetCurrentProcess(), mask))
    if not ok:
        raise SpikeError(f"SetProcessAffinityMask failed ({ctypes.get_last_error()})")
    return {"cores": SIMULATED_LOGICAL, "simulated": True}


class _Counters(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t),
    ]


_psapi = ctypes.WinDLL("psapi", use_last_error=True)
_psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
_psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
MB = 1024 * 1024


def memory_mb() -> dict:
    """Bộ nhớ CỦA CHÍNH TIẾN TRÌNH này (MB): private, working set, commit và đỉnh của chúng từ lúc tiến trình bắt đầu."""
    c = _Counters()
    c.cb = ctypes.sizeof(c)
    if not _psapi.GetProcessMemoryInfo(_k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise SpikeError("GetProcessMemoryInfo failed")
    return {
        "private": round(c.PrivateUsage / MB, 1), "working_set": round(c.WorkingSetSize / MB, 1), "commit": round(c.PagefileUsage / MB, 1),
        "peak_working_set": round(c.PeakWorkingSetSize / MB, 1), "peak_commit": round(c.PeakPagefileUsage / MB, 1),
    }


class MemorySampler:
    """Lấy mẫu bộ nhớ mỗi interval_s trên một luồng; giữ cực đại của private, working set, commit trong khoảng chạy."""

    def __init__(self, interval_s: float = 0.1) -> None:
        self._interval = interval_s
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.max = {"private": 0.0, "working_set": 0.0, "commit": 0.0}
        self.samples = 0

    def __enter__(self) -> "MemorySampler":
        self._thread = threading.Thread(target=self._run, name="e013-memory-sampler", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(2)

    def _run(self) -> None:
        while not self._stop.is_set():
            sample = memory_mb()
            self.samples += 1
            for key in self.max:
                self.max[key] = max(self.max[key], sample[key])
            self._stop.wait(self._interval)


class _FileTime(ctypes.Structure):
    _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]


def _filetime(ft: _FileTime) -> int:
    return (ft.hi << 32) | ft.lo


def system_idle_pct(seconds: float = 1.0) -> float:
    """Phần trăm CPU cả máy rảnh trong `seconds` (GetSystemTimes): dấu hiệu máy có yên không."""
    idle, kernel, user = _FileTime(), _FileTime(), _FileTime()
    _k32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
    a = (_filetime(idle), _filetime(kernel), _filetime(user))
    time.sleep(seconds)
    _k32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
    b = (_filetime(idle), _filetime(kernel), _filetime(user))
    total = (b[1] - a[1]) + (b[2] - a[2])  # kernel đã gồm idle
    return round(100.0 * (b[0] - a[0]) / total, 1) if total else 0.0


def machine_info(limit: dict) -> dict:
    import ctranslate2
    import numpy
    import sherpa_onnx

    cpu = platform.processor()
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"], capture_output=True, text=True, timeout=30)
        cpu = out.stdout.strip() or cpu
        mem = subprocess.run(["powershell", "-NoProfile", "-Command", "[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1MB)"],
                             capture_output=True, text=True, timeout=30)
        ram_mb = int(mem.stdout.strip() or 0)
    except Exception:  # noqa: BLE001
        ram_mb = 0
    return {
        "cpu": cpu, "logical_cores_machine": os.cpu_count(), "cores_used": limit["cores"], "simulated": limit["simulated"], "ram_mb": ram_mb,
        "platform": platform.platform(), "python": platform.python_version(), "sherpa_onnx": sherpa_onnx.__version__,
        "ctranslate2": ctranslate2.__version__, "numpy": numpy.__version__,
        "idle_pct_1s": system_idle_pct(1.0),
    }


# ---- thống kê ----

def percentile(values: list[float], q: float) -> float | None:
    """Phân vị nội suy tuyến tính (q trong 0..100); None nếu không có mẫu."""
    if not values:
        return None
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q / 100.0
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def summarize(values: list[float]) -> dict:
    return {
        "n": len(values), "p50": _r(percentile(values, 50)), "p95": _r(percentile(values, 95)), "max": _r(max(values) if values else None),
    }


def _r(value):
    return None if value is None else round(value, 1)


def append_jsonl(record: dict) -> None:
    RESULTS_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_JSONL, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=True, separators=(",", ":")) + "\n")


# ---- dữ liệu làm việc: gói đã nhập, âm thanh ghép ----

def ensure_packs_imported() -> Path:
    """Nhập bốn gói thật vào DATA_ROOT (trong kho, không vào git: thư mục bị xóa khi xong). Dùng `engine import-pack` thật."""
    if IMPORTED_MARK.is_file():
        return DATA_ROOT
    packs, _models = models_dirs()
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    for pack in PACKS:
        archive = packs / f"{pack}-1.0.0.zip"
        result = subprocess.run(
            [sys.executable, str(MAIN_PY), "--mode", "cli", "--data-root", str(DATA_ROOT), "import-pack", "--archive_path", str(archive)],
            capture_output=True, text=True, encoding="utf-8", env=env, timeout=900,
        )
        if result.returncode != 0:
            raise SpikeError(f"import-pack {pack} failed: {result.stdout[-300:]} {result.stderr[-300:]}")
    IMPORTED_MARK.write_text("ok", encoding="utf-8")
    return DATA_ROOT


def read_pcm(path: Path) -> bytes:
    with wave.open(str(path)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (SAMPLE_RATE, 1, 2):
            raise SpikeError(f"{path.name}: expected 16 kHz mono 16-bit")
        return w.readframes(w.getnframes())


def silence_pcm(ms: int) -> bytes:
    return bytes(SAMPLE_RATE * ms // 1000 * 2)


def pcm_ms(pcm: bytes) -> int:
    return len(pcm) // 2 * 1000 // SAMPLE_RATE


def write_wav(path: Path, pcm: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm)
    return path


class Turn:
    """Một lượt nói trong hội thoại ghép: ngôn ngữ, tệp thật, khoảng [start_ms, end_ms] trên dòng thời gian của hội thoại."""

    def __init__(self, lang: str, file_key: str, start_ms: int, end_ms: int) -> None:
        self.lang, self.file_key, self.start_ms, self.end_ms = lang, file_key, start_ms, end_ms


def build_conversation(name: str, turn_files: list[tuple[str, str]], gap_ms: int) -> tuple[Path, list[Turn]]:
    """Ghép lặng đầu + các lượt (lang, tệp tương đối trong thư mục mô hình) cách nhau gap_ms lặng số 0 + lặng cuối. Trả (đường dẫn WAV, các lượt)."""
    _packs, models = models_dirs()
    cache: dict[str, bytes] = {}
    pcm = bytearray(silence_pcm(LEAD_SILENCE_MS))
    turns: list[Turn] = []
    for index, (lang, key) in enumerate(turn_files):
        data = cache.get(key) or cache.setdefault(key, read_pcm(models / key))
        start = pcm_ms(bytes(pcm))
        pcm += data
        turns.append(Turn(lang, key, start, pcm_ms(bytes(pcm))))
        if index + 1 < len(turn_files):
            pcm += silence_pcm(gap_ms)
    pcm += silence_pcm(TAIL_SILENCE_MS)
    return write_wav(AUDIO_DIR / f"{name}.wav", bytes(pcm)), turns


def alternating_turns(count: int, first_lang: str = "vi") -> list[tuple[str, str]]:
    """Hội thoại luân phiên vi/en, xoay vòng qua các tệp thật của mỗi ngôn ngữ."""
    turns, lang, used = [], first_lang, {"vi": 0, "en": 0}
    for _ in range(count):
        pool = AUDIO_POOL[lang]
        turns.append((lang, pool[used[lang] % len(pool)]))
        used[lang] += 1
        lang = OTHER[lang]
    return turns


def cleanup_work_dir() -> None:
    import shutil

    shutil.rmtree(WORK_DIR, ignore_errors=True)
