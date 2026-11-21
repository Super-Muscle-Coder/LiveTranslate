"""S-022 tests: no models, no real data. Each 'bite' test breaks a function on purpose and shows the check fails
(so the check is not vacuous)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import data_prep as D  # noqa: E402
import punct_core as K  # noqa: E402


# ---- word alignment -------------------------------------------------------------------------------------------------
def test_ref_tokens_split_hyphen_and_keep_marks_on_last_word():
    toks = K.ref_tokens("Dầu ô-liu, rất tốt.")
    assert [w for w, _ in toks] == ["dầu", "ô", "liu", "rất", "tốt"]
    assert dict(enumerate(m for _, m in toks)) == {0: "", 1: "", 2: ",", 3: "", 4: "."}


def test_alignment_maps_reference_boundary_despite_asr_errors():
    ref = K.norm_words("one two three four. five six seven eight")
    asr = K.norm_words("one two tree four five six seven eight")        # 'three' misheard
    pairs = K.align(ref, asr)
    assert K.cut_after(3, pairs, len(ref), len(asr)) == 4               # cut after the 4th word in ASR positions
    assert K.cut_after(1, pairs, len(ref), len(asr)) == 2


def test_alignment_interpolates_over_unmatched_reference_word():
    ref = ["a", "b", "c", "d", "e", "f"]
    asr = ["a", "x", "y", "f"]                    # b..e unmatched
    pairs = K.align(ref, asr)
    assert pairs == {0: 0, 5: 3}
    assert K.ref_pos_to_asr(2, pairs, 6, 4) == 1 or K.ref_pos_to_asr(2, pairs, 6, 4) == 2


def test_bite_alignment_mutant_is_detected(monkeypatch):
    """Mutant: map by raw index (no alignment). An inserted ASR word then shifts the cut and the check must see it."""
    ref = K.norm_words("a b c d e f g h")
    asr = K.norm_words("a ins b c d e f g h")
    assert K.cut_after(3, K.align(ref, asr), len(ref), len(asr)) == 5
    monkeypatch.setattr(K, "align", lambda r, a: {i: i for i in range(min(len(r), len(a)))})
    assert K.cut_after(3, K.align(ref, asr), len(ref), len(asr)) == 4      # mutant gives a different (wrong) answer


# ---- sentence splitting at . ? ! ------------------------------------------------------------------------------------
def test_split_at_marks_only_sentence_final_marks_and_never_after_last_word():
    labels = ["", ",", ".", "", "?", "", "!", "", "."]
    assert K.split_at_marks(labels) == [3, 5, 7]       # comma ignored; last word's '.' is not a boundary
    assert K.mark_positions(labels, ",") == [2]
    assert K.mark_positions(labels, ".") == [3, 9]


def test_bite_split_mutant_is_detected(monkeypatch):
    """Mutant: treat ',' as a sentence mark. The comma-only input must then change from no boundary to boundaries."""
    labels = ["", ",", "", ","]
    assert K.split_at_marks(labels) == []
    monkeypatch.setattr(K, "SENT_MARKS", ".?!,")
    assert K.split_at_marks(labels) == [2]


def test_normalisation_strips_case_and_marks_keeps_apostrophe():
    assert K.norm_words("Don't  stop, (really)!") == ["don't", "stop", "really"]
    assert K.norm_words("Привет, мир.") == ["привет", "мир"]


# ---- F1 / matching ---------------------------------------------------------------------------------------------------
def test_match_count_is_one_to_one_within_tolerance():
    assert K.match_count([10, 11], [10], 1) == 1                    # one reference cannot be claimed twice
    assert K.match_count([10], [12], 1) == 0
    assert K.match_count([10], [12], 2) == 1


def test_tally_f1():
    t = K.Tally()
    t.add(3, 6, 4)
    d = t.as_dict()
    assert d["p"] == 0.5 and d["r"] == 0.75 and d["f1"] == 0.6


def test_bucket_scoring_ignores_predictions_claimed_by_other_buckets():
    # references: 10 (in bucket), 30 (not in bucket); predictions at 10 and 30
    tp, npred, nref = K.score_bucket([10, 30], [10, 30], [10], 1)
    assert (tp, npred, nref) == (1, 1, 1)


# ---- sliding windows ---------------------------------------------------------------------------------------------------
def test_windows_64_step_32_cover_everything():
    assert K.windows(10) == [(0, 10)]
    w = K.windows(150)
    assert w[0] == (0, 64) and w[1] == (32, 96) and w[-1][1] == 150
    covered = set()
    for s, e in w:
        covered |= set(range(s, e))
    assert covered == set(range(150))


def test_merge_takes_label_from_most_central_window():
    n = 100
    wins = K.windows(n)
    per = [[f"w{k}"] * (e - s) for k, (s, e) in enumerate(wins)]
    merged = K.merge_windows(n, wins, per)
    assert len(merged) == n and None not in merged
    assert merged[0] == "w0" and merged[5] == "w0"                    # first window keeps its left edge
    assert merged[40] == "w0" or merged[40] == "w1"
    assert merged[n - 1] == f"w{len(wins) - 1}"                       # last window keeps its right edge
    assert merged[50] == "w1"                                         # word 50 is central in window (32, 96)


# ---- never read v5test-* -----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("bad", ["v5test-vi-longform-v3", "v5test-en-longform", "v5dev-vi-longform", "v5dev-vi-longform-v2",
                                 "../v5test-ru-longform-v3", "v5dev-vi-longform-v3/../v5test-vi-longform-v3"])
def test_only_dev_v3_sets_are_accepted(bad):
    with pytest.raises(ValueError):
        D.assert_dev_only(bad)


@pytest.mark.parametrize("ok", ["v5dev-vi-longform-v3", "v5dev-en-l2vi-longform-v3", "v5dev-ru-longform-v3", "v5dev-en-longform-v3"])
def test_dev_v3_sets_pass(ok):
    D.assert_dev_only(ok)


def test_bite_guard_mutant_is_detected(monkeypatch):
    """Mutant: a guard that accepts everything would let a v5test set through; the dev-only tests above would then fail."""
    with pytest.raises(ValueError):
        D.assert_dev_only("v5test-vi-longform-v3")
    monkeypatch.setattr(D, "DEV_ID_RE", __import__("re").compile(r".*"))
    D.assert_dev_only("v5test-vi-longform-v3")             # no error: this is what the real guard prevents


def test_run_files_point_at_dev_sets_only():
    for lang, path in D.RUNS.items():
        assert "v5test" not in str(path) and f"b015v3_runs_{lang}" in path.name


def test_source_never_mentions_test_sets_outside_guards():
    """No code file of the survey may build a path with 'v5test' (the guard regex and these tests are the only mentions)."""
    here = Path(__file__).resolve().parents[1]
    for f in here.glob("*.py"):
        for line in f.read_text(encoding="utf-8").splitlines():
            if "v5test" in line:
                assert line.lstrip().startswith(("#", '"""')) or "never" in line or "rejected" in line or "only" in line, (f.name, line)
