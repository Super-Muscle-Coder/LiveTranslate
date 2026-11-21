"""S-022: P5 (latency of one 64-word window, p95), P6 (extra RAM on load), P7 (zip size) for one candidate.

Run (machine quiet!):  scripts\\survey\\.venv\\Scripts\\python scripts\\punct_survey\\eval_perf.py <runner>
Child mode for P6 (separate process so the baseline RSS is clean):  ... eval_perf.py --ram <runner>
Writes results/survey/s022_perf_<runner>_<UTC stamp>.json (never overwrites). Numbers only, no verdict.
P5: 3 repeats of the same N windows, the first repeat dropped, p95 over the remaining; ORT intra_op_num_threads = 1;
background CPU sampled before and after (psutil, 5 x 1 s) and recorded; the run waits up to QUIET_WAIT_MAX_S for < QUIET_CPU_LIMIT_PCT."""
import datetime
import gc
import json
import os
import random
import statistics
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT_DIR = ROOT / "results" / "survey"
WINDOW_WORDS = 64
N_WINDOWS = 30            # windows measured per repeat (10 per language, drawn with a fixed seed)
REPEATS = 3
DISCARD_FIRST = 1
SEED = 20261121
QUIET_CPU_LIMIT_PCT = 15.0
QUIET_WAIT_MAX_S = 120
BG_SAMPLES = 5
ZIP_LEVEL = 6


def bg_cpu() -> list[float]:
    return [psutil.cpu_percent(interval=1.0) for _ in range(BG_SAMPLES)]


def wait_quiet() -> list[float]:
    t0 = time.monotonic()
    while True:
        s = bg_cpu()
        if statistics.mean(s) < QUIET_CPU_LIMIT_PCT or time.monotonic() - t0 > QUIET_WAIT_MAX_S:
            return s


def pick_windows(langs: list[str]) -> list[tuple[str, list[str]]]:
    from data_prep import build_clips
    rng = random.Random(SEED)
    out = []
    per_lang = max(N_WINDOWS // max(len(langs), 1), 1)
    for lang in langs:
        words = [w for c in build_clips(lang) for w in c["asr_words"]]
        starts = sorted(rng.sample(range(0, len(words) - WINDOW_WORDS), per_lang))
        out += [(lang, words[s:s + WINDOW_WORDS]) for s in starts]
    return out


def p95(xs: list[float]) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(0.95 * (len(xs) - 1))))]


def ram_child(name: str) -> None:
    from runners import make_runner
    proc = psutil.Process(os.getpid())
    import onnxruntime  # noqa: F401  (imported before the baseline so only the model counts)
    import tokenizers  # noqa: F401
    gc.collect()
    base = proc.memory_info().rss
    runner = make_runner(name)
    after_load = proc.memory_info().rss
    runner.predict_marks(["das"] * WINDOW_WORDS)
    after_run = proc.memory_info().rss
    peak = getattr(proc.memory_info(), "peak_wset", after_run)
    print(json.dumps({"rss_baseline_mb": base / 2**20, "rss_after_load_mb": after_load / 2**20,
                      "rss_after_first_run_mb": after_run / 2**20, "peak_wset_mb": peak / 2**20,
                      "extra_after_load_mb": (after_load - base) / 2**20, "extra_after_run_mb": (after_run - base) / 2**20}))


def main() -> None:
    if sys.argv[1] == "--ram":
        ram_child(sys.argv[2])
        return
    name = sys.argv[1]
    from runners import REGISTRY, make_runner, ship_files
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    runner = make_runner(name)
    langs = [l for l in ("vi", "en", "ru") if runner.supports(l)]
    wins = pick_windows(langs)
    bg_before = wait_quiet()
    lat = {l: [] for l in langs}
    for rep in range(REPEATS):
        for lang, w in wins:
            t0 = time.perf_counter()
            runner.predict_marks(w)
            dt = (time.perf_counter() - t0) * 1000
            if rep >= DISCARD_FIRST:
                lat[lang].append(dt)
    bg_after = bg_cpu()
    allv = [x for v in lat.values() for x in v]
    ram = json.loads(subprocess.run([sys.executable, str(HERE / "eval_perf.py"), "--ram", name], capture_output=True, text=True,
                                    check=True).stdout.strip().splitlines()[-1])
    files = ship_files(name)
    zpath = HERE / f"_zip_{name}.tmp"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=ZIP_LEVEL) as z:
        for f in files:
            z.write(f, f.name)
    zsize = zpath.stat().st_size
    zpath.unlink()
    payload = {"runner": name, "languages_measured": langs, "threads": 1, "window_words": WINDOW_WORDS,
               "n_windows": len(wins), "repeats": REPEATS, "discarded_first_repeats": DISCARD_FIRST,
               "latency_ms": {"p50": round(statistics.median(allv), 1), "p95": round(p95(allv), 1), "max": round(max(allv), 1),
                              "mean": round(statistics.mean(allv), 1), "n": len(allv),
                              "by_lang_p95": {l: round(p95(v), 1) for l, v in lat.items()}},
               "bg_cpu_pct_before": bg_before, "bg_cpu_pct_after": bg_after, "ram": ram,
               "zip_bytes": zsize, "zip_mb": round(zsize / 2**20, 1),
               "files": [{"name": f.name, "bytes": f.stat().st_size} for f in files],
               "env": {"cpu": "i5-12450HX", "logical_cpus": psutil.cpu_count(), "physical_cpus": psutil.cpu_count(logical=False),
                       "total_ram_gb": round(psutil.virtual_memory().total / 2**30, 1), "python": sys.version.split()[0]}}
    import onnxruntime
    payload["env"]["onnxruntime"] = onnxruntime.__version__
    path = OUT_DIR / f"s022_perf_{name}_{stamp}.json"
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
