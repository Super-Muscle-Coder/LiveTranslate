"""S-024b tests: synthetic timelines for the model-confirmed pause rule (no model), plus a model parity check (skipped without the model)."""
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import s024b_sim as B  # noqa: E402


def seg(idx, g0, words, t_final, vad=None, ev=None, partials=()):
    return {"idx": idx, "g_start": g0, "words": words, "t_final": t_final, "end_stream": t_final,
            "closed_by_vad": vad is not None, "speech_end_stream": vad,
            "speech_end_event_t": None if vad is None else (ev if ev is not None else vad + 40),
            "partials": [{"t": t, "words_stable": w} for t, w in partials]}


def model(end_p):
    """marks: none; p_end of the LAST word of the window = end_p, others 0."""
    def fn(words):
        return ("",) * len(words), tuple(end_p if i == len(words) - 1 else 0.0 for i in range(len(words)))
    return fn


def cfg(theta=0.7, ymax=3000, k=3):
    return B.CfgB(K=k, theta=theta, Ymax=ymax, N=60, src="F")


def test_confirmed_pause_commits_at_vad_report():
    segs = [seg(0, 0, ["a", "b", "c", "d"], 1100, vad=1000)]
    res = B.simulate_b(segs, cfg(), model(0.95))
    assert res["commits"] == [(3, 1100, "vadconf", 4)]          # max(event 1040, final 1100)
    assert res["pauses"] == {"open": 1, "confirmed": 1, "ymax": 0, "continued": 0}


def test_bite_confirm_rule_needs_probability_at_least_theta():
    segs = [seg(0, 0, ["a", "b", "c", "d"], 1100, vad=1000)]
    res = B.simulate_b(segs, cfg(theta=0.9), model(0.6))        # below theta: no check commit
    assert all(c[2] != "vadconf" for c in res["commits"])
    assert res["commits"][0][2] == "ymax" and res["commits"][0][1] == 4000        # 1000 + Ymax 3000
    assert res["pauses"]["ymax"] == 1 and res["pauses"]["confirmed"] == 0
    res = B.simulate_b(segs, cfg(theta=0.5), model(0.6))        # mutant-like threshold: the same input now commits at the check
    assert res["commits"][0][2] == "vadconf"


def test_unconfirmed_pause_waits_for_new_word_then_meaning_rule_applies():
    segs = [seg(0, 0, ["a", "b", "c"], 1100, vad=1000), seg(1, 3, ["d", "e", "f", "g", "h"], 2500)]

    def fn(words):                                                # '.' after word "c" only when seen inside the window; low p_end at the end
        m = tuple("." if w == "c" else "" for w in words)
        return m, tuple(0.1 for _ in words)
    res = B.simulate_b(segs, cfg(k=3), fn)
    assert res["commits"][0][2:] == ("model", 3) and res["commits"][0][1] == 2500    # c settled (>= 3 words follow) after the next segment
    assert res["pauses"]["continued"] == 1 and res["pauses"]["ymax"] == 0


def test_ymax_counted_from_end_of_voiced_audio_and_cancelled_by_new_word_source_s():
    segs = [seg(0, 0, ["a", "b"], 1100, vad=1000), seg(1, 2, ["c", "d"], 5000, partials=[(2500, ["c"])])]
    c = B.CfgB(K=3, theta=0.9, Ymax=3000, N=60, src="S")
    res = B.simulate_b(segs, c, model(0.1))
    assert res["commits"][0][2] != "ymax"                          # the partial word at 2500 < 4000 cancels the timer
    assert res["pauses"]["continued"] == 1


def test_never_reads_v5test():
    for name in ("s024b_sim.py", "s024b_model.py", "s024b_run.py", "s024b_tables.py"):
        p = HERE / name
        if p.exists():
            code = re.sub(r'""".*?"""', "", p.read_text(encoding="utf-8"), flags=re.S)
            assert "v5test" not in re.sub(r"#.*", "", code), name


def test_prob_runner_marks_equal_s022_marks():
    from models import MODELS
    if not (MODELS / "punct_horizon_small").exists():
        pytest.skip("model not installed")
    from models import HorizonRunner
    from s024b_model import HorizonProbRunner
    a, b = HorizonRunner("horizon_small"), HorizonProbRunner("horizon_small")
    for text in ("xin chào các bạn hôm nay chúng ta học về thuốc và cách dùng", "hello everyone today we talk about medicine how are you"):
        w = text.split()
        m, p = b.predict_marks_p(w)
        assert m == a.predict_marks(w) and len(p) == len(w) and all(0.0 <= x <= 1.0 for x in p)
        assert all(x >= 0.1 for x, mk in zip(p, m) if mk in (".", "?", "!"))     # argmax label is a sentence mark: its mass is part of p_end
