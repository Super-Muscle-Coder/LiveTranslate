"""S-024 tests. Synthetic timelines for the rules (no model), plus a few checks on the real dev logs (no model).
'bite' tests break a function on purpose to show the check is not vacuous."""
import importlib.util
import random
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import s024_data as D  # noqa: E402
import s024_metrics as M  # noqa: E402
import s024_sim as S  # noqa: E402
from data_prep import assert_dev_only, build_clips  # noqa: E402
from punct_core import match_count  # noqa: E402


def seg(idx, g0, words, t_final, vad=None, partials=(), end_stream=None):
    return {"idx": idx, "g_start": g0, "words": words, "t_final": t_final, "end_stream": end_stream or t_final,
            "closed_by_vad": vad is not None, "speech_end_stream": vad, "speech_end_event_t": None if vad is None else vad + 40,
            "partials": [{"t": t, "words_stable": w} for t, w in partials]}


def marks_at(*idx):
    def fn(words):
        return tuple("." if i in idx else "" for i in range(len(words)))
    return fn


# ---- rule "only trust a word once >= K words follow it" ----

def k_rule_model_commits(k):
    words = [f"w{i}" for i in range(3)]
    res = S.simulate([seg(0, 0, words, 1000)], S.Cfg(K=k, Y=450, N=80, src="F"), lambda w: tuple("." if i == len(w) - 1 else "" for i in range(len(w))))
    return sum(1 for c in res["commits"] if c[2] == "model")


def test_k_rule_does_not_trust_the_last_words():
    # a '.' on the very last word of the ledger must not commit at arrival; it is only flushed at the end of the stream
    assert k_rule_model_commits(2) == 0


def test_k_rule_commits_once_k_words_follow():
    fn = marks_at(2)                                            # '.' after word index 2
    res = S.simulate([seg(0, 0, [f"w{i}" for i in range(6)], 1000)], S.Cfg(K=2, Y=450, N=80, src="F"), fn)
    assert res["commits"][0][2] == "model" and res["commits"][0][3] == 3       # 6 words, limit = 6-1-2 = 3 >= 2
    res = S.simulate([seg(0, 0, [f"w{i}" for i in range(5)], 1000)], S.Cfg(K=3, Y=450, N=80, src="F"), fn)
    assert all(c[2] != "model" for c in res["commits"])                         # limit = 5-1-3 = 1 < 2: not yet settled


def test_bite_trusting_the_end_is_detected(monkeypatch):
    monkeypatch.setattr(S, "settled_limit", lambda length, k: length - 1)       # mutant: trust immediately from the end
    assert k_rule_model_commits(2) == 1                                         # the mutant commits, so the test above would be red


# ---- pause rule ----

def test_pause_rule_commits_at_y_after_end_of_voiced_audio():
    segs = [seg(0, 0, ["a", "b", "c"], 1100, vad=1000), seg(1, 3, ["d", "e", "f"], 4000, vad=3900)]
    res = S.simulate(segs, S.Cfg(K=6, Y=450, N=80, src="F"), marks_at())
    pause = [c for c in res["commits"] if c[2] == "pause"]
    assert pause[0][1] == 1450 and pause[0][3] == 3                             # 1000 + 450 (> final time 1100)
    res = S.simulate(segs[:1], S.Cfg(K=6, Y=450, N=80, src="F"), marks_at())
    assert res["commits"][0][1] == 1450


def test_pause_timer_is_cancelled_by_a_new_word():
    # S source: a partial of the next segment brings a stable word at t=1800 < 1000 + 1000: no pause commit, one merged ledger
    segs = [seg(0, 0, ["a", "b", "c"], 1100, vad=1000), seg(1, 3, ["d", "e", "f"], 3000, vad=2900, partials=[(1500, []), (1800, ["d"])])]
    res = S.simulate(segs, S.Cfg(K=6, Y=1000, N=80, src="S"), marks_at())
    assert [c[2] for c in res["commits"] if c[2] == "pause"] == ["pause"]       # only the final one (after seg 1)
    assert res["commits"][0][3] == 6
    res = S.simulate(segs, S.Cfg(K=6, Y=450, N=80, src="S"), marks_at())
    assert [c[3] for c in res["commits"]] == [3, 3]                             # Y=450 fires at 1450, before the partial at 1800


