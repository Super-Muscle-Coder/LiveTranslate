"""S-025: compute the A2 gate numbers (G1..G11) from the B-019 flag-on logs and the B-015v3 flag-off logs.
Run: scripts\\survey\\.venv\\Scripts\\python scripts\\punct_survey\\s025_run.py
Writes results/survey/s025_raw_<stamp>.json (never overwrites). Thresholds: .plans/v5/lock_a2_v5.md (locked, copied below)."""
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s025_data as D  # noqa: E402
from punct_core import Tally  # noqa: E402
from s024_metrics import lat_summary, pct, score_set  # noqa: E402

OUT = D.ROOT / "results" / "survey"
POOL3 = ("vi", "en", "ru")          # pooled sets of G1 / G4 / G5 (as the S-024 pooled rows)
TOL = "1"                           # +-1 word, the S-022 / S-024 headline


def set_numbers(lang: str, flag: str, lookup) -> dict:
    s = D.load_set(lang, flag)
    preds = [list(c["engine"]) for c in s["clips"]]
    sc = score_set(s["clips"], preds)
    out = {"lang": lang, "flag": flag, "dataset_id": s["dataset_id"], "origin_resid_max_ms": round(s["origin_resid_max_ms"], 1),
           "origin_delta_vs_s024_ms": round(s["origin_ms"] - s["origin_s024_ms"], 1),
           "origin_s024_resid_max_ms": round(s["origin_s024_resid_max_ms"], 1),
           "n_sentences": len(s["sentences"]), "score": sc,
           "lat": {k: D_lat(sc["lat_samples"][k]) for k in ("lt450", "ge450")},
           "flicker": D.flicker(s["events"]), "flicker_partials_only": D.flicker(s["events"], append_final=False),
           "punct_ms": D.punct_applied_ms(s["events"])}
    if flag == "on":   # the boundary source difference (diagnostic for the "final_emitted instead of sentence_committed" mutant)
        alt = D.load_set(lang, flag, boundary_source="final_emitted")
        a = [[b for b, _ in c["engine"]] for c in s["clips"]]
        b = [[b for b, _ in c["engine"]] for c in alt["clips"]]
        out["boundaries_equal_final_emitted"] = a == b
        out["n_final_emitted"] = len(alt["sentences"])
    if lookup is not None:
        out["chrf"] = D.chrf_clips(s["clips"], lookup)
        out["chrf_shift1"] = D.chrf_clips(s["clips"], lookup, shift=1)
    out["_clips"] = s["clips"]
    return out


def D_lat(xs):
    return lat_summary(xs)


def pooled(rows: dict, langs, flag) -> dict:
    tal = Tally()
    lat = {"lt450": [], "ge450": []}
    for lg in langs:
        t = rows[(lg, flag)]["score"]["tally"][TOL]
        tal.add(t["tp"], t["n_pred"], t["n_ref"])
        for k in lat:
            lat[k] += rows[(lg, flag)]["score"]["lat_samples"][k]
    return {"f1": tal.as_dict(), "lat": {k: lat_summary(v) for k, v in lat.items()}}


def main():
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    PFX = os.environ.get("LT_S025_PREFIX", "s025")
    target = OUT / f"{PFX}_raw_{stamp}.json"
    assert not target.exists()
    rows = {}
    for lg in D.LANGS:
        lookup = D.flores_lookup(lg) if lg in D.FLORES_CODES else None
        for flag in ("off", "on"):
            rows[(lg, flag)] = set_numbers(lg, flag, lookup)
            print(lg, flag, rows[(lg, flag)]["score"]["tally"][TOL], flush=True)
    summary = {"stamp": stamp, "sets": {}, "pooled": {}}
    for (lg, flag), r in rows.items():
        r = dict(r)
        r.pop("_clips")
        pm = r.pop("punct_ms")
        if flag == "on":
            r["punct_applied"] = {"n": len(pm), "p50": pct(pm, 0.5), "p95": pct(pm, 0.95), "max": max(pm)}
        for key in ("chrf", "chrf_shift1"):
            if key in r:
                r[key] = {k: v for k, v in r[key].items() if k != "per_clip"} | {"per_clip": [round(x, 2) for x in r[key]["per_clip"]]}
        summary["sets"][f"{lg}|{flag}"] = r
    for flag in ("off", "on"):
        summary["pooled"][f"vi+en+ru|{flag}"] = pooled(rows, POOL3, flag)
        summary["pooled"][f"all4|{flag}"] = pooled(rows, D.LANGS, flag)
    # pooled punct_applied, flag on
    allp = [x for lg in D.LANGS for x in rows[(lg, "on")]["punct_ms"]]
    summary["pooled"]["punct_applied_on"] = {"n": len(allp), "p50": pct(allp, 0.5), "p95": pct(allp, 0.95), "max": max(allp)}
    # chrF pooled over the 3 FLORES sets (clip-level mean over all clips, and mean of set means)
    for flag in ("off", "on"):
        for key in ("chrf", "chrf_shift1"):
            per = [x for lg in POOL3 for x in rows[(lg, flag)][key]["per_clip"]]
            summary["pooled"][f"{key}_mean_all_clips|{flag}"] = {"n_clips": len(per), "mean": sum(per) / len(per)}
    # bench fragmented ratio (same definition as B-015) and RSS, copied
    idx = D.read_index()
    bench = {}
    for lg in D.LANGS:
        on = json.loads(Path(idx[lg]["flag_on_scores"]).read_text(encoding="utf-8"))
        off = json.loads(Path(idx[lg]["flag_off_scores"]).read_text(encoding="utf-8"))
        on, off = (on[0] if isinstance(on, list) else on), (off[0] if isinstance(off, list) else off)
        bench[lg] = {"fragmented_on": on["fragmented_ratio"], "fragmented_off": off["fragmented_ratio"],
                     "ws_peak_mb_on": idx[lg]["_summary"]["ws_peak_mb"], "commit_peak_mb_on": idx[lg]["_summary"]["commit_peak_mb"]}
    for lg in D.LANGS:   # bench RSS peak (one lane) from each run's resource_samples.jsonl, read only
        for flag in ("off", "on"):
            f = Path(idx[lg][f"flag_{flag}_run_dir"]) / "resource_samples.jsonl"
            peak = None
            if f.exists():
                peak = max((json.loads(x).get("rss_mb") or 0) for x in f.read_text(encoding="utf-8").splitlines() if x.strip())
            bench[lg][f"rss_peak_mb_{flag}"] = peak
    for flag in ("off", "on"):
        for key in ("flicker", "flicker_partials_only"):
            rem = sum(rows[(lg, flag)][key]["removed_words"] for lg in D.LANGS)
            fw = sum(rows[(lg, flag)][key]["final_words"] for lg in D.LANGS)
            summary["pooled"][f"{key}_all4|{flag}"] = {"removed_words": rem, "final_words": fw, "ratio": rem / fw}
    summary["bench_copied"] = bench
    target.write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
