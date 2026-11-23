"""S-026: run the variant grid (V1..V5 and all their combinations) on the four dev sets (B-015v3 logs, flag off, source S) and write the
raw numbers. Same data, boundary scorer and stream clock as S-024 / S-024b / S-025.
Run (survey venv, no pip install):
  scripts\\survey\\.venv\\Scripts\\python scripts\\punct_survey\\s026_run.py --cache-dir <dir> [--langs vi en ru en-l2vi] [--workers 4]
Writes results/survey/s026_raw_<lang>_<UTC stamp>.json (never overwrites). Numbers only; nothing is chosen here.
Reads only v5dev-*-v3 data (assert_dev_only)."""
import argparse
import datetime
import itertools
import json
import math
import multiprocessing as mp
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT_DIR = HERE.parents[1] / "results" / "survey"
KS = (2, 1)               # 2 = locked, 1 = V3
MS = (0, 3, 4)            # 0 = off, 3 / 4 = V4
NS = (60, 30, 40)         # 60 = locked, 30 / 40 = V5
V2S = (False, True)
V1S = (False, True)
LOCKED = dict(K=2, theta=0.7, Ymax=3000, N=60, W=64, M=0, v1=False, v2=False)


def grid():
    from s026_sim import CfgC
    return [CfgC(K=k, M=m, N=n, v2=v2, v1=v1) for v1, v2, k, m, n in itertools.product(V1S, V2S, KS, MS, NS)]


class CachedFull:
    def __init__(self, cache_path: Path):
        from s026_model import HorizonFullRunner
        self.runner = HorizonFullRunner("horizon_small", threads=1)
        self.path = cache_path
        self.cache = pickle.loads(cache_path.read_bytes()) if cache_path.exists() else {}
        self.fresh = 0

    def __call__(self, words):
        hit = self.cache.get(words)
        if hit is None:
            hit = self.runner.predict_full(list(words))
            self.cache[words] = hit
            self.fresh += 1
        return hit

    def save(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(self.cache))
        tmp.replace(self.path)


def nearest_rank(xs, p):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[max(0, math.ceil(p * len(xs)) - 1)]


def metrics_of(data: dict, cfg, res: dict) -> dict:
    """Everything one (set, config) cell reports."""
    from s024_metrics import commits_to_preds, score_set
    from s026_data import LONG_WORDS, time_fragmented
    from s026_sim import flicker_of, mark_jumps
    preds, outside = commits_to_preds(data["clips"], res["commits"])
    sc = score_set(data["clips"], preds)
    sents = res["sentences"]
    frag_t, scored_t = time_fragmented([s.end_ms for s in sents], data)
    words = [s.n_words for s in sents]
    reasons = {}
    for _, _, r, _ in res["commits"]:
        reasons[r] = reasons.get(r, 0) + 1
    return {"tally": sc["tally"], "lat_samples": sc["lat_samples"], "ref_sentences_split": sc["ref_sentences_split"],
            "n_ref_sentences": sc["n_ref_sentences"], "n_pred_sentences": sc["n_pred_sentences"],
            "frag_time": frag_t, "frag_time_scored": scored_t,
            "flicker_bench": flicker_of(sents, "bench"), "flicker_norm": flicker_of(sents, "norm"),
            "flicker_bench_partials": flicker_of(sents, "bench", append_final=False),
            "flicker_norm_partials": flicker_of(sents, "norm", append_final=False),
            "jumps": mark_jumps(sents),
            "n_sentences": len(sents), "over30": sum(1 for w in words if w > LONG_WORDS), "words_p50": nearest_rank(words, 0.5),
            "words_p99": nearest_rank(words, 0.99), "words_max": max(words) if words else 0,
            "calls": res["calls"], "events": res["events"], "calls_per_s": res["calls"] / (data["audio_ms"] / 1000.0),
            "commit_reasons": reasons, "pauses": res["pauses"], "forced": res["forced"], "commits_outside_clips": outside}


def run_lang(args):
    lang, cache_dir, stamp = args
    from s026_data import load_set26
    from s026_sim import simulate_c
    t0 = time.perf_counter()
    data = load_set26(lang)
    fn = CachedFull(Path(cache_dir) / f"s026_cache_{lang}.pkl")
    cfgs = grid()
    out = {"lang": lang, "dataset_id": data["dataset_id"], "audio_ms": data["audio_ms"], "n_segments": len(data["segs"]),
           "n_clips": len(data["clips"]), "n_forced_segments": data["n_forced_segments"], "n_forced_not_vad": data["n_forced_not_vad"],
           "configs": []}
    for i, cfg in enumerate(cfgs):
        res = simulate_c(data["segs"], cfg, fn)
        cell = {"cfg": {"K": cfg.K, "theta": cfg.theta, "Ymax": cfg.Ymax, "N": cfg.N, "W": cfg.W, "M": cfg.M, "v1": cfg.v1, "v2": cfg.v2},
                "label": cfg.label(), **metrics_of(data, cfg, res)}
        out["configs"].append(cell)
        if i % 12 == 11:
            fn.save()
            print(f"[{lang}] {i + 1}/{len(cfgs)} cache={len(fn.cache)} fresh={fn.fresh} {time.perf_counter() - t0:.0f}s", flush=True)
    fn.save()
    out["model_windows_cached"] = len(fn.cache)
    out["wall_s"] = round(time.perf_counter() - t0, 1)
    path = OUT_DIR / f"s026_raw_{lang}_{stamp}.json"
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
    jobs = [(lg, a.cache_dir, stamp) for lg in a.langs]
    with mp.Pool(min(a.workers, len(jobs))) as pool:
        for _ in pool.imap_unordered(run_lang, jobs):
            pass
    print("STAMP", stamp)


if __name__ == "__main__":
    mp.freeze_support()
    main()
