"""S-023: offline Silero VAD parameter sweep on the four dev sets (v5dev-*-v3 only, guard assert_dev_only).
Grid: threshold {0.40,0.50,0.60,0.70} x min_silence_ms {450,600,800}; min_speech 250 ms, window 512, 1 thread, max_speech 30 s (engine value;
the S-022 replay left sherpa's 20 s default, noted in the report). Boundary = a VAD segment end (clip time, s); reference boundary = end_ms of
a source utterance that is followed by another one in the same clip. Writes results/survey/s023_vad_sweep_<UTC stamp>.json (never overwrites)."""
import datetime
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from data_prep import DATA, assert_dev_only, load_run

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results" / "survey"
SILERO = r"E:\LiveTranslate_models\silero_vad\silero_vad.onnx"
SR = 16000
WINDOW = 512
MIN_SPEECH_S = 0.25
MAX_SPEECH_S = 30.0
THRESHOLDS = (0.40, 0.50, 0.60, 0.70)
MIN_SILENCE_MS = (450, 600, 800)
TOL_MS = 500
EDGE_MS = 300        # same as S-022: a cut within EDGE_MS of a sentence edge is a sentence boundary, not a mid-sentence cut
FRAGMENT_S = 1.5
LANGS = ("vi", "en", "ru", "en-l2vi")
GAP_LEVELS = (0, 150, 250, 350, 600, 900)


def vad_segments(x, threshold, min_silence_ms):
    import sherpa_onnx as sherpa
    cfg = sherpa.VadModelConfig(silero_vad=sherpa.SileroVadModelConfig(
        model=SILERO, threshold=threshold, min_silence_duration=min_silence_ms / 1000, min_speech_duration=MIN_SPEECH_S,
        max_speech_duration=MAX_SPEECH_S, window_size=WINDOW), sample_rate=SR, num_threads=1)
    vad = sherpa.VoiceActivityDetector(cfg, buffer_size_in_seconds=60)
    segs = []

    def drain():
        while not vad.empty():
            s = vad.front
            segs.append((s.start / SR, (s.start + len(s.samples)) / SR))
            vad.pop()
    for i in range(0, len(x), WINDOW):
        vad.accept_waveform(x[i:i + WINDOW])
        drain()
    vad.flush()
    drain()
    return segs


def match_cuts(cuts_ms, refs_ms, tol=TOL_MS):
    """Greedy one-to-one match, nearest pairs first. -> list of (cut index, ref index)."""
    cand = sorted((abs(c - r), i, j) for i, c in enumerate(cuts_ms) for j, r in enumerate(refs_ms) if abs(c - r) <= tol)
    used_c, used_r, out = set(), set(), []
    for _, i, j in cand:
        if i not in used_c and j not in used_r:
            used_c.add(i); used_r.add(j); out.append((i, j))
    return out


def internal_cut_count(cuts_ms, utts, edge=EDGE_MS):
    """Cuts that fall strictly inside a source utterance (>= edge ms from both of its edges)."""
    return sum(1 for t in cuts_ms if any(u["start_ms"] + edge < t < u["end_ms"] - edge for u in utts))


def f1(tp, pred, ref):
    p = tp / pred if pred else 0.0
    r = tp / ref if ref else 0.0
    return (2 * p * r / (p + r) if p + r else 0.0), p, r


