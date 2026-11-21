"""S-022: quality measures P1-P4 (+ P9 on FLEURS de) for one candidate, plus the engine baseline.

Run:  scripts\\survey\\.venv\\Scripts\\python scripts\\punct_survey\\eval_quality.py <runner> [<runner> ...]
Writes results/survey/s022_quality_<runner>_<UTC stamp>.json (never overwrites). Numbers only, no verdict.
Input text is the engine's finalised text (B-015 -v3, 4 dev sets), per clip: words concatenated, punctuation and case removed;
the model sees sliding windows of 64 words (step 32); per-word marks of overlapping windows are merged by punt_core.merge_windows
(the word takes its mark from the window where it is most central). Sentences = split at . ? ! . Reference boundaries and marks
are mapped to the ASR word sequence by word alignment; match tolerance +-1 word (also +-0 and +-2 reported)."""
import datetime
import json
import os
import random
import sys
import time
from pathlib import Path

from data_prep import build_clips
from punct_core import (ALT_TOLS_WORDS, BOUNDARY_TOL_WORDS, GAP_BUCKET_MS, Tally, align, cut_after, mark_positions,
                        merge_windows, norm_words, ref_tokens, score_boundaries, score_bucket, split_at_marks, windows)

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results" / "survey"
LANGS = ("vi", "en", "ru", "en-l2vi")
FORCE_ALL_LANGS = os.environ.get("S022_FORCE_ALL_LANGS") == "1"   # informational run on languages outside the model card
POOL = ("vi", "en", "ru")             # P1 pooled languages
P2_LANGS = ("en-l2vi", "en", "ru")
P3_LANGS = ("vi", "en", "ru")
P4_LANGS = ("vi", "ru")
TOLS = (BOUNDARY_TOL_WORDS,) + tuple(ALT_TOLS_WORDS)
FLEURS_DE = Path(r"E:\LiveTranslateData\public\fleurs_de\data\de_de\test.tsv")
DE_SENTENCES = 50
DE_PARAGRAPH_SENTENCES = 5
DE_SEED = 20261120


def predict_clip(runner, words: list[str]) -> list[str]:
    wins = windows(len(words))
    per = [runner.predict_marks(words[s:e]) for s, e in wins]
    return merge_windows(len(words), wins, per)


def evaluate_lang(runner, lang: str, clips: list[dict]) -> dict:
    tallies = {tol: {"boundary": Tally(), "dot": Tally(), "comma": Tally(),
                     "bucket": {g: Tally() for g in GAP_BUCKET_MS}, "bucket_all": Tally()} for tol in TOLS}
    n_words = 0
    n_pred_sent = 0
    for c in clips:
        words = c["asr_words"]
        if not words:
            continue
        marks = predict_clip(runner, words)
        pred_cuts = split_at_marks(marks)
        n_words += len(words)
        n_pred_sent += len(pred_cuts) + 1
        for tol in TOLS:
            t = tallies[tol]
            t["boundary"].add(*score_boundaries(pred_cuts, c["ref_cuts"], tol))
            if c["has_ref_punct"]:
                t["dot"].add(*score_boundaries(mark_positions(marks, "."), c["ref_marks"]["."], tol))
                t["comma"].add(*score_boundaries(mark_positions(marks, ","), c["ref_marks"][","], tol))
            allb = []
            for g in GAP_BUCKET_MS:
                ref_b = [b for b in c["ref_cuts"] if c["gap_of_cut"].get(b) == g]
                r = score_bucket(pred_cuts, c["ref_cuts"], ref_b, tol)
                t["bucket"][g].add(*r)
                t["bucket_all"].add(*r)
    return {"n_words": n_words, "n_pred_sentences": n_pred_sent,
            "by_tol": {str(tol): {"boundary": t["boundary"].as_dict(), "dot": t["dot"].as_dict(), "comma": t["comma"].as_dict(),
                                  "bucket_150_350": t["bucket_all"].as_dict(),
                                  "bucket_by_gap": {str(g): t["bucket"][g].as_dict() for g in GAP_BUCKET_MS}}
                       for tol, t in tallies.items()},
            "_tallies": tallies}


def baseline_lang(clips: list[dict]) -> dict:
    out = {}
    for tol in TOLS:
        b, bucket_all = Tally(), Tally()
        per_gap = {g: Tally() for g in GAP_BUCKET_MS}
        for c in clips:
            b.add(*score_boundaries(c["engine_cuts"], c["ref_cuts"], tol))
            for g in GAP_BUCKET_MS:
                ref_b = [x for x in c["ref_cuts"] if c["gap_of_cut"].get(x) == g]
                r = score_bucket(c["engine_cuts"], c["ref_cuts"], ref_b, tol)
                per_gap[g].add(*r)
                bucket_all.add(*r)
        out[str(tol)] = {"boundary": b.as_dict(), "bucket_150_350": bucket_all.as_dict(),
                         "bucket_by_gap": {str(g): per_gap[g].as_dict() for g in GAP_BUCKET_MS}}
    return out


