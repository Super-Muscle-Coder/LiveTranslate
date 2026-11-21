"""S-024 extra (exploratory, beyond the planned grid, labeled as such): (a) how soon after the end of voiced audio of a VAD-closed segment
does the next segment's first word reach the ledger (source S: first stable word; source F: final); (b) Y beyond 1000 ms at K=4, N=60.
  scripts\survey\.venv\Scripts\python scripts\punct_survey\s024_extra.py <cache-dir>
Writes results/survey/s024_extra_<UTC stamp>.json (never overwrites). Numbers only."""
import datetime
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from s024_data import load_set  # noqa: E402
from s024_metrics import commits_to_preds, lat_summary, pct, score_set  # noqa: E402
from s024_run import CachedRunner, OUT_DIR  # noqa: E402
from s024_sim import Cfg, simulate  # noqa: E402

YS_EXTRA = (1500, 2000, 3000, 5000)


def next_word_delays(segs):
    """For every VAD-closed segment j followed by segment j+1 (non-empty words): delay of the first word of j+1 reaching the ledger."""
    s_delay, f_delay = [], []
    for a, b in zip(segs[:-1], segs[1:]):
        if not a["closed_by_vad"] or not b["words"]:
            continue
        ref = a["speech_end_stream"]
        first_stable = next((p["t"] for p in b["partials"] if p["words_stable"]), None)
        s_delay.append((min(x for x in (first_stable, b["t_final"]) if x is not None)) - ref)
        f_delay.append(b["t_final"] - ref)
    return s_delay, f_delay


def main():
    cache_dir = sys.argv[1]
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = {"next_word_delay_ms": {}, "y_extra": {}}
    for lang in ("vi", "en", "ru", "en-l2vi"):
        data = load_set(lang)
        sd, fd = next_word_delays(data["segs"])
        def q(xs):
            return {"n": len(xs), "min": round(min(xs)), "p5": round(pct(xs, .05)), "p10": round(pct(xs, .10)), "p50": round(pct(xs, .5)),
                    "frac_lt_1000": round(sum(1 for x in xs if x < 1000) / len(xs), 4)}
        out["next_word_delay_ms"][lang] = {"S_first_stable_or_final": q(sd), "F_final": q(fd)}
        fn = CachedRunner(Path(cache_dir) / f"s024_cache_{lang}.pkl")
        res = {}
        for src in ("F", "S"):
            for y in (1000,) + YS_EXTRA:
                r = simulate(data["segs"], Cfg(4, y, 60, src), fn)
                preds, _ = commits_to_preds(data["clips"], r["commits"])
                sc = score_set(data["clips"], preds)
                reasons = {}
                for _, _, rr, _ in r["commits"]:
                    reasons[rr] = reasons.get(rr, 0) + 1
                res[f"{src}_Y{y}"] = {"tally": sc["tally"]["1"], "lat_samples": sc["lat_samples"], "commit_reasons": reasons,
                                      "n_pred_sentences": sc["n_pred_sentences"], "n_ref_sentences": sc["n_ref_sentences"],
                                      "ref_sentences_split": sc["ref_sentences_split"], "calls": r["calls"]}
        fn.save()
        out["y_extra"][lang] = res
        print(lang, "done", flush=True)
    path = OUT_DIR / f"s024_extra_{stamp}.json"
    assert not path.exists()
    path.write_text(json.dumps(out), encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
