"""S-026 data: S-024 timeline (`s024_data.load_set`, flag-off B-015v3 logs) plus what the new variants need.
Only `v5dev-*-longform-v3` sets are opened (`assert_dev_only`); `v5test-*` is rejected by name.

Added on top of the S-024 `segs` (additive keys; the S-024 keys are untouched so the S-024b baseline reproduces exactly):
  seg["forced_event_t"]  stream-clock time of the `vad.forced_cut` log event that preceded this segment's final (None if none)   [V2]
  seg["start_stream"]    segment start on the stream clock (first partial's stream_ms; else speech_end - length; else end)      [sentence end estimate]
  seg["partials"][j]["pos"]   stream position when partial j was emitted (stream_ms + value_ms of the log event)                  [open-segment estimate]
and set-level: `vad` (speech_start list, speech_end / forced_cut list, speech_end length map) and `clip_offsets`, `anchors` for the
bench time-level fragmentation (same definition as bench score_longform `_segments_by_clip` / `_fragmented`).
"""
import json

from data_prep import DATA, assert_dev_only, load_run
from s024_data import load_set, read_log

GAP_ASSIGN_MS = 1500        # bench score_longform configs.toml gap_assign_ms
SHORT_SEGMENT_MS = 1500     # b015v3_score_all.py / b019_score_all.py order
BOUNDARY_TOL_MS = 500       # same orders
LONG_WORDS = 30             # same orders (long_segment_words)


def load_set26(lang: str) -> dict:
    base = load_set(lang)
    run = load_run(lang)
    key = json.loads((DATA / run["dataset_id"] / "answer_key.json").read_text(encoding="utf-8"))
    assert_dev_only(key["dataset_id"])
    events = read_log(run["session"]["log_path"])
    origin = base["origin_ms"]
    segs = base["segs"]
    pend_forced = None
    pend_len = None
    pos_by_sid: dict = {}
    starts, cuts, speech_length = [], [], {}
    i = 0
    for e in events:
        ev = e["event"]
        if ev == "speech_start" and e["stream_ms"] is not None:
            starts.append(e["stream_ms"])
        elif ev == "speech_end":
            if e["stream_ms"] is not None:
                cuts.append(e["stream_ms"])
                if e["value_ms"]:
                    speech_length[e["stream_ms"]] = e["value_ms"]
            pend_len = (e["stream_ms"], e["value_ms"])
        elif ev == "forced_cut":
            if e["stream_ms"] is not None:
                cuts.append(e["stream_ms"])
            pend_forced = e["mono_ms"] - origin
        elif ev == "partial_emitted":
            pos_by_sid.setdefault(e["segment_id"], []).append((e["stream_ms"], e["value_ms"]))
        elif ev == "final_emitted":
            seg = segs[i]
            assert seg["segment_id"] == e["segment_id"]
            seg["forced_event_t"] = pend_forced
            pend_forced = None
            metas = pos_by_sid.pop(e["segment_id"], [])
            assert len(metas) == len(seg["partials"])
            for p, (st, val) in zip(seg["partials"], metas):
                p["pos"] = None if st is None or val is None else st + val
            if metas and metas[0][0] is not None:
                seg["start_stream"] = metas[0][0]
            elif seg["closed_by_vad"] and pend_len and pend_len[1]:
                seg["start_stream"] = seg["end_stream"] - pend_len[1]
            else:
                seg["start_stream"] = seg["end_stream"]
            pend_len = None
            i += 1
    assert i == len(segs)
    offsets = run["clip_offsets"]
    anchors = []
    utts = {c["clip_id"]: c for c in key["clips"]}
    for off in offsets:
        c = utts[off["clip_id"]]
        a = [off["start_stream_ms"] + b["position_ms"] for b in c["boundaries"]]
        if c["utterances"]:
            a.append(off["start_stream_ms"] + c["utterances"][-1]["end_ms"])
        anchors.append(a)
    base["vad"] = {"starts": sorted(starts), "cuts": sorted(cuts), "speech_length": speech_length}
    base["clip_offsets"] = offsets
    base["anchors"] = anchors
    base["n_forced_segments"] = sum(1 for s in segs if s["forced_event_t"] is not None)
    base["n_forced_not_vad"] = sum(1 for s in segs if s["forced_event_t"] is not None and not s["closed_by_vad"])
    return base


def time_fragmented(ends: list, data: dict) -> tuple:
    """Bench time-level fragmentation of a list of sentence end times (stream ms): returns (fragmented, scored).
    Mirrors bench `_segments_by_clip` (clip by end, start = speech_end length if the end equals a speech_end stream_ms, else the latest
    speech_start / speech_end / forced_cut before the end) and `_fragmented` (shorter than SHORT_SEGMENT_MS and no anchor within +-tolerance)."""
    vad = data["vad"]
    starts = sorted(vad["starts"] + vad["cuts"])
    offs = data["clip_offsets"]
    frag = total = 0
    import bisect
    for e in ends:
        ci = next((k for k, o in enumerate(offs) if o["start_stream_ms"] <= e <= o["end_stream_ms"] + GAP_ASSIGN_MS), None)
        if ci is None:
            continue
        total += 1
        ln = vad["speech_length"].get(e)
        if ln is not None:
            st = int(round(e - ln))
        else:
            j = bisect.bisect_left(starts, e)         # starts strictly below e
            st = starts[j - 1] if j > 0 else None
        if st is None or e - st >= SHORT_SEGMENT_MS:
            continue
        if not any(abs(e - a) <= BOUNDARY_TOL_MS for a in data["anchors"][ci]):
            frag += 1
    return frag, total
