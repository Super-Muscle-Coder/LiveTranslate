"""S-026 tests: synthetic timelines for V1..V5 (no model), bite tests (a deliberately wrong variant must be caught), the display / flicker /
jump metrics, parity of the baseline with the S-024b simulation, and the dev-only guard. Real-data parity needs the model and the logs
(skipped without them)."""
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import s024b_sim as B  # noqa: E402
import s026_sim as S  # noqa: E402
from data_prep import assert_dev_only  # noqa: E402


def seg(idx, g0, words, t_final, vad=None, ev=None, forced=None, partials=(), start=0, end=None):
    """partials: [(t, all words of the partial text, stable words)]."""
    return {"idx": idx, "g_start": g0, "words": words, "t_final": t_final, "end_stream": t_final if end is None else end, "start_stream": start,
            "closed_by_vad": vad is not None, "speech_end_stream": vad,
            "speech_end_event_t": None if vad is None else (ev if ev is not None else vad + 40),
            "forced_event_t": forced,
            "partials": [{"t": t, "text": " ".join(w), "words_stable": list(ws), "pos": t} for t, w, ws in partials]}


def model(marks=None, end_p=0.0, caps=(), sent="."):
    """marks: {word: mark}; p_end of the LAST word of the window = end_p; cases: 'Cap' for words in `caps`."""
    marks = marks or {}

    def fn(words):
        m = tuple(marks.get(w, "") for w in words)
        p = tuple(end_p if i == len(words) - 1 else (0.9 if m[i] and m[i][-1] in ".?!" else 0.0) for i in range(len(words)))
        c = tuple("Cap" if w in caps else "lower" for w in words)
        return m, p, c, tuple(sent for _ in words)
    return fn


def run(segs, cfg=None, fn=None, mutants=frozenset(), **kw):
    return S.simulate_c(segs, cfg or S.CfgC(**kw), fn or model(), mutants)


# ---------------------------------------------------------------- parity with S-024b (V1..V5 all off)
def test_baseline_matches_s024b_simulation():
    segs = [seg(0, 0, ["a", "b", "c", "d"], 1100, vad=1000, partials=[(300, ["a", "b"], ["a"]), (700, ["a", "b", "c", "d"], ["a", "b", "c"])]),
            seg(1, 4, ["e", "f", "g", "h", "i", "j"], 5200, vad=5000, partials=[(3500, ["e", "f", "g"], ["e", "f"])]),
            seg(2, 10, ["k", "l"], 9000)]
    for end_p in (0.3, 0.95):
        fn = model({"b": ".", "g": "?"}, end_p)
        for k in (2, 3):
            c = run(segs, S.CfgC(K=k, theta=0.7, Ymax=3000, N=60), fn)
            b = B.simulate_b(segs, B.CfgB(K=k, theta=0.7, Ymax=3000, N=60, src="S"), lambda w: fn(w)[:2])
            assert c["commits"] == b["commits"]
            assert (c["calls"], c["events"], c["pauses"]) == (b["calls"], b["events"], b["pauses"])


# ---------------------------------------------------------------- V3: K = 1
def test_v3_k1_commits_a_sentence_end_with_one_word_after_it():
    segs = [seg(0, 0, ["a", "b", "c", "d"], 1000)]
    fn = model({"c": "."})
    assert run(segs, fn=fn, K=2)["commits"][0][2] == "flush"                 # c has only one word after it: not settled at K=2
    r = run(segs, fn=fn, K=1)
    assert r["commits"][0][2:] == ("model", 3)


# ---------------------------------------------------------------- V4: minimum words for a meaning commit
V4_SEGS = [seg(0, 0, list("abcdefgh"), 1000)]


def test_v4_short_sentence_joins_the_next_one():
    fn = model({"b": ".", "e": "."})
    assert [c[3] for c in run(V4_SEGS, fn=fn, K=1)["commits"] if c[2] == "model"] == [2, 3]
    r = run(V4_SEGS, fn=fn, K=1, M=3)
    assert [c[3] for c in r["commits"] if c[2] == "model"] == [5]            # "a b ." skipped, joins "c d e ."
    assert [c[3] for c in run(V4_SEGS, fn=fn, K=1, M=4)["commits"] if c[2] == "model"] == [5]


