"""S-029: score the German safety lock (D1-D5, .plans/v5/lock_de_v5.md incl. the 26/11 addendum) from the B-022 (de->vi) and B-022b (de->en) logs
with the S-025/S-025b code. Set `v5chk-de-longform-v3` (answer key and FLORES targets read from the set folder; the set is not a one-time set).
  D1, D2, D4, D3 de->vi: B-022; D3 de->en: B-022b; D5: all four runs. B-022b D1/D2/D4 are reference only.
Run (once, after the pytest runs): scripts\survey\.venv\Scripts\python scripts\punct_survey\s029_run.py
Writes results/survey/s029_raw_<stamp>.json (never overwrites)."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s025_data as D  # noqa: E402
from s024_metrics import lat_summary, pct, score_set  # noqa: E402
from s025b_extra import v2_count  # noqa: E402

BENCH = D.ROOT / "results" / "bench"
OUT = D.ROOT / "results" / "survey"
SET_DIR = D.DATA / "v5chk-de-longform-v3"
RUNS = {"vi": ("b022", "de_vi"), "en": ("b022b", "de_en")}      # target language -> (bench session, index key)


def build_index() -> dict:
    idx = {}
    for tgt, (sess, key) in RUNS.items():
        b = json.loads((BENCH / f"{sess}_log_index.json").read_text(encoding="utf-8"))
        idx[key] = {}
        for f in ("off", "on"):
            idx[key][f"flag_{f}_log"] = b[f]["log"]
            idx[key][f"flag_{f}_runs_json"] = b[f]["runs"]
    return idx


def read_flores_targets() -> dict:
    t = json.loads((SET_DIR / "flores_targets.json").read_text(encoding="utf-8"))
    assert t["matched"] == t["total"]
    return t["clips"]


def clip_ref_text(clip: dict, targets: dict, lang: str) -> str:
    """Concatenated FLORES target sentences of the clip's source utterances, in order (utterance index -> target)."""
    by_idx = {u["index"]: u[{"en": "en", "vi": "vi"}[lang]] for u in targets[clip["clip_id"]]}
    return " ".join(by_idx[u["index"]] for u in clip["utterances"])


def chrf(clips: list[dict], targets: dict, lang: str) -> dict:
    from sacrebleu.metrics import CHRF
    m = CHRF(word_order=2)
    per = [m.sentence_score(D.clip_hypothesis(c), [clip_ref_text(c, targets, lang)]).score for c in clips]
    return {"mean": sum(per) / len(per), "n_clips": len(per), "per_clip": [round(x, 2) for x in per]}


def tech(entry_runs: str, events: list[dict], flag: str) -> dict:
    sess = json.loads(Path(entry_runs).read_text(encoding="utf-8"))[0]["session"]
    packs = [e["detail"] for e in events if e["event"] == "pack_loaded"]
    return {"ended_reason": sess["ended_reason"], "error_code": sess["error_code"], "chunks_dropped": sess["chunks_dropped"],
            "source_ended_event": any(e["event"] == "source_ended" for e in events),
            "punct_pack_loaded": [p for p in packs if p.startswith("punct")], "punct_applied_n": sum(e["event"] == "punct_applied" for e in events)}


def one(key: str, flag: str, lang: str, targets: dict) -> dict:
    s = D.load_set(key, flag)
    sc = score_set(s["clips"], [list(c["engine"]) for c in s["clips"]])
    forced, v2 = v2_count(s["events"])
    sents = [x for x in s["sentences"] if x["words"]]
    pm = D.punct_applied_ms(s["events"])
    r = {"key": key, "flag": flag, "dataset_id": s["dataset_id"], "n_clips": len(s["clips"]), "n_sentences": len(s["sentences"]),
         "f1": sc["tally"]["1"], "lat": {k: lat_summary(sc["lat_samples"][k]) for k in ("lt450", "ge450")},
         "ref_sentences_split": sc["ref_sentences_split"], "flicker": D.flicker(s["events"]),
         "over30_words": sum(len(x["words"]) > 30 for x in sents), "n_sentences_nonempty": len(sents),
         "forced_cut_n": forced, "v2_commits": v2, "chrf": chrf(s["clips"], targets, lang),
         "tech": tech(D.read_index()[key][f"flag_{flag}_runs_json"], s["events"], flag),
         "origin_resid_max_ms": round(s["origin_resid_max_ms"], 1)}
    if pm:
        r["punct_applied"] = {"n": len(pm), "p50": pct(pm, 0.5), "p95": pct(pm, 0.95), "max": max(pm)}
    return r


def main():
    D.read_index = build_index
    targets = read_flores_targets()
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    target = OUT / f"s029_raw_{stamp}.json"
    assert not target.exists()
    res = {"stamp": stamp, "runs": {}, "bench_fragmented": {}}
    for lang, (sess, key) in RUNS.items():
        for flag in ("off", "on"):
            res["runs"][f"{key}|{flag}"] = one(key, flag, lang, targets)
            print(key, flag, "scored", flush=True)
    for flag in ("off", "on"):
        sc = json.loads((BENCH / f"b022_scores_de_{flag}.json").read_text(encoding="utf-8"))[0]
        res["bench_fragmented"][flag] = {"fragmented_ratio": sc["fragmented_ratio"], "segments_scored": sc["segments_scored"],
                                         "over_long_words_ratio": sc["segment_length"]["over_long_words_ratio"]}
    assert not target.exists()
    target.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
