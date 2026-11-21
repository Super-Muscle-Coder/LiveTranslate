"""S-020c: cắt lặng không làm mất tiếng; position_ms trùng chỗ hết tiếng nói; không dùng câu nào của t7."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import a0_build as b  # noqa: E402
import a0_v2 as v  # noqa: E402

CFG = b.load_config()
SR = CFG["sample_rate"]


def sentence(lead_ms, speech_ms, tail_ms, amp=0.3):
    x = np.zeros(round(SR * (lead_ms + speech_ms + tail_ms) / 1000), dtype=np.float32)
    s = round(SR * lead_ms / 1000)
    x[s:s + round(SR * speech_ms / 1000)] = amp
    return x, s, s + round(SR * speech_ms / 1000)


def spans_of(x):  # VAD giả: đoạn có tiếng thật sự
    idx = np.flatnonzero(np.abs(x) > 0.1)
    return [(int(idx[0]), int(idx[-1]) + 1)] if len(idx) else []


def trim(x):
    return v.trim_speech(x, CFG, spans_fn=lambda a, c: spans_of(a))


def test_trim_keeps_all_speech():
    x, s, e = sentence(700, 2000, 900)
    t = trim(x)
    assert t["core"].size and np.count_nonzero(np.abs(t["core"]) > 0.1) == e - s  # không mất mẫu tiếng nào
    pad = round(SR * CFG["pad_ms"] / 1000)
    assert t["lead"] == pad and t["tail"] == pad
    assert len(t["core"]) + len(t["cut"]) == len(x)


def test_trim_cuts_silence_and_drops_empty():
    x, s, e = sentence(700, 2000, 900)
    assert len(trim(x)["core"]) < len(x) - SR // 2
    assert trim(np.zeros(SR, dtype=np.float32)) is None


def test_position_ms_is_end_of_speech_and_gap_is_real_silence():
    items = [{"key": f"k{i}", "sid": f"s{i}", "text": "t"} for i in range(3)]
    trimmed = {it["key"]: trim(sentence(500 + 100 * i, 1500, 800)[0]) for i, it in enumerate(items)}
    plan = {"items": items, "gaps_ms": [250, 900]}
    x, d = v.render_clip_v2(plan, trimmed, CFG, np.random.default_rng(1))
    loud = np.abs(x) > 0.1
    for bd in d["boundaries"]:
        pos, nxt = round(bd["position_ms"] * SR / 1000), round(bd["next_start_ms"] * SR / 1000)
        assert loud[pos - 1] and not loud[pos]  # hết tiếng nói đúng ở position_ms
        assert loud[nxt] and not loud[nxt - 1]
        assert not loud[pos:nxt].any()
    assert [bd["gap_ms"] for bd in d["boundaries"]] == [250, 900]
    assert d["utterances"][-1]["end_ms"] == round(len(x) * 1000 / SR)


def test_gap_shorter_than_pads_refused():
    a = trim(sentence(500, 1500, 800)[0])
    plan = {"items": [{"key": "a", "sid": "a", "text": "t"}, {"key": "b", "sid": "b", "text": "t"}], "gaps_ms": [50]}
    with pytest.raises(ValueError):
        v.render_clip_v2(plan, {"a": a, "b": a}, CFG, np.random.default_rng(1))


def test_noise_below_speech_threshold():
    a = trim(sentence(500, 1500, 800)[0])
    plan = {"items": [{"key": "a", "sid": "a", "text": "t"}, {"key": "b", "sid": "b", "text": "t"}], "gaps_ms": [600]}
    a["cut"] = (np.random.default_rng(2).normal(0, 0.015, SR)).astype(np.float32)
    x, d = v.render_clip_v2(plan, {"a": a, "b": a}, CFG, np.random.default_rng(1))
    bd = d["boundaries"][0]
    seg = x[round(bd["position_ms"] * SR / 1000):round(bd["next_start_ms"] * SR / 1000)]
    assert np.sqrt(np.mean(seg ** 2)) <= CFG["measure_threshold_frac"] * a["peak_rms"]


def test_no_t7_clip_in_v2_dev_sets():
    root = Path(CFG["datasets_root"])
    t7 = root / "v4test-l2vi-read" / "dataset_manifest.json"
    ds = root / "v5dev-en-l2vi-longform-v2" / "dataset_manifest.json"
    if not (t7.exists() and ds.exists()):
        pytest.skip("no data on this machine")
    stems = {c["clip_id"].split("-", 1)[1] for c in json.loads(t7.read_text(encoding="utf-8"))["clips"]}
    key = json.loads((ds.parent / CFG["answer_name"]).read_text(encoding="utf-8"))
    used = {u["source_key"] for c in key["clips"] for u in c["utterances"]}
    assert not used & stems