def test_yref_event_is_later_than_yref_end():
    segs = [seg(0, 0, ["a", "b"], 1100, vad=1000)]
    t_end = S.simulate(segs, S.Cfg(K=6, Y=450, N=80, src="F", yref="end"), marks_at())["commits"][0][1]
    t_evt = S.simulate(segs, S.Cfg(K=6, Y=450, N=80, src="F", yref="event"), marks_at())["commits"][0][1]
    assert (t_end, t_evt) == (1450, 1490)


# ---- length rule and word sources ----

def test_length_rule_cuts_at_latest_settled_comma_or_last_settled_word():
    words = [f"w{i}" for i in range(12)]

    def fn(w):
        return tuple("," if i == 6 else "" for i in range(len(w)))
    res = S.simulate([seg(0, 0, words, 1000)], S.Cfg(K=2, Y=450, N=10, src="F"), fn)
    assert res["commits"][0][2:] == ("cap", 7)                                  # latest settled ',' (index 6, limit 12-1-2=9)
    res = S.simulate([seg(0, 0, words, 1000)], S.Cfg(K=2, Y=450, N=10, src="F"), lambda w: ("",) * len(w))
    assert res["commits"][0][2:] == ("cap", 10)                                 # no mark: last settled word (index 9)


def test_source_s_words_arrive_earlier_than_final():
    words = [f"w{i}" for i in range(8)]
    sg = [seg(0, 0, words, 1500, partials=[(500, words[:2]), (900, words[:5])])]
    f = S.simulate(sg, S.Cfg(K=2, Y=450, N=80, src="F"), marks_at(2))["commits"][0]
    s = S.simulate(sg, S.Cfg(K=2, Y=450, N=80, src="S"), marks_at(2))["commits"][0]
    assert (f[1], s[1]) == (1500, 900) and f[3] == s[3] == 3


# ---- time conversion and stable prefix ----

def test_clock_origin_and_event_time_conversion():
    ev = [{"event": "partial_emitted", "mono_ms": 10_500, "stream_ms": 1000, "value_ms": 500},
          {"event": "speech_end", "mono_ms": 12_000, "stream_ms": 2500, "value_ms": None},
          {"event": "final_emitted", "mono_ms": 12_100, "stream_ms": 2600, "value_ms": 500}]
    org, resid = D.estimate_origin(ev)
    assert org == 9000 and resid == 0
    full = [{**e, "segment_id": 1, "text": "ab cd"} for e in ev]
    segs = D.build_segments(full, org)
    assert segs[0]["t_final"] == 3100 and segs[0]["speech_end_stream"] == 2500 and segs[0]["speech_end_event_t"] == 3000
    assert segs[0]["partials"][0]["t"] == 1500


