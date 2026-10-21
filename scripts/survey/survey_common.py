"""Shared helpers for S-001 measurement scripts. Must stay torch-free."""
import datetime
import json
import statistics
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path

import numpy as np
import psutil
import soundfile as sf

sys.path.insert(0, str(Path(__file__).parent))
from cpu_topology import derive_sets, read_topology  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "survey"
MODELS = Path(r"E:\LiveTranslate_models")
SR = 16000
SILENCE_GAP_S = 0.3
BASELINE_LIMIT_PCT = 15.0
BASELINE_WAIT_S = 10
BASELINE_MAX_WAIT_S = 120
COOLDOWN_S = 30
COOLDOWN_BIG_S = 60
AV_NAMES = {"aswengsrv.exe", "avgsvc.exe", "rsenginesvc.exe", "avgui.exe", "wsc_proxy.exe"}
SETS, TOPO_VERIFIED = derive_sets(read_topology())


def apply_affinity(set_name):
    cpus = SETS[set_name]
    psutil.Process().cpu_affinity(cpus)
    return cpus


def baseline_cpu():
    """Mean system CPU% over 10 s; retry every 10 s up to 120 s while > 15%."""
    waited = 0
    while True:
        samples = [psutil.cpu_percent(interval=1) for _ in range(10)]
        mean = sum(samples) / len(samples)
        if mean <= BASELINE_LIMIT_PCT or waited >= BASELINE_MAX_WAIT_S:
            return round(mean, 2), mean > BASELINE_LIMIT_PCT
        time.sleep(BASELINE_WAIT_S)
        waited += BASELINE_WAIT_S + 10


def av_processes():
    return sorted({p.info["name"] for p in psutil.process_iter(["name"])
                   if (p.info["name"] or "").lower() in AV_NAMES})


def peak_rss_mb():
    mi = psutil.Process().memory_info()
    return round(getattr(mi, "peak_wset", mi.rss) / 2**20, 1)


def rss_mb():
    return round(psutil.Process().memory_info().rss / 2**20, 1)


def stats(xs):
    xs = sorted(xs)
    if not xs:
        return {}
    p95 = xs[min(len(xs) - 1, int(np.ceil(0.95 * len(xs))) - 1)]
    return {"median": statistics.median(xs), "p95": p95, "min": xs[0], "max": xs[-1], "n": len(xs)}


def common_fields(set_name, cpus, threads, baseline, noisy):
    plugged = psutil.sensors_battery()
    return {
        "session": "S-001",
        "recorded_at": datetime.datetime.now().astimezone().isoformat(),
        "torch_imported": "torch" in sys.modules,
        "core_limit_simulated": set_name != "full",
        "affinity_set": set_name,
        "affinity_cpus": cpus,
        "num_threads": threads,
        "baseline_cpu_pct": baseline,
        "noisy_baseline": noisy,
        "power_plugged": None if plugged is None else plugged.power_plugged,
        "sherpa_onnx": _v("sherpa-onnx"), "ctranslate2": _v("ctranslate2"),
        "cpu": "Intel Core i5-12450HX (4P+4E hybrid)", "ram_gb": round(psutil.virtual_memory().total / 2**30, 1),
        "topology_verified": TOPO_VERIFIED,
    }


def _v(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def load_wavs(wav_paths):
    out = []
    for p in wav_paths:
        a, sr = sf.read(p, dtype="float32")
        if a.ndim > 1:
            a = a.mean(axis=1)
        assert sr == SR, (p, sr)
        out.append(a)
    return out


def build_clip(wavs, seconds):
    """Cyclic concatenation of vendor wavs with 0.3 s true silence between, cut to `seconds`.
    Returns (clip, loop_count) where loop_count = number of passes over the wav set used (float)."""
    gap = np.zeros(int(SILENCE_GAP_S * SR), dtype=np.float32)
    cycle = np.concatenate([np.concatenate([w, gap]) for w in wavs])
    n = int(seconds * SR)
    reps = int(np.ceil(n / len(cycle)))
    clip = np.tile(cycle, reps)[:n]
    return clip, round(n / len(cycle), 3)


def run_child(args, timeout=3600):
    """Run `python script args` in a fresh process; returns parsed last stdout JSON line."""
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"child failed rc={r.returncode}: {r.stderr[-800:]}")
    for line in reversed(r.stdout.strip().splitlines()):
        if line.startswith("{") or line.startswith("["):
            return json.loads(line)
    raise RuntimeError("no JSON from child: " + r.stdout[-400:])


def append_jsonl(path, rows):
    with open(path, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
