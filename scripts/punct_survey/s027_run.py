"""S-027: score the A2 gate on the one-time test sets from the six B-020 runs (flag off / on; vi, en, ru), with the S-025/S-025b code.
Needs the explicit opt-in `LT_S025_ALLOW_TEST=1` (data_prep.assert_dev_only); without it every set is rejected.
  check: step 0b, logs only (no answer key is opened)           -> results/survey/s027_check_<stamp>.json
  score: step 1, aggregates only (no clip or sentence text)     -> results/survey/s027_raw_<stamp>.json
Run: scripts\survey\.venv\Scripts\python scripts\punct_survey\s027_run.py check|score
Never overwrites a file. No test-set text is printed or written."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s025_data as D  # noqa: E402
import s025_run as R  # noqa: E402
from s025b_extra import v2_count  # noqa: E402
from s024_metrics import pct  # noqa: E402

B020 = D.ROOT / "results" / "bench" / "b020_log_index.json"
LANGS3 = ("vi", "en", "ru")
N_CLIPS = 40
OUT = D.ROOT / "results" / "survey"


def build_index(b020: dict) -> dict:
    """S-025 index shape from the B-020 index: {lang: {flag_<f>_log, flag_<f>_runs_json, flag_<f>_run_dir}}."""
    idx = {}
    for lg in LANGS3:
        idx[lg] = {}
        for f in ("off", "on"):
            p = b020[f"{lg}_{f}"]["paths"]
            idx[lg][f"flag_{f}_log"] = p["log_events"]
            idx[lg][f"flag_{f}_runs_json"] = p["runs_json"]
            idx[lg][f"flag_{f}_run_dir"] = p["run_dir"]
    return idx


def check_run(key: str, entry: dict) -> dict:
    """Step 0b for one run: reads the runs json (metadata) and the engine log (event names only)."""
    runs = json.loads(Path(entry["paths"]["runs_json"]).read_text(encoding="utf-8"))[0]
    sess = runs["session"]
    events = D.read_events(entry["paths"]["log_events"])
    forced, v2 = v2_count(events)
    res = {"run": key, "ended_reason": sess["ended_reason"], "error_code": sess["error_code"], "chunks_dropped": sess["chunks_dropped"],
           "n_clips": len(runs["clip_offsets"]), "source_ended_event": any(e["event"] == "source_ended" for e in events),
           "forced_cut_n": forced, "pause_within_200ms_stream": v2}
    res["clean"] = (res["ended_reason"] == "source_ended" and res["error_code"] is None and res["chunks_dropped"] == 0
                    and res["n_clips"] == N_CLIPS and res["source_ended_event"])
    return res


def run_check(b020: dict) -> dict:
    rows = [check_run(k, v) for k, v in b020.items()]
    en_on = next(r for r in rows if r["run"] == "en_on")
    return {"runs": rows, "all_clean": all(r["clean"] for r in rows), "en_on_has_v2_commit": en_on["pause_within_200ms_stream"] >= 1,
            "ok": all(r["clean"] for r in rows) and en_on["pause_within_200ms_stream"] >= 1}


def write_new(path: Path, obj) -> None:
    assert not path.exists(), f"refusing to overwrite {path}"
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def run_score(b020: dict) -> Path:
    D.read_index = lambda: build_index(b020)          # the test runs are indexed by B-020, not by B-019
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    target = OUT / f"s027_raw_{stamp}.json"
    assert not target.exists()
    rows = {}
    for lg in LANGS3:
        lookup = D.flores_lookup(lg)
        for flag in ("off", "on"):
            rows[(lg, flag)] = R.set_numbers(lg, flag, lookup)
            print(lg, flag, "scored", flush=True)
    summary = {"stamp": stamp, "sets": {}, "pooled": {}}
    for (lg, flag), r in rows.items():
        r = dict(r)
        r.pop("_clips")
        pm = r.pop("punct_ms")
        if flag == "on":
            r["punct_applied"] = {"n": len(pm), "p50": pct(pm, 0.5), "p95": pct(pm, 0.95), "max": max(pm)}
        for key in ("chrf", "chrf_shift1"):
            r[key] = {k: v for k, v in r[key].items() if k != "per_clip"} | {"per_clip": [round(x, 2) for x in r[key]["per_clip"]]}
        summary["sets"][f"{lg}|{flag}"] = r
    for flag in ("off", "on"):
        summary["pooled"][f"vi+en+ru|{flag}"] = R.pooled(rows, LANGS3, flag)
        for key in ("chrf", "chrf_shift1"):
            per = [x for lg in LANGS3 for x in rows[(lg, flag)][key]["per_clip"]]
            summary["pooled"][f"{key}_mean_all_clips|{flag}"] = {"n_clips": len(per), "mean": sum(per) / len(per)}
        rem = sum(rows[(lg, flag)]["flicker"]["removed_words"] for lg in LANGS3)
        fw = sum(rows[(lg, flag)]["flicker"]["final_words"] for lg in LANGS3)
        summary["pooled"][f"flicker|{flag}"] = {"removed_words": rem, "final_words": fw, "ratio": rem / fw}
    allp = [x for lg in LANGS3 for x in rows[(lg, "on")]["punct_ms"]]
    summary["pooled"]["punct_applied_on"] = {"n": len(allp), "p50": pct(allp, 0.5), "p95": pct(allp, 0.95), "max": max(allp)}
    write_new(target, summary)
    print("wrote", target)
    return target


def main():
    mode = sys.argv[1]
    b020 = json.loads(B020.read_text(encoding="utf-8"))
    if mode == "check":
        res = run_check(b020)
        p = OUT / f"s027_check_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
        write_new(p, res)
        for r in res["runs"]:
            print({k: v for k, v in r.items()})
        print("ok:", res["ok"], "wrote", p)
        sys.exit(0 if res["ok"] else 3)
    elif mode == "score":
        run_score(b020)
    else:
        sys.exit("usage: s027_run.py check|score")


if __name__ == "__main__":
    main()
