import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import a0_build as b  # noqa: E402

CFG = b.load_config()
SR = CFG["sample_rate"]


def fake_items(n=300, dur=8000):
    return [{"key": f"f{i:04d}.wav", "sid": f"s{i % 200}", "dur_ms": dur + (i % 7) * 500, "group": "MALE" if i % 2 else "FEMALE",
             "text": f"fake {i}."} for i in range(n)]


def plan(items, seed=CFG["seed"], n=10):
    return b.plan_clips(items, b.make_rng(seed, "xx", "dev"), n, CFG, ["FEMALE", "MALE"])


def sig(plans):
    return [([i["key"] for i in p["items"]], p["gaps_ms"]) for p in plans]


def test_selection_deterministic_by_seed():
    items = fake_items()
    a = plan(items)
    assert sig(a) == sig(plan(list(reversed(items))))
    assert sig(a) != sig(plan(items, seed=CFG["seed"] + 1))


def test_plan_constraints():
    plans = plan(fake_items(), n=10)
    assert len(plans) == 10
    seen = set()
    for p in plans:
        total = sum(i["dur_ms"] for i in p["items"]) + sum(p["gaps_ms"])
        assert CFG["min_clip_s"] * 1000 <= total <= CFG["max_clip_s"] * 1000
        assert len({i["group"] for i in p["items"]}) == 1
        assert set(p["gaps_ms"]) <= set(CFG["gap_choices_ms"])
        assert len(p["items"]) - 1 == len(p["gaps_ms"])
        keys = {i["key"] for i in p["items"]}
        assert not keys & seen
        seen |= keys


def test_boundaries_match_audio_after_splice():
    items = fake_items(60)
    p = plan(items, n=1)[0]
    audio = {}
    for k, it in enumerate(p["items"]):
        n = round(SR * it["dur_ms"] / 1000)
        audio[it["key"]] = np.full(n, 0.5, dtype=np.float32)  # tiếng "to"; khoảng lặng chỉ là tạp âm nhỏ
    x, d = b.render_clip(p, audio, CFG, np.random.default_rng(1))
    loud = np.abs(x) > 0.25
    for bd in d["boundaries"]:
        pos = round(bd["position_ms"] * SR / 1000)
        nxt = round(bd["next_start_ms"] * SR / 1000)
        assert loud[pos - 1] and not loud[pos]
        assert nxt - pos == round(SR * bd["gap_ms"] / 1000)
        assert loud[nxt] and not loud[nxt - 1]
    assert d["utterances"][-1]["end_ms"] == round(len(x) * 1000 / SR)


def test_no_t7_clip_in_dev(tmp_path):
    cfg = dict(CFG, l2_source_root=str(tmp_path))
    for spk in ("HQTV",):
        (tmp_path / spk / "wav").mkdir(parents=True)
        for stem in ("arctic_a0001", "arctic_a0002", "arctic_a0003"):
            sf.write(str(tmp_path / spk / "wav" / f"{stem}.wav"), np.zeros(1600, dtype="int16"), 16000, subtype="PCM_16")
    t7 = tmp_path / "t7.json"
    t7.write_text(json.dumps({"clips": [{"clip_id": "hqtv-arctic_a0002"}]}), encoding="utf-8")
    ex = b.t7_stems(t7)
    keys = {i["key"] for i in b.l2_items(cfg, "HQTV", ex)}
    assert keys == {"arctic_a0001", "arctic_a0003"}