def test_v4_does_not_block_the_silence_rule_and_bite_blocking_it_is_caught():
    segs = [seg(0, 0, ["a", "b"], 1100, vad=1000)]
    ok = run(segs, fn=model(end_p=0.95), K=1, M=3)
    assert [c[2:] for c in ok["commits"]] == [("vadconf", 2)]                # silence still commits a 2-word sentence
    bad = run(segs, fn=model(end_p=0.95), K=1, M=3, mutants=frozenset({"v4_block_silence"})) if False else \
        S.simulate_c(segs, S.CfgC(K=1, M=3), model(end_p=0.95), frozenset({"v4_block_silence"}))
    assert [c[2] for c in bad["commits"]] != ["vadconf"]                     # the mutant is visible: the test above would go red


# ---------------------------------------------------------------- V5: N
def test_v5_smaller_n_cuts_earlier_at_the_latest_settled_comma():
    words = [f"w{i}" for i in range(40)]
    segs = [seg(0, 0, words, 1000)]
    fn = model({"w20": ","})
    assert [c[2] for c in run(segs, fn=fn, N=60)["commits"]] == ["flush"]
    r = run(segs, fn=fn, N=30)
    assert r["commits"][0][2:] == ("cap", 21)                                # cut at the comma after w20 (21 words)
    assert run(segs, fn=model(), N=30)["commits"][0][3] == 38                # no comma: last settled word (40 - 1 - K)


# ---------------------------------------------------------------- V2: model-confirmed commit at forced cuts
V2_SEGS = [seg(0, 0, ["a", "b", "c", "d"], 1100, forced=1000), seg(1, 4, ["e", "f"], 40000)]


def test_v2_forced_cut_commits_when_the_model_confirms():
    r = run(V2_SEGS, fn=model(end_p=0.95), K=3, v2=True)
    assert r["commits"][0] == (3, 1100, "forcedconf", 4)
    assert r["forced"] == {"armed": 1, "confirmed": 1}
    off = run(V2_SEGS, fn=model(end_p=0.95), K=3, v2=False)
    assert all(c[2] != "forcedconf" for c in off["commits"]) and off["forced"]["armed"] == 0


def test_v2_below_theta_does_not_commit_and_has_no_ymax_branch_bite_without_theta_is_caught():
    r = run(V2_SEGS, fn=model(end_p=0.5), K=3, v2=True)
    assert all(c[2] not in ("forcedconf", "ymax") for c in r["commits"])
    assert r["forced"] == {"armed": 1, "confirmed": 0}
    bad = S.simulate_c(V2_SEGS, S.CfgC(K=3, v2=True), model(end_p=0.5), frozenset({"v2_no_theta"}))
    assert bad["commits"][0][2] == "forcedconf"                              # the mutant commits at the forced cut without the theta test


def test_v2_does_not_touch_a_segment_that_the_vad_closed():
    segs = [seg(0, 0, ["a", "b", "c", "d"], 1100, vad=1000, forced=990)]
    r = run(segs, fn=model(end_p=0.95), K=3, v2=True)
    assert r["commits"][0][2] == "vadconf" and r["forced"]["armed"] == 0


def test_v2_check_is_cancelled_by_nothing_it_fires_at_the_final():
    """The check is armed at the final (max of the forced-cut event time and the final time); a later word cannot cancel it."""
    segs = [seg(0, 0, ["a", "b", "c"], 2000, forced=1000, partials=[(500, ["a", "b"], ["a", "b"])]), seg(1, 3, ["d", "e"], 2600)]
    r = run(segs, fn=model(end_p=0.95), K=3, v2=True)
    assert r["commits"][0][1] == 2000 and r["commits"][0][2] == "forcedconf"


# ---------------------------------------------------------------- V1: marks and case on the stable part of the shown partial
V1_SEGS = [seg(0, 0, ["alpha", "beta", "gamma"], 3000, partials=[(1000, ["alpha", "beta", "gamma"], ["alpha", "beta"])])]


