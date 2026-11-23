"""S-025 tests: boundary source for flag on, FLORES matching, flicker, dev-only guard. 'bite' tests break a function on purpose."""
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import s025_data as D  # noqa: E402
from data_prep import assert_dev_only  # noqa: E402


def ev(event, sid, stream, value, mono, text=None, stage="asr", count=None, detail=None):
    return {"event": event, "stage": stage, "segment_id": sid, "stream_ms": stream, "value_ms": value, "mono_ms": mono,
            "text": text, "count": count, "detail": detail}


def synthetic_on_log():
    """Two committed sentences. final_emitted of sentence 1 is logged 16 ms after its sentence_committed; an extra final_emitted
    (a segment final that is NOT a committed sentence) sits between them, so the two sources disagree."""
    return [
        ev("sentence_committed", 1, 5000, 700, 6700, stage="commit", detail="words=3"),
        ev("final_emitted", 1, 5000, 700, 6716, "a b c"),
        ev("final_emitted", 2, 7000, 100, 7100, "d e"),                 # not a sentence commit
        ev("sentence_committed", 3, 9000, 500, 9500, stage="commit", detail="words=4"),
        ev("final_emitted", 3, 9000, 500, 9516, "f g h i"),
        ev("translate_done", 1, None, 10, 6800, "x y", stage="mt"),
        ev("translate_done", 3, None, 10, 9600, "z", stage="mt"),
    ]


def test_flag_on_boundaries_come_from_sentence_committed():
    s = D.build_sentences(synthetic_on_log(), 0.0, "on")
    assert [x["words"] for x in s] == [["a", "b", "c"], ["f", "g", "h", "i"]]
    assert [x["t_commit"] for x in s] == [6700, 9500]                   # the commit time, not the later final_emitted time
    assert [x["translation"] for x in s] == ["x y", "z"]


def test_bite_final_emitted_as_source_is_detected():
    s = D.build_sentences(synthetic_on_log(), 0.0, "on", boundary_source="final_emitted")   # the mutant
    assert len(s) == 3 and s[0]["t_commit"] == 6716                      # extra boundary + later time: differs from the real path


def test_flag_off_uses_final_emitted():
    s = D.build_sentences(synthetic_on_log(), 0.0, "off")
    assert len(s) == 3


def test_sentence_committed_without_final_is_an_error():
    with pytest.raises(ValueError):
        D.build_sentences([ev("sentence_committed", 9, 1, 1, 1, stage="commit")], 0.0, "on")


# ---- flicker (bench definition) ----

def test_flicker_counts_removed_words():
    events = [ev("partial_emitted", 1, 0, 0, 1, "a b c", count=1), ev("partial_emitted", 1, 0, 0, 2, "a x c d", count=2),
              ev("final_emitted", 1, 0, 0, 3, "a x c d")]
    f = D.flicker(events)
    assert f["removed_words"] == 2 and f["final_words"] == 4 and f["flicker_ratio"] == 0.5     # b c removed (prefix "a")
    assert D.flicker(events, append_final=False)["removed_words"] == 2


# ---- real dev data (no model) ----

def test_real_flag_on_boundaries_equal_sentence_committed_count():
    s = D.load_set("vi", "on")
    n_commit = sum(1 for e in s["events"] if e["event"] == "sentence_committed")
    assert len(s["sentences"]) == n_commit == 410
    assert s["origin_resid_max_ms"] < 100                                # finals-only origin is tight (S-024's mix was 24 s)


def test_real_flag_off_reproduces_s024_baseline():
    from s024_metrics import score_set
    s = D.load_set("vi", "off")
    sc = score_set(s["clips"], [list(c["engine"]) for c in s["clips"]])
    assert round(sc["tally"]["1"]["f1"], 3) == 0.339                     # S-024 "engine 4.0.1" vi row


def test_flores_match_is_by_text_and_a_one_line_shift_hurts_chrf():
    s = D.load_set("vi", "on")
    lk = D.flores_lookup("vi")
    base = D.chrf_clips(s["clips"], lk)
    shifted = D.chrf_clips(s["clips"], lk, shift=1)
    assert base["utterances_matched"] == base["utterances"] == 255
    assert base["mean"] > 40 and shifted["mean"] < 0.7 * base["mean"]    # a wrong sentence must lower chrF clearly


def test_bite_chrf_does_not_use_flores_when_reference_is_hypothesis():
    s = D.load_set("vi", "on")
    lk = D.flores_lookup("vi")
    c = s["clips"][0]
    from sacrebleu.metrics import CHRF
    same = CHRF(word_order=2).sentence_score(D.clip_hypothesis(c), [D.clip_hypothesis(c)]).score
    ref, _, _ = D.clip_reference(c, lk)
    assert same == pytest.approx(100.0) and CHRF(word_order=2).sentence_score(D.clip_hypothesis(c), [ref]).score < 90


# ---- dev-only guard ----

def test_never_reads_v5test():
    for bad in ("v5test-vi-longform-v3", "v5test-ru-longform-v3"):
        with pytest.raises(ValueError):
            assert_dev_only(bad)
    for lang in D.LANGS:
        assert D.load_set(lang, "off")["dataset_id"].startswith("v5dev-")
    for name in ("s025_data.py", "s025_run.py", "s025_tables.py"):
        p = HERE / name
        if p.exists():
            code = re.sub(r'""".*?"""', "", p.read_text(encoding="utf-8"), flags=re.S)
            assert "v5test" not in re.sub(r"#.*", "", code), f"{name} mentions v5test outside docstrings/comments"
    idx = D.read_index()
    assert all("v5test" not in str(v) for v in idx.values())