def _engine_stable():
    path = HERE.parents[1] / "engine" / "workflows" / "recognize_speech" / "entities.py"
    spec = importlib.util.spec_from_file_location("rs_entities_s024", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["rs_entities_s024"] = mod
    spec.loader.exec_module(mod)
    return mod.stable_prefix_length


def test_rebuilt_stable_prefix_equals_engine_function():
    eng = _engine_stable()
    rng = random.Random(7)
    vocab = ["xin", "chào", "các", "bạn", "hôm", "nay", "ta", "học", "về", "thuốc"]
    for _ in range(300):
        a = " ".join(rng.choice(vocab) for _ in range(rng.randint(0, 8)))
        b = " ".join(rng.choice(vocab) for _ in range(rng.randint(1, 8)))
        if rng.random() < 0.5 and a:
            b = a.rsplit(" ", 1)[0] + " " + b
        assert S.stable_prefix_length(a or None, b) == eng(a or None, b)


def test_bite_stable_prefix_mutant_differs_from_engine():
    eng = _engine_stable()
    assert S.stable_prefix_length("xin chào các", "xin chào cá") == eng("xin chào các", "xin chào cá") == 8
    assert "xin chào cá"[:len("xin chào c")] != "xin chào cá"[:8]                # a char-level prefix would cut inside a syllable


# ---- scoring ----

def test_match_pairs_agree_with_match_count():
    rng = random.Random(3)
    for _ in range(200):
        a = sorted(rng.sample(range(1, 60), rng.randint(0, 12)))
        b = sorted(rng.sample(range(1, 60), rng.randint(0, 12)))
        for tol in (0, 1, 2):
            assert len(M.match_pairs(a, b, tol)) == match_count(a, b, tol)


def test_latency_is_commit_time_minus_reference_end_and_grouped_by_gap():
    clip = {"n": 30, "ref": [(10, 5000, 150), (20, 9000, 600)]}
    preds = [[(10, 5800.0), (21, 9300.0)]]
    sc = M.score_set([clip], preds)
    assert sc["lat_samples"] == {"lt450": [800], "ge450": [300]}
    assert sc["tally"]["1"]["tp"] == 2
    sc = M.score_set([clip], [[(10, 5800.0), (25, 9300.0)]])                    # second prediction 5 words away: unmatched
    assert sc["lat_samples"]["ge450"] == [] and sc["ref_sentences_split"] == 1


# ---- real dev logs (no model) ----

@pytest.fixture(scope="module")
def vi():
    return D.load_set("vi")


def test_real_clock_and_reference_ends(vi):
    assert vi["origin_resid_max_ms"] < 100
    first = vi["clips"][0]["ref"][0]
    assert first[1] == 1000 + 12100 and first[2] == 250                          # clip 1 starts at 1000, utt 0 ends at 12100, next gap 250
    # reference cuts equal S-022's (same alignment code)
    old = build_clips("vi")
    assert [[b for b, _, _ in c["ref"]] for c in vi["clips"]] == [c["ref_cuts"] for c in old]
    assert [[b for b, _ in c["engine"]] for c in vi["clips"]] == [c["engine_cuts"] for c in old]


def test_real_engine_baseline_reproduces_s022(vi):
    sc = M.score_set(vi["clips"], M.engine_preds(vi["clips"]))
    assert round(sc["tally"]["1"]["f1"], 3) == 0.339 and sc["tally"]["1"]["n_pred"] == 716 - len(vi["clips"])


# ---- dev-only guard ----

def test_never_reads_v5test():
    for bad in ("v5test-vi-longform-v3", "v5test-en-longform-v3"):
        with pytest.raises(ValueError):
            assert_dev_only(bad)
    for lang in ("vi", "en", "ru", "en-l2vi"):
        from data_prep import load_run
        assert load_run(lang)["dataset_id"].startswith("v5dev-")
    for name in ("s024_run.py", "s024_data.py", "s024_sim.py", "s024_metrics.py", "s024_timing.py", "s024_tables.py"):
        p = HERE / name
        if p.exists():
            code = re.sub(r'""".*?"""', "", p.read_text(encoding="utf-8"), flags=re.S)
            assert "v5test" not in re.sub(r"#.*", "", code), f"{name} mentions v5test outside docstrings/comments"


def test_bite_dev_guard_mutant_would_let_v5test_through(monkeypatch):
    import data_prep
    monkeypatch.setattr(data_prep, "DEV_ID_RE", re.compile(r"^v5[a-z]+-[a-z0-9-]+-longform-v3$"))
    data_prep.assert_dev_only("v5test-vi-longform-v3")                           # the mutant accepts it; the real regex does not