def tail_has_marks(sent) -> bool:
    """True if a display carries a mark on an unstable (tail) word."""
    return any(any(m for m in marks[tail:]) for marks, tail in zip(sent.disp_marks, sent.disp_tail_from))


def test_v1_marks_on_stable_words_only():
    fn = model({"beta": ","}, caps=("alpha",))
    r = run(V1_SEGS, fn=fn, K=5, v1=True)
    first = r["sentences"][0]
    assert first.displays[0] == "Alpha beta, gamma"
    assert first.disp_marks[0] == ("", ",", "") and first.disp_tail_from[0] == 2
    assert not tail_has_marks(first)
    assert run(V1_SEGS, fn=fn, K=5, v1=False)["sentences"][0].displays[0] == "Alpha beta gamma"   # engine today: no marks, first letter only


def test_v1_bite_a_mark_in_the_unstable_part_is_caught():
    fn = model({"beta": ","}, caps=("alpha",))
    bad = S.simulate_c(V1_SEGS, S.CfgC(K=5, v1=True), fn, frozenset({"v1_tail_marked"}))
    assert tail_has_marks(bad["sentences"][0])                               # the check used above turns red on the mutant


def test_v1_does_not_change_the_commits():
    fn = model({"b": ".", "g": "?"}, 0.9)
    segs = [seg(0, 0, list("abcdef"), 1000, vad=900, partials=[(400, list("abc"), list("ab"))]), seg(1, 6, list("ghij"), 4000)]
    assert run(segs, fn=fn, v1=True)["commits"] == run(segs, fn=fn, v1=False)["commits"]


# ---------------------------------------------------------------- committed text and display model
def test_committed_text_uses_marks_cases_and_the_confirmed_end_mark():
    segs = [seg(0, 0, ["hello", "there", "world"], 1100, vad=1000)]
    r = run(segs, fn=model({"hello": ","}, end_p=0.95, caps=("world",), sent="?"), K=3)
    assert r["sentences"][0].text == "Hello, there World?"                   # end mark of the model, case of the model, first letter up
    assert r["sentences"][0].final_marks == (",", "", "?")


def test_display_is_ledger_plus_unstable_tail_and_a_commit_closes_the_sentence():
    segs = [seg(0, 0, ["one", "two", "three"], 2000, partials=[(500, ["one", "two"], ["one"]), (900, ["one", "two", "three"], ["one", "two"])])]
    r = run(segs, K=5)
    s = r["sentences"][0]
    assert s.displays[:2] == ["One two", "One two three"] and s.text == "One two three"
    assert len(r["sentences"]) == 1


# ---------------------------------------------------------------- metrics
def sent(displays, text, disp_marks=(), tails=(), final_marks=()):
    return S.Sentence(displays=list(displays), disp_marks=list(disp_marks), disp_tail_from=list(tails), text=text, final_marks=tuple(final_marks),
                      n_words=len(text.split()))


def test_flicker_bench_counts_case_and_punctuation_changes_but_norm_does_not():
    s = sent(["A b c"], "A b, c.")
    f = S.flicker_of([s], "bench")
    assert (f["removed"], f["final_words"]) == (2, 3)                        # "b" -> "b," and "c" -> "c." differ verbatim
    assert S.flicker_of([s], "norm")["removed"] == 0
    assert S.flicker_of([s], "bench", append_final=False)["removed"] == 0     # a single display: nothing to compare
    s2 = sent(["A b c d", "A b x"], "A b x")
    assert S.flicker_of([s2], "bench")["removed"] == 2                       # "c d" replaced by "x"


def test_mark_jumps_changed_or_lost_marks():
    marks = [("", ",", ""), ("", ",", ""), ("", "", ".")]
    tails = [2, 3, 3]
    s = sent(["x", "y", "z"], "x y z", marks, tails, ("", "", "."))
    j = S.mark_jumps([s])
    assert j == {"shown": 2, "jump_display": 1, "jump_final": 0, "jump_last_word": 0}   # "," lost at display 3; "." new at display 3
    s2 = sent(["x"], "x", [("", ".")], [2], ("", ","))
    assert S.mark_jumps([s2])["jump_final"] == 1 and S.mark_jumps([s2])["jump_last_word"] == 0