class Acc:
    def __init__(self):
        self.segs = self.cuts = self.tp = self.ref = self.internal = self.short = 0
        self.minutes = 0.0
        self.ref_by_gap = {g: 0 for g in GAP_LEVELS}
        self.tp_by_gap = {g: 0 for g in GAP_LEVELS}
        self.claimed_oob = {g: 0 for g in GAP_LEVELS}   # matched predictions claimed by references of other gap levels

    def add_clip(self, segs, utts, dur_s):
        cuts = [e * 1000 for _, e in segs[:-1]]
        refs = [u["end_ms"] for u in utts[:-1]]
        gaps = [utts[i + 1]["gap_before_ms"] for i in range(len(utts) - 1)]
        m = match_cuts(cuts, refs)
        self.segs += len(segs)
        self.cuts += len(cuts)
        self.ref += len(refs)
        self.tp += len(m)
        self.internal += internal_cut_count(cuts, utts)
        self.short += sum(1 for s, e in segs if e - s < FRAGMENT_S)
        self.minutes += dur_s / 60
        for g in GAP_LEVELS:
            self.ref_by_gap[g] += sum(1 for x in gaps if x == g)
        for _, j in m:
            self.tp_by_gap[gaps[j]] += 1
        for g in GAP_LEVELS:
            self.claimed_oob[g] += sum(1 for _, j in m if gaps[j] != g)

    def result(self, min_silence_ms):
        f, p, r = f1(self.tp, self.cuts, self.ref)
        by_gap = {}
        for g in GAP_LEVELS:
            pred = self.cuts - self.claimed_oob[g]     # predictions matched to out-of-bucket references are dropped
            fg, pg, rg = f1(self.tp_by_gap[g], pred, self.ref_by_gap[g])
            by_gap[str(g)] = {"f1": round(fg, 4), "p": round(pg, 4), "r": round(rg, 4), "ref": self.ref_by_gap[g]}
        return {"segments": self.segs, "cuts": self.cuts, "cuts_per_min": round(self.cuts / self.minutes, 3), "ref_boundaries": self.ref,
                "f1": round(f, 4), "precision": round(p, 4), "recall": round(r, 4), "tp": self.tp,
                "fragment_rate_lt_1_5s": round(self.short / max(self.segs, 1), 4),
                "mid_sentence_cuts": self.internal, "mid_sentence_cuts_per_min": round(self.internal / self.minutes, 3),
                "est_end_latency_ms": min_silence_ms, "f1_by_gap": by_gap, "minutes": round(self.minutes, 2)}


def load_set(lang):
    run = load_run(lang)
    root = DATA / run["dataset_id"]
    key = json.loads((root / "answer_key.json").read_text(encoding="utf-8"))
    assert_dev_only(key["dataset_id"])
    clips = []
    for c in key["clips"]:
        x, sr = sf.read(str(root / "audio" / f"{c['clip_id']}.wav"), dtype="float32")
        assert sr == SR
        clips.append((x, c["utterances"]))
    return run["dataset_id"], clips


def cpu_sample(n=5):
    """Whole-machine CPU % (mean of n x 1 s), no psutil dependency needed if psutil missing -> None."""
    try:
        import psutil
        return round(float(np.mean([psutil.cpu_percent(interval=1) for _ in range(n)])), 1)
    except Exception:
        return None


def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    payload = {"stamp": stamp, "tol_ms": TOL_MS, "edge_ms": EDGE_MS, "min_speech_ms": 250, "max_speech_s": MAX_SPEECH_S,
               "cpu_before_pct": cpu_sample(), "sets": {}, "results": {}}
    t0 = time.monotonic()
    sets = {lang: load_set(lang) for lang in LANGS}
    for lang, (ds, _) in sets.items():
        payload["sets"][lang] = ds
    for th in THRESHOLDS:
        for ms in MIN_SILENCE_MS:
            key = f"{th:.2f}/{ms}"
            payload["results"][key] = {}
            for lang, (_, clips) in sets.items():
                acc = Acc()
                for x, utts in clips:
                    acc.add_clip(vad_segments(x, th, ms), utts, len(x) / SR)
                payload["results"][key][lang] = acc.result(ms)
            print(key, {l: (r["cuts_per_min"], r["f1"], r["mid_sentence_cuts"]) for l, r in payload["results"][key].items()}, flush=True)
    payload["cpu_after_pct"] = cpu_sample()
    payload["wall_s"] = round(time.monotonic() - t0, 1)
    payload["cpu_count"] = os.cpu_count()
    path = OUT_DIR / f"s023_vad_sweep_{stamp}.json"
    if path.exists():
        sys.exit("refusing to overwrite " + str(path))
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
