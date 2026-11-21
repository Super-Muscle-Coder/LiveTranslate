"""S-024b: run the model-confirmed-pause grid on the four dev sets (B-015 -v3 logs). Same data, scoring and word sources as S-024.
Run (survey venv, no pip install):
  scripts\\survey\\.venv\\Scripts\\python scripts\\punct_survey\\s024b_run.py --cache-dir <dir> [--langs vi en ru en-l2vi] [--workers 4]
Writes results/survey/s024b_sim_<lang>_<UTC stamp>.json (never overwrites). Numbers only; no verdict, no parameter chosen.
Reads only v5dev-*-v3 data (data_prep.assert_dev_only)."""
import argparse
import datetime
import json
import multiprocessing as mp
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT_DIR = HERE.parents[1] / "results" / "survey"
KS = (2, 3, 4)
THETAS = (0.5, 0.7, 0.9)
YMAXS = (2000, 3000, 5000)
N_FIXED = 60
SRCS = ("F", "S")


class CachedProb:
    def __init__(self, cache_path: Path):
        from s024b_model import HorizonProbRunner
        self.runner = HorizonProbRunner("horizon_small", threads=1)
        self.path = cache_path
        self.cache = pickle.loads(cache_path.read_bytes()) if cache_path.exists() else {}
        self.fresh = 0

    def __call__(self, words):
        hit = self.cache.get(words)
        if hit is None:
            m, p = self.runner.predict_marks_p(list(words))
            hit = (tuple(m), tuple(p))
            self.cache[words] = hit
            self.fresh += 1
        return hit

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(self.cache))
        tmp.replace(self.path)


def run_lang(args):
    lang, cache_dir, stamp = args
    import psutil
    from s024_data import load_set
    from s024_metrics import commits_to_preds, score_set
    from s024b_sim import CfgB, simulate_b
    t0 = time.perf_counter()
    data = load_set(lang)
    fn = CachedProb(Path(cache_dir) / f"s024b_cache_{lang}.pkl")
    out = {"lang": lang, "dataset_id": data["dataset_id"], "audio_ms": data["audio_ms"], "n_segments": len(data["segs"]),
           "n_clips": len(data["clips"]), "bg_cpu_pct_start": psutil.cpu_percent(interval=1.0), "configs": []}
    grid = [CfgB(k, th, ym, N_FIXED, s) for s in SRCS for k in KS for th in THETAS for ym in YMAXS]
    for i, cfg in enumerate(grid):
        res = simulate_b(data["segs"], cfg, fn)
        preds, outside = commits_to_preds(data["clips"], res["commits"])
        sc = score_set(data["clips"], preds)
        reasons = {}
        for _, _, r, _ in res["commits"]:
            reasons[r] = reasons.get(r, 0) + 1
        out["configs"].append({"K": cfg.K, "theta": cfg.theta, "Ymax": cfg.Ymax, "N": cfg.N, "src": cfg.src, "W": cfg.W,
                               "calls": res["calls"], "events": res["events"], "n_commits": len(res["commits"]),
                               "commit_reasons": reasons, "pauses": res["pauses"], "commits_outside_clips": outside, **sc})
        if i % 9 == 8:
            fn.save()
            print(f"[{lang}] {i + 1}/{len(grid)} cache={len(fn.cache)} fresh={fn.fresh} {time.perf_counter() - t0:.0f}s", flush=True)
    fn.save()
    out["model_windows_cached"] = len(fn.cache)
    out["wall_s"] = round(time.perf_counter() - t0, 1)
    out["bg_cpu_pct_end"] = psutil.cpu_percent(interval=1.0)
    path = OUT_DIR / f"s024b_sim_{lang}_{stamp}.json"
    assert not path.exists()
    path.write_text(json.dumps(out), encoding="utf-8")
    print("wrote", path, flush=True)
    return str(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", required=True)
    ap.add_argument("--langs", nargs="*", default=["vi", "en", "ru", "en-l2vi"])
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    Path(a.cache_dir).mkdir(parents=True, exist_ok=True)
    jobs = [(l, a.cache_dir, stamp) for l in a.langs]
    with mp.Pool(min(a.workers, len(jobs))) as pool:
        for _ in pool.imap_unordered(run_lang, jobs):
            pass
    print("STAMP", stamp)


if __name__ == "__main__":
    mp.freeze_support()
    main()
