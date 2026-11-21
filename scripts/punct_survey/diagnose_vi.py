"""S-022 step 5: why does Vietnamese over-segment (716 engine segments vs 215 reference boundaries)?

Two hypotheses from audit B-015 -v3, both measured here on the dev sets only (v5dev-{vi,en,ru}-longform-v3):
  H1 'pauses inside sentences': the source sentences contain quiet runs >= 450 ms (the engine VAD min_silence_ms = 450).
  H2 'noise after amplification': the loudness normalisation (gains.json) raised the noise floor inside sentences.
Method (audio, per original sentence = answer_key utterance, edges already trimmed by S-020d):
  * 20 ms RMS frames; threshold = 5 % of the sentence's peak frame (the S-020d measure); a quiet run = consecutive frames below the
    threshold, strictly inside the sentence (runs touching its first or last frame are ignored).
  * Engine cuts inside a sentence come from the TEXT alignment (word -> sentence index), not from time: a cut is internal when the
    words on both sides belong to the same sentence. This avoids relying on event timestamps (speech_end is a detection time).
  * Per language: internal quiet runs per minute of speech and the share of runs >= 450 / 300 / 200 ms; internal engine cuts per
    sentence; per-sentence Spearman correlation of #internal cuts with #runs >= 450 ms (H1) and with gain in dB (H2); noise floor
    = median dBFS of the below-threshold frames inside the sentence, before gain (after - gain_dB) and after.
Writes results/survey/s022_vi_diagnosis_<UTC stamp>.json. Numbers only; the verdict sentence is the report's, quoted from these."""
import datetime
import json
import math
import statistics
from pathlib import Path

import numpy as np
import soundfile as sf

from data_prep import DATA, assert_dev_only, build_clips, load_run

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results" / "survey"
FRAME_MS = 20
THRESH_FRAC = 0.05          # S-020d measure: 5 % of the sentence peak frame
RUN_BINS_MS = (200, 300, 450, 600)
ENGINE_MIN_SILENCE_MS = 450  # engine/workflows/recognize_speech/configs.toml vad_min_silence_ms
LANGS = ("vi", "en", "ru")


def spearman(xs, ys):
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    if len(xs) < 3:
        return None
    rx, ry = rank(xs), rank(ys)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return round(num / den, 4) if den else None


def inner_runs(x: np.ndarray, sr: int) -> tuple[list[int], float, float]:
    """-> (quiet run lengths in ms strictly inside the sentence, speech seconds, noise-floor dBFS of the quiet frames or nan)."""
    fr = int(sr * FRAME_MS / 1000)
    n = len(x) // fr
    if n < 3:
        return [], len(x) / sr, float("nan")
    e = np.sqrt(np.mean(x[:n * fr].reshape(n, fr) ** 2, axis=1))
    quiet = e < THRESH_FRAC * e.max()
    runs, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j + 1 < n and quiet[j + 1]:
                j += 1
            if i > 0 and j < n - 1:
                runs.append((j - i + 1) * FRAME_MS)
            i = j + 1
        else:
            i += 1
    q = e[quiet]
    floor = float(20 * math.log10(max(float(np.median(q)), 1e-9))) if q.size else float("nan")
    return runs, len(x) / sr, floor


