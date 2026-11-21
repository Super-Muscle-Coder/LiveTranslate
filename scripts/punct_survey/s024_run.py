"""S-024 steps 1-3: run the live-segmentation simulation grid on the four dev sets (B-015 -v3 logs), plus the engine baseline and the
offline ceiling, with the SAME scoring. One process per dev set; model results are cached on disk (deterministic).

Run (survey venv, no pip install):
  scripts\survey\.venv\Scripts\python scripts\punct_survey\s024_run.py --cache-dir <dir> [--langs vi en ru en-l2vi] [--workers 3]
Writes results/survey/s024_sim_<lang>_<UTC stamp>.json (never overwrites). Numbers only, no verdict, no K chosen.
Reads only v5dev-*-v3 data (data_prep.assert_dev_only)."""
import argparse
import datetime
import itertools
import json
import multiprocessing as mp
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT_DIR = HERE.parents[1] / "results" / "survey"
KS = (2, 3, 4, 6)
YS = (450, 700, 1000)
NS = (40, 60, 80)
SRCS = ("F", "S")
SENS_YREF = {"K": 4, "N": 60}      # sensitivity: silence counted from the speech_end LOG EVENT instead of the end of voiced audio


class CachedRunner:
    def __init__(self, cache_path: Path):
        from models import HorizonRunner
        self.runner = HorizonRunner("horizon_small", threads=1)
        self.path = cache_path
        self.cache = pickle.loads(cache_path.read_bytes()) if cache_path.exists() else {}
        self.fresh = 0
        self.model_calls = 0

    def __call__(self, words):
        hit = self.cache.get(words)
        if hit is None:
            hit = tuple(self.runner.predict_marks(list(words)))
            self.cache[words] = hit
            self.fresh += 1
        return hit

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(self.cache))
        tmp.replace(self.path)


def offline_preds(clips, fn):
    from punct_core import merge_windows, split_at_marks, windows
    preds = []
    for c in clips:
        w = c["words"]
        if not w:
            preds.append([])
            continue
        wins = windows(len(w))
        marks = merge_windows(len(w), wins, [list(fn(tuple(w[s:e]))) for s, e in wins])
        preds.append([(b, None) for b in split_at_marks(marks)])
    return preds


def run_lang(args):
    lang, cache_dir, stamp = args
    import psutil
    from s024_data import load_set
    from s024_metrics import commits_to_preds, engine_preds, score_set
    from s024_sim import Cfg, simulate
    t_start = time.perf_counter()
    data = load_set(lang)
    fn = CachedRunner(Path(cache_dir) / f"s024_cache_{lang}.pkl")
    bg0 = psutil.cpu_percent(interval=1.0)
    out = {"lang": lang, "dataset_id": data["dataset_id"], "origin_ms": data["origin_ms"],
           "origin_resid_max_ms": data["origin_resid_max_ms"], "audio_ms": data["audio_ms"],
           "n_segments": len(data["segs"]), "n_partials": data["n_partials"],
           "n_words": sum(c["n"] for c in data["clips"]), "n_clips": len(data["clips"]),
           "bg_cpu_pct_start": bg0, "configs": []}
    out["baseline_engine"] = score_set(data["clips"], engine_preds(data["clips"]))
    out["offline_ceiling"] = score_set(data["clips"], offline_preds(data["clips"], fn))
    fn.save()
    grid = [Cfg(k, y, n, s) for s in SRCS for k in KS for y in YS for n in NS]
    grid += [Cfg(SENS_YREF["K"], y, SENS_YREF["N"], s, yref="event") for s in SRCS for y in YS]
    for i, cfg in enumerate(grid):
        res = simulate(data["segs"], cfg, fn)
        preds, outside = commits_to_preds(data["clips"], res["commits"])
        sc = score_set(data["clips"], preds)
        reasons = {}
        for _, _, r, _ in res["commits"]:
            reasons[r] = reasons.get(r, 0) + 1
        out["configs"].append({"K": cfg.K, "Y": cfg.Y, "N": cfg.N, "src": cfg.src, "W": cfg.W, "yref": cfg.yref,
                               "calls": res["calls"], "events": res["events"], "n_commits": len(res["commits"]),
                               "commit_reasons": reasons, "commits_outside_clips": outside, **sc})
        if i % 12 == 11:
            fn.save()
            print(f"[{lang}] {i + 1}/{len(grid)} cache={len(fn.cache)} fresh={fn.fresh} {time.perf_counter() - t_start:.0f}s", flush=True)
    fn.save()
    out["model_windows_cached"] = len(fn.cache)
    out["model_windows_fresh_this_run"] = fn.fresh
    out["wall_s"] = round(time.perf_counter() - t_start, 1)
    out["bg_cpu_pct_end"] = psutil.cpu_percent(interval=1.0)
    path = OUT_DIR / f"s024_sim_{lang}_{stamp}.json"
    assert not path.exists()
    path.write_text(json.dumps(out), encoding="utf-8")
    print("wrote", path, flush=True)
    return str(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", required=True)
    ap.add_argument("--langs", nargs="*", default=["vi", "en", "ru", "en-l2vi"])
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    Path(a.cache_dir).mkdir(parents=True, exist_ok=True)
    jobs = [(l, a.cache_dir, stamp) for l in a.langs]
    with mp.Pool(min(a.workers, len(jobs))) as pool:
        for p in pool.imap_unordered(run_lang, jobs):
            pass


if __name__ == "__main__":
    mp.freeze_support()
    main()