def test_baseline_display_never_has_marks_so_it_has_no_jumps():
    r = run([seg(0, 0, list("abcdef"), 1000, partials=[(400, list("abc"), list("ab"))])], fn=model({"b": ","}), K=5)
    assert S.mark_jumps(r["sentences"]) == {"shown": 0, "jump_display": 0, "jump_final": 0, "jump_last_word": 0}


def test_interpolate_position_matches_the_engine_formula():
    assert S.interpolate_position(1000, 2000, [3, 3], 0, upper=False) == 1000
    assert S.interpolate_position(1000, 2000, [3, 3], 1, upper=True) == 2000
    assert S.interpolate_position(1000, 2000, [3, 3], 0, upper=True) == 1000 + int(1000 * 3 / 7)


# ---------------------------------------------------------------- real data (needs the logs; the model parity also needs the model)
def _logs_present() -> bool:
    try:
        import s026_data as D
        D.load_set26("en")
        return True
    except Exception:
        return False


def test_never_reads_v5test():
    for bad in ("v5test-vi-longform-v3", "v5test-ru-longform-v3"):
        with pytest.raises(ValueError):
            assert_dev_only(bad)
    for name in ("s026_data.py", "s026_model.py", "s026_sim.py", "s026_run.py", "s026_tables.py"):
        p = HERE / name
        if p.exists():
            code = re.sub(r'""".*?"""', "", p.read_text(encoding="utf-8"), flags=re.S)
            assert "v5test" not in re.sub(r"#.*", "", code), f"{name} mentions v5test outside docstrings/comments"
    if _logs_present():
        import s026_data as D
        for lang in ("vi", "en", "ru", "en-l2vi"):
            assert D.load_set26(lang)["dataset_id"].startswith("v5dev-")


@pytest.mark.skipif(not _logs_present(), reason="dev logs not present")
def test_forced_cut_events_are_attached_and_time_fragmentation_matches_bench_on_flag_off_logs():
    import s026_data as D
    root = HERE.parents[1]
    for lang in ("vi", "en", "ru", "en-l2vi"):
        d = D.load_set26(lang)
        ends = [s["end_stream"] for s in d["segs"] if s["words"]]
        frag, total = D.time_fragmented(ends, d)
        sc = json.loads((root / "results" / "bench" / f"b015v3_scores_{lang}.json").read_text(encoding="utf-8"))
        sc = sc[0] if isinstance(sc, list) else sc
        assert (frag, total) == (round(sc["fragmented_ratio"] * sc["segments_scored"]), sc["segments_scored"])
        assert d["n_forced_segments"] > 0


@pytest.mark.skipif(not _logs_present() or not (Path(r"E:\LiveTranslate_models") / "punct_horizon_small").exists(), reason="model or logs missing")
def test_baseline_reproduces_s024b_on_real_data_en():
    import s026_data as D
    from s026_model import HorizonFullRunner
    d = D.load_set26("en")
    runner = HorizonFullRunner("horizon_small", threads=1)
    cache = {}

    def fn(words):
        if words not in cache:
            cache[words] = runner.predict_full(list(words))
        return cache[words]
    c = S.simulate_c(d["segs"], S.CfgC(), fn)
    b = B.simulate_b(d["segs"], B.CfgB(2, 0.7, 3000, 60, "S"), lambda w: fn(w)[:2])
    assert c["commits"] == b["commits"]
    ref = json.loads(next((HERE.parents[1] / "results" / "survey").glob("s024b_sim_en_20261121T172107Z.json")).read_text(encoding="utf-8"))
    row = next(x for x in ref["configs"] if (x["K"], x["theta"], x["Ymax"], x["src"]) == (2, 0.7, 3000, "S"))
    assert row["n_commits"] == len(c["commits"]) and row["calls"] == c["calls"]