def diagnose_lang(lang: str) -> dict:
    run = load_run(lang)
    root = DATA / run["dataset_id"]
    key = json.loads((root / "answer_key.json").read_text(encoding="utf-8"))
    assert_dev_only(key["dataset_id"])
    gains = json.loads((root / "gains.json").read_text(encoding="utf-8"))
    clips = {c["clip_id"]: c for c in build_clips(lang)}
    rows = []
    for c in key["clips"]:
        x, sr = sf.read(str(root / "audio" / f"{c['clip_id']}.wav"), dtype="float32")
        gmap = {g["source_key"]: g["gain"] for g in gains[c["clip_id"]]}
        cl = clips[c["clip_id"]]
        internal = [0] * len(c["utterances"])
        for b in cl["engine_cuts"]:
            if 0 < b < len(cl["word_utt"]) and cl["word_utt"][b - 1] == cl["word_utt"][b]:
                internal[cl["word_utt"][b]] += 1
        for k, u in enumerate(c["utterances"]):
            seg = x[int(u["start_ms"] * sr / 1000):int(u["end_ms"] * sr / 1000)]
            runs, secs, floor = inner_runs(seg, sr)
            gain_db = 20 * math.log10(gmap[u["source_key"]]) if gmap.get(u["source_key"]) else float("nan")
            rows.append({"clip": c["clip_id"], "utt": k, "secs": secs, "runs": runs, "floor_db_after": floor,
                         "gain_db": gain_db, "internal_cuts": internal[k] if k < len(internal) else 0,
                         "n_words": sum(1 for w in cl["word_utt"] if w == k)})
    tot_secs = sum(r["secs"] for r in rows)
    all_runs = [v for r in rows for v in r["runs"]]
    runs450 = [sum(1 for v in r["runs"] if v >= ENGINE_MIN_SILENCE_MS) for r in rows]
    cuts = [r["internal_cuts"] for r in rows]
    gdb = [r["gain_db"] for r in rows]
    floor_after = [r["floor_db_after"] for r in rows]
    floor_before = [f - g for f, g in zip(floor_after, gdb)]
    valid = [i for i in range(len(rows)) if not (math.isnan(gdb[i]) or math.isnan(floor_after[i]))]
    out = {"dataset": run["dataset_id"], "n_sentences": len(rows), "speech_minutes": round(tot_secs / 60, 2),
           "internal_quiet_runs": {"total": len(all_runs), "per_min": round(len(all_runs) / (tot_secs / 60), 2),
                                   **{f"share_ge_{b}ms": round(sum(1 for v in all_runs if v >= b) / max(len(all_runs), 1), 4)
                                      for b in RUN_BINS_MS},
                                   "n_ge_450ms": sum(runs450), "ge_450ms_per_min": round(sum(runs450) / (tot_secs / 60), 3),
                                   "sentences_with_ge_450ms": sum(1 for v in runs450 if v), "max_ms": max(all_runs, default=0)},
           "engine_internal_cuts": {"total": sum(cuts), "per_sentence_mean": round(sum(cuts) / len(rows), 3),
                                    "sentences_with_cut": sum(1 for v in cuts if v),
                                    "per_min": round(sum(cuts) / (tot_secs / 60), 2),
                                    "cuts_per_ge450_run": round(sum(cuts) / max(sum(runs450), 1), 3)},
           "cuts_in_sentences_without_ge450_run": sum(c for c, r4 in zip(cuts, runs450) if r4 == 0),
           "share_cuts_in_sentences_without_ge450_run": round(sum(c for c, r4 in zip(cuts, runs450) if r4 == 0) / max(sum(cuts), 1), 4),
           "spearman_cuts_vs_runs_ge450": spearman(cuts, runs450),
           "spearman_cuts_vs_gain_db": spearman([cuts[i] for i in valid], [gdb[i] for i in valid]),
           "spearman_cuts_vs_noise_floor_after_db": spearman([cuts[i] for i in valid], [floor_after[i] for i in valid]),
           "gain_db": {"min": round(min(gdb[i] for i in valid), 1), "median": round(statistics.median(gdb[i] for i in valid), 1),
                       "max": round(max(gdb[i] for i in valid), 1)},
           "noise_floor_dbfs_after_gain": {"median": round(statistics.median(floor_after[i] for i in valid), 1),
                                           "p90": round(float(np.percentile([floor_after[i] for i in valid], 90)), 1)},
           "noise_floor_dbfs_before_gain": {"median": round(statistics.median(floor_before[i] for i in valid), 1)},
           "cuts_by_gain_tercile": {}}
    order = sorted(valid, key=lambda i: gdb[i])
    third = max(len(order) // 3, 1)
    for name, idx in (("low", order[:third]), ("mid", order[third:2 * third]), ("high", order[2 * third:])):
        s = sum(rows[i]["secs"] for i in idx)
        out["cuts_by_gain_tercile"][name] = {"sentences": len(idx), "gain_db_range": [round(gdb[idx[0]], 1), round(gdb[idx[-1]], 1)],
                                             "cuts_per_sentence": round(sum(cuts[i] for i in idx) / len(idx), 3),
                                             "cuts_per_min": round(sum(cuts[i] for i in idx) / (s / 60), 2),
                                             "runs_ge450_per_min": round(sum(runs450[i] for i in idx) / (s / 60), 3)}
    return out


def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    payload = {"frame_ms": FRAME_MS, "threshold_frac": THRESH_FRAC, "engine_min_silence_ms": ENGINE_MIN_SILENCE_MS,
               "by_lang": {lang: diagnose_lang(lang) for lang in LANGS}}
    path = OUT_DIR / f"s022_vi_diagnosis_{stamp}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", path)
    for lang, d in payload["by_lang"].items():
        print(lang, json.dumps({k: d[k] for k in ("n_sentences", "internal_quiet_runs", "engine_internal_cuts",
                                                  "spearman_cuts_vs_runs_ge450", "spearman_cuts_vs_gain_db")}))


if __name__ == "__main__":
    main()
