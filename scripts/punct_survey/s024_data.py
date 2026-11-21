"""S-024: B-015 -v3 log -> stream-clock timeline of segments, clips and reference boundaries with end times.
Only v5dev-*-v3 sets are opened (data_prep.assert_dev_only; `v5test-*` is rejected by name).

Clock conversion (the "quy doi thoi diem" of the plan): the replay feeds audio in real time, and every engine event carries
mono_ms (monotonic clock of the engine process). For a partial/final event, stream_ms + value_ms is the stream position at
which the event was emitted (value_ms = emission time minus segment start/end). So origin = median(mono_ms - stream_ms - value_ms)
over partial+final events, and an event time on the stream clock is  t = mono_ms - origin. Reference sentence ends are
clip start_stream_ms + utterance end_ms. All times below are stream-clock ms.
"""
import json
import statistics

from data_prep import DATA, assert_dev_only, load_run
from punct_core import align, cut_after, norm_words, ref_tokens
from s024_sim import stable_prefix_length


def estimate_origin(events: list[dict]) -> tuple[float, float]:
    """(origin, max abs residual) from partial_emitted/final_emitted events (dicts with mono_ms, stream_ms, value_ms)."""
    xs = [e["mono_ms"] - e["stream_ms"] - e["value_ms"] for e in events
          if e["event"] in ("partial_emitted", "final_emitted") and e["stream_ms"] is not None and e["value_ms"] is not None]
    org = statistics.median(xs)
    return org, max(abs(x - org) for x in xs)


def read_log(path: str) -> list[dict]:
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            j = json.loads(line)
            if j["stage"] in ("asr", "vad"):
                out.append(j)
    return out


def build_segments(events: list[dict], origin: float) -> list[dict]:
    """Final segments in order with their partials (stable prefix rebuilt from consecutive partial texts of the same segment),
    VAD closure and speech_end times. Segments whose final text has no words are kept (empty `words`)."""
    segs, partials, last_text, pend_end = [], {}, {}, None
    for e in events:
        ev = e["event"]
        if ev == "speech_end":
            pend_end = (e["stream_ms"], e["mono_ms"] - origin)
        elif ev == "partial_emitted":
            sid = e["segment_id"]
            text = e["text"] or ""
            stable = stable_prefix_length(last_text.get(sid), text)
            last_text[sid] = text
            partials.setdefault(sid, []).append({"t": e["mono_ms"] - origin, "text": text, "stable": stable,
                                                 "words_stable": norm_words(text[:stable])})
        elif ev == "final_emitted":
            sid = e["segment_id"]
            segs.append({"idx": len(segs), "segment_id": sid, "words": norm_words(e["text"] or ""),
                         "t_final": e["mono_ms"] - origin, "end_stream": e["stream_ms"],
                         "closed_by_vad": pend_end is not None,
                         "speech_end_stream": pend_end[0] if pend_end else None,
                         "speech_end_event_t": pend_end[1] if pend_end else None,
                         "partials": partials.pop(sid, [])})
            pend_end = None
    g = 0
    for s in segs:
        s["g_start"] = g
        g += len(s["words"])
    return segs


def clip_index_of(starts: list[int], stream_ms: float) -> int:
    """Same rule as data_prep.assign_segments: the clip with the greatest start_stream_ms <= stream_ms (earlier ones: first clip)."""
    return max((i for i, st in enumerate(starts) if st <= stream_ms), default=0)


def ref_cut_info(utterances: list[dict], asr_words: list[str], clip_start: int) -> list[tuple[int, float, int]]:
    """Same reference cuts as data_prep.build_clip: [(b, reference end on the stream clock, gap_before of the next utterance)]."""
    ref_words, utt_end_idx, utt_gap, utt_end = [], [], [], []
    for u in utterances:
        toks = ref_tokens(u["reference_text"])
        if toks:
            ref_words += [w for w, _ in toks]
            utt_end_idx.append(len(ref_words) - 1)
            utt_gap.append(u["gap_before_ms"])
            utt_end.append(clip_start + u["end_ms"])
    pairs = align(ref_words, asr_words)
    n_ref, n_asr = len(ref_words), len(asr_words)
    out = []
    for i in range(len(utt_end_idx) - 1):
        b = cut_after(utt_end_idx[i], pairs, n_ref, n_asr)
        if 0 < b < n_asr:
            out.append((b, utt_end[i], utt_gap[i + 1]))
    return out


def load_set(lang: str) -> dict:
    """Everything the simulation and the scoring need for one dev set."""
    run = load_run(lang)
    key = json.loads((DATA / run["dataset_id"] / "answer_key.json").read_text(encoding="utf-8"))
    assert_dev_only(key["dataset_id"])
    events = read_log(run["session"]["log_path"])
    origin, resid = estimate_origin(events)
    segs = build_segments(events, origin)
    offsets = run["clip_offsets"]
    starts = [c["start_stream_ms"] for c in offsets]
    for s in segs:
        s["clip"] = clip_index_of(starts, s["end_stream"])
    utts = {c["clip_id"]: c["utterances"] for c in key["clips"]}
    clips = []
    for ci, off in enumerate(offsets):
        cs = [s for s in segs if s["clip"] == ci and s["words"]]
        words = [w for s in cs for w in s["words"]]
        g0 = cs[0]["g_start"] if cs else 0
        info = ref_cut_info(utts[off["clip_id"]], words, off["start_stream_ms"])
        ends, t = [], 0
        for s in cs:
            t += len(s["words"])
            ends.append((t, s["t_final"]))
        clips.append({"clip_id": off["clip_id"], "g0": g0, "n": len(words), "words": words,
                      "ref": info, "engine": ends[:-1]})
    return {"lang": lang, "dataset_id": run["dataset_id"], "origin_ms": origin, "origin_resid_max_ms": resid,
            "audio_ms": run["session"]["audio_duration_ms"], "segs": segs, "clips": clips,
            "n_partials": sum(len(s["partials"]) for s in segs)}
