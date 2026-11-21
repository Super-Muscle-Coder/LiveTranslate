"""S-023 tests: no models, no real data. 'bite' tests break a function on purpose to show the check is not vacuous."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vad_sweep as V  # noqa: E402

UTTS = [{"start_ms": 0, "end_ms": 4000, "gap_before_ms": 0},
        {"start_ms": 4250, "end_ms": 9000, "gap_before_ms": 250},
        {"start_ms": 9000, "end_ms": 12000, "gap_before_ms": 0}]


def test_internal_cut_counter_counts_only_mid_sentence():
    # 6000 is inside utt 2 (4250..9000), 4100 is in the gap, 3900 within 300 ms of the edge of utt 1, 8800 within edge of utt 2
    assert V.internal_cut_count([6000, 4100, 3900, 8800], UTTS) == 1
    assert V.internal_cut_count([1000, 6000, 10500], UTTS) == 3


def test_bite_internal_counter_mutant_is_detected(monkeypatch):
    """Mutant: ignore the edge margin (edge=0) -> a cut 100 ms before the sentence end would count; the real counter must not."""
    cuts = [3900]
    assert V.internal_cut_count(cuts, UTTS) == 0
    assert V.internal_cut_count(cuts, UTTS, edge=0) == 1          # the mutant differs, so the check above bites


def test_match_is_one_to_one_and_respects_tolerance():
    assert V.match_cuts([4000, 4100], [4000]) == [(0, 0)]          # second cut cannot claim the same reference
    assert V.match_cuts([4600], [4000]) == []                      # 600 ms > 500
    assert V.match_cuts([4500], [4000]) == [(0, 0)]


def test_acc_counts_and_gap_buckets():
    a = V.Acc()
    segs = [(0.0, 4.0), (4.25, 6.0), (6.2, 9.0), (9.0, 12.0)]       # cuts 4000 (hit), 6000 (mid), 9000 (hit)
    a.add_clip(segs, UTTS, 12.0)
    r = a.result(450)
    assert r["cuts"] == 3 and r["tp"] == 2 and r["ref_boundaries"] == 2 and r["mid_sentence_cuts"] == 1
    assert r["fragment_rate_lt_1_5s"] == 0.0
    assert r["f1_by_gap"]["250"]["r"] == 1.0 and r["f1_by_gap"]["0"]["r"] == 1.0
    assert abs(r["cuts_per_min"] - 15.0) < 1e-6


def test_bite_fragment_rate():
    a = V.Acc()
    a.add_clip([(0.0, 1.0), (1.2, 5.0)], UTTS[:2], 5.0)
    assert a.result(450)["fragment_rate_lt_1_5s"] == 0.5


def test_dev_only_guard_in_sweep_path():
    import data_prep as D
    import pytest
    with pytest.raises(ValueError):
        D.assert_dev_only("v5test-vi-longform-v3")