def pooled(results: dict, langs, tol: int, key: str, sub=None) -> dict:
    t = Tally()
    for lang in langs:
        d = results[lang]["by_tol"][str(tol)][key] if sub is None else results[lang]["by_tol"][str(tol)][key][sub]
        t.add(d["tp"], d["n_pred"], d["n_ref"])
    return t.as_dict()


def de_paragraphs() -> list[list[str]]:
    """50 unique FLEURS de sentences (deterministic: sorted ids, Random(seed).sample), grouped by 5 consecutive (sorted id) into paragraphs."""
    rows = {}
    for line in FLEURS_DE.read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) >= 3:
            rows.setdefault(parts[0], parts[2])
    ids = sorted(rows, key=int)
    chosen = sorted(random.Random(DE_SEED).sample(ids, DE_SENTENCES), key=int)
    sents = [rows[i] for i in chosen]
    return [sents[i:i + DE_PARAGRAPH_SENTENCES] for i in range(0, len(sents), DE_PARAGRAPH_SENTENCES)]


def evaluate_de(runner) -> dict:
    """P9: F1 of '.' on German paragraphs (reference = FLEURS raw transcription, input = its words without marks/case)."""
    res = {}
    for tol in TOLS:
        t = Tally()
        for para in de_paragraphs():
            toks = []
            for s in para:
                toks += ref_tokens(s)
            words = [w for w, _ in toks]
            ref_cuts = sorted({k + 1 for k, (_, m) in enumerate(toks) if m and m[-1] == "."})
            marks = predict_clip(runner, words)
            t.add(*score_boundaries(mark_positions(marks, "."), ref_cuts, tol))
        res[str(tol)] = t.as_dict()
    return res


def main():
    names = sys.argv[1:]
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    clips = {lang: build_clips(lang) for lang in LANGS}
    data_info = {lang: {"clips": len(clips[lang]), "asr_words": sum(len(c["asr_words"]) for c in clips[lang]),
                        "ref_words": sum(c["n_ref_words"] for c in clips[lang]),
                        "aligned_ratio": round(sum(c["aligned_ratio"] * c["n_ref_words"] for c in clips[lang])
                                               / max(sum(c["n_ref_words"] for c in clips[lang]), 1), 4),
                        "engine_segments": sum(c["n_segments"] for c in clips[lang]),
                        "ref_sentences": sum(len(c["ref_cuts"]) + 1 for c in clips[lang])} for lang in LANGS}
    if not names:
        names = ["baseline"]
    for name in names:
        if name == "baseline":
            payload = {"runner": "baseline", "tolerances": TOLS, "data": data_info,
                       "per_lang": {lang: baseline_lang(clips[lang]) for lang in LANGS}}
            payload["pooled_vi_en_ru"] = {}
            for tol in TOLS:
                t = Tally()
                for lang in POOL:
                    d = payload["per_lang"][lang][str(tol)]["boundary"]
                    t.add(d["tp"], d["n_pred"], d["n_ref"])
                payload["pooled_vi_en_ru"][str(tol)] = t.as_dict()
        else:
            from runners import make_runner
            runner = make_runner(name)
            t0 = time.perf_counter()
            per_lang = {}
            for lang in LANGS:
                in_card = runner.supports(lang)
                if not in_card and not FORCE_ALL_LANGS:
                    per_lang[lang] = {"supported": False}
                    continue
                r = evaluate_lang(runner, lang, clips[lang])
                r.pop("_tallies")
                r["supported"] = True            # measured
                r["in_model_card_language_list"] = in_card
                per_lang[lang] = r
            ok = {k: v for k, v in per_lang.items() if v.get("supported")}
            payload = {"runner": name, "tolerances": TOLS, "data": data_info, "per_lang": per_lang,
                       "wall_s": round(time.perf_counter() - t0, 1)}
            payload["pooled"] = {}
            for tol in TOLS:
                payload["pooled"][str(tol)] = {
                    "p1_boundary_vi_en_ru": pooled(ok, [l for l in POOL if l in ok], tol, "boundary"),
                    "p2_bucket_150_350": pooled(ok, [l for l in P2_LANGS if l in ok], tol, "bucket_150_350"),
                    "p3_dot": pooled(ok, [l for l in P3_LANGS if l in ok], tol, "dot"),
                    "p4_comma": pooled(ok, [l for l in P4_LANGS if l in ok], tol, "comma"),
                    "languages_included": [l for l in POOL if l in ok]}
            payload["p9_de_dot_f1"] = evaluate_de(runner) if runner.supports("de") else {"supported": False}
        path = OUT_DIR / f"s022_quality_{name}{'_forcedlangs' if FORCE_ALL_LANGS and name != 'baseline' else ''}_{stamp}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", path)


if __name__ == "__main__":
    main()
