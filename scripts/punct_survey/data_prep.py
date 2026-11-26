"""S-022 steps 2-3: per-clip ASR word sequence, reference boundaries/marks and engine baseline from the B-015 -v3 runs of the
four dev sets. Only `v5dev-*-v3` sets are ever opened (assert_dev_only); `v5test-*` is rejected by name."""
import json
import os
import re
from pathlib import Path

from punct_core import align, aligned_ratio, cut_after, norm_words, ref_tokens

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(r"E:\LiveTranslateData\datasets")
RUNS = {lang: ROOT / "results" / "bench" / f"b015v3_runs_{lang}.json" for lang in ("vi", "en", "ru", "en-l2vi")}
DEV_ID_RE = re.compile(r"^v5dev-[a-z0-9-]+-longform-v3$")


ALLOW_TEST_ENV = "LT_S025_ALLOW_TEST"                          # S-027: explicit opt-in, the only way a one-time set is opened
CHK_ID_RE = re.compile(r"^v5chk-[a-z0-9-]+-longform-v3$")      # S-029: the German safety-check set; always allowed (it is not a one-time set)
TEST_ID_RE = re.compile(r"^v5test-[a-z0-9-]+-longform-v3$")    # accepted only when ALLOW_TEST_ENV == "1"


def assert_dev_only(dataset_id: str) -> None:
    """Dev sets always pass; a test set passes only with the explicit opt-in (env LT_S025_ALLOW_TEST=1); everything else is rejected."""
    if DEV_ID_RE.match(dataset_id) or CHK_ID_RE.match(dataset_id):
        return
    if os.environ.get(ALLOW_TEST_ENV) == "1" and TEST_ID_RE.match(dataset_id):
        return
    raise ValueError(f"S-022 may only read v5dev-*-v3 sets (test sets need {ALLOW_TEST_ENV}=1), got {dataset_id!r}")


def load_run(lang: str) -> dict:
    run = json.loads(RUNS[lang].read_text(encoding="utf-8"))[0]
    assert_dev_only(run["dataset_id"])
    return run


def load_segments(run: dict) -> list[dict]:
    segs = []
    with open(run["session"]["log_path"], encoding="utf-8") as f:
        for line in f:
            j = json.loads(line)
            if j["stage"] == "asr" and j["event"] == "final_emitted":
                segs.append({"stream_ms": j["stream_ms"], "text": j["text"] or "", "segment_id": j["segment_id"]})
    return segs


def assign_segments(clip_offsets: list[dict], segs: list[dict]) -> dict[str, list[dict]]:
    """Segment -> the clip with the greatest start_stream_ms <= segment stream_ms (earlier ones go to the first clip)."""
    starts = [c["start_stream_ms"] for c in clip_offsets]
    out = {c["clip_id"]: [] for c in clip_offsets}
    for s in segs:
        k = max((i for i, st in enumerate(starts) if st <= s["stream_ms"]), default=0)
        out[clip_offsets[k]["clip_id"]].append(s)
    return out


def build_clip(clip_id: str, utterances: list[dict], segs: list[dict], lang: str) -> dict:
    asr_words, engine_cuts = [], []
    for s in segs:
        w = norm_words(s["text"])
        if w:
            asr_words += w
            engine_cuts.append(len(asr_words))
    engine_cuts = engine_cuts[:-1]  # the end of the clip is not a boundary
    ref_words, ref_marks, utt_end_idx, utt_gap = [], [], [], []
    for u in utterances:
        toks = ref_tokens(u["reference_text"])
        if toks:
            ref_words += [w for w, _ in toks]
            ref_marks += [m for _, m in toks]
            utt_end_idx.append(len(ref_words) - 1)
            utt_gap.append(u["gap_before_ms"])
    pairs = align(ref_words, asr_words)
    n_ref, n_asr = len(ref_words), len(asr_words)
    ref_cuts, gap_of_cut = [], {}
    for i in range(len(utt_end_idx) - 1):
        b = cut_after(utt_end_idx[i], pairs, n_ref, n_asr)
        if 0 < b < n_asr:
            ref_cuts.append(b)
            gap_of_cut[b] = utt_gap[i + 1]
    mark_cuts = {}
    for kind in (".", ","):
        mark_cuts[kind] = sorted({min(max(cut_after(k, pairs, n_ref, n_asr), 1), n_asr)
                                  for k, m in enumerate(ref_marks) if m and m[-1] == kind})
    # utterance index of every ASR word (aligned -> its reference word's utterance; unaligned -> previous ASR word's)
    ref_utt = []
    for u_i, end_i in enumerate(utt_end_idx):
        ref_utt += [u_i] * (end_i + 1 - len(ref_utt))
    inv = {a: r for r, a in pairs.items()}
    word_utt, last = [], 0
    for j in range(n_asr):
        last = ref_utt[inv[j]] if j in inv else last
        word_utt.append(last)
    return {"lang": lang, "clip_id": clip_id, "word_utt": word_utt, "asr_words": asr_words, "n_ref_words": n_ref,
            "aligned_ratio": round(aligned_ratio(pairs, n_ref), 4), "engine_cuts": engine_cuts,
            "ref_cuts": ref_cuts, "gap_of_cut": gap_of_cut, "ref_marks": mark_cuts, "n_segments": len(segs),
            "has_ref_punct": any(ref_marks)}


def build_clips(lang: str) -> list[dict]:
    run = load_run(lang)
    key = json.loads((DATA / run["dataset_id"] / "answer_key.json").read_text(encoding="utf-8"))
    assert_dev_only(key["dataset_id"])
    by_clip = assign_segments(run["clip_offsets"], load_segments(run))
    return [build_clip(c["clip_id"], c["utterances"], by_clip.get(c["clip_id"], []), lang) for c in key["clips"]]
