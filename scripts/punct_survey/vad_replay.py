"""S-022 step 5 (second measure): replay the engine's Silero VAD (same parameters as engine recognize_speech: threshold 0.5,
min_speech 250 ms, min_silence 450 ms, window 512, 1 thread, via sherpa-onnx) on the dev audio, on two versions of it:
  normalised : the -v3 audio as built (what B-015 fed the engine);
  gain removed (approximation) : every sentence span divided by its linear gain from gains.json, spans between sentences left
    as they are (the pre-gain noise of the joins is not recoverable) -> tests H2 'noise amplified by the normalisation'.
Counts VAD segments, internal VAD cuts (a segment end that falls inside a source sentence, >= EDGE_MS from its edges) and cuts
per minute of speech, per language. Writes results/survey/s022_vad_replay_<UTC stamp>.json. No ASR, no text."""
import datetime
import json
from pathlib import Path

import numpy as np
import sherpa_onnx as sherpa
import soundfile as sf

from data_prep import DATA, assert_dev_only, load_run

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results" / "survey"
SILERO = r"E:\LiveTranslate_models\silero_vad\silero_vad.onnx"
SR = 16000
VAD = {"threshold": 0.5, "min_speech_duration": 0.25, "min_silence_duration": 0.45, "window_size": 512}
EDGE_MS = 300   # a VAD segment end within EDGE_MS of a sentence edge counts as the sentence boundary, not an internal cut
LANGS = ("vi", "en", "ru")


def vad_segments(x: np.ndarray) -> list[tuple[float, float]]:
    cfg = sherpa.VadModelConfig(silero_vad=sherpa.SileroVadModelConfig(model=SILERO, **VAD), sample_rate=SR, num_threads=1)
    vad = sherpa.VoiceActivityDetector(cfg, buffer_size_in_seconds=60)
    segs = []

    def drain():
        while not vad.empty():
            s = vad.front
            segs.append((s.start / SR, (s.start + len(s.samples)) / SR))
            vad.pop()
    for i in range(0, len(x), VAD["window_size"]):
        vad.accept_waveform(x[i:i + VAD["window_size"]])
        drain()
    vad.flush()
    drain()
    return segs


def gap_levels(sig, segs, utts):
    """For every VAD gap (end of segment i -> start of segment i+1) whose midpoint is inside a sentence (>= EDGE_MS from edges):
    length, level re the sentence's own RMS (dB) and the share of 20 ms frames below the S-020d threshold (5 % of the sentence peak)."""
    out = []
    fr = SR * 20 // 1000
    for (_, e0), (s1, _) in zip(segs[:-1], segs[1:]):
        mid = (e0 + s1) / 2 * 1000
        u = next((u for u in utts if u["start_ms"] + EDGE_MS < mid < u["end_ms"] - EDGE_MS), None)
        if u is None or s1 <= e0:
            continue
        sent = sig[int(u["start_ms"] * SR / 1000):int(u["end_ms"] * SR / 1000)]
        n = len(sent) // fr
        e = np.sqrt(np.mean(sent[:n * fr].reshape(n, fr) ** 2, axis=1))
        thr = 0.05 * e.max()
        g = sig[int(e0 * SR):int(s1 * SR)]
        if len(g) < fr:
            continue
        gr = np.sqrt(np.mean(g[:len(g) // fr * fr].reshape(-1, fr) ** 2, axis=1))
        sent_rms = float(np.sqrt(np.mean(sent ** 2)))
        out.append({"len_ms": (s1 - e0) * 1000, "rel_db": 20 * np.log10(max(float(np.sqrt(np.mean(g ** 2))), 1e-9) / max(sent_rms, 1e-9)),
                    "quiet_frac": float(np.mean(gr < thr))})
    return out


def count(segs, utts, speech_s):
    internal = 0
    for _, end in segs:
        t = end * 1000
        if any(u["start_ms"] + EDGE_MS < t < u["end_ms"] - EDGE_MS for u in utts):
            internal += 1
    return {"vad_segments": len(segs), "internal_cuts": internal, "internal_cuts_per_min": round(internal / (speech_s / 60), 2),
            "segments_per_reference_sentence": round(len(segs) / max(len(utts), 1), 3)}


def lang_replay(lang: str) -> dict:
    run = load_run(lang)
    root = DATA / run["dataset_id"]
    key = json.loads((root / "answer_key.json").read_text(encoding="utf-8"))
    assert_dev_only(key["dataset_id"])
    gains = json.loads((root / "gains.json").read_text(encoding="utf-8"))
    tot = {"normalised": [0, 0, 0], "gain_removed": [0, 0, 0]}
    gaps = {"normalised": [], "gain_removed": []}
    n_utt, speech_s = 0, 0.0
    for c in key["clips"]:
        x, sr = sf.read(str(root / "audio" / f"{c['clip_id']}.wav"), dtype="float32")
        assert sr == SR
        gmap = {g["source_key"]: g["gain"] for g in gains[c["clip_id"]]}
        y = x.copy()
        for u in c["utterances"]:
            a, b = int(u["start_ms"] * SR / 1000), int(u["end_ms"] * SR / 1000)
            y[a:b] = x[a:b] / gmap[u["source_key"]]
        secs = sum(u["end_ms"] - u["start_ms"] for u in c["utterances"]) / 1000
        speech_s += secs
        n_utt += len(c["utterances"])
        for name, sig in (("normalised", x), ("gain_removed", y)):
            segs = vad_segments(sig)
            gaps[name] += gap_levels(sig, segs, c["utterances"])
            r = count(segs, c["utterances"], secs)
            tot[name][0] += r["vad_segments"]
            tot[name][1] += r["internal_cuts"]
    out = {"dataset": run["dataset_id"], "sentences": n_utt, "speech_minutes": round(speech_s / 60, 2)}
    for name, (nseg, nint, _) in tot.items():
        out[name] = {"vad_segments": nseg, "internal_cuts": nint, "internal_cuts_per_min": round(nint / (speech_s / 60), 2),
                     "segments_per_reference_sentence": round(nseg / n_utt, 3)}
        g = gaps[name]
        if g:
            out[name]["internal_vad_gaps"] = {
                "n": len(g), "len_ms_median": round(float(np.median([x["len_ms"] for x in g])), 0),
                "rel_db_median": round(float(np.median([x["rel_db"] for x in g])), 1),
                "share_rel_db_above_minus30": round(float(np.mean([x["rel_db"] > -30 for x in g])), 3),
                "share_mostly_quiet_by_5pct_peak": round(float(np.mean([x["quiet_frac"] >= 0.8 for x in g])), 3)}
    return out


def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    payload = {"vad": VAD, "edge_ms": EDGE_MS, "by_lang": {lang: lang_replay(lang) for lang in LANGS}}
    path = OUT_DIR / f"s022_vad_replay_{stamp}.json"
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print("wrote", path)
    print(json.dumps(payload["by_lang"], indent=1))


if __name__ == "__main__":
    main()
