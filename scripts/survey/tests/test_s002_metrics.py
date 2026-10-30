"""S-002: pooled error rates, paired bootstrap, analysis comparisons."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s002_analyze as A  # noqa: E402
import s002_common as C  # noqa: E402


def test_edit_distance_and_count_errors():
    assert C.edit_distance(["a", "b", "c"], ["a", "x", "c"]) == 1
    assert C.edit_distance([], ["a"]) == 1 and C.edit_distance(["a"], []) == 1
    assert C.count_errors("tôi đi học", "tôi học") == {"ref_words": 3, "errors": 1, "ref_chars": 8, "char_errors": 2}


def test_pooled_wer_is_not_the_average_of_sentences():
    # sentence 1: 1 error in 1 word (100%); sentence 2: 1 error in 99 words (~1%)
    pooled = C.pooled_rate([1, 1], [1, 99])
    assert pooled == 2 / 100
    assert pooled != (1.0 + 1 / 99) / 2


def test_bootstrap_identical_systems_centred_on_zero():
    rows = [{"errors": e, "ref_words": 10} for e in (0, 1, 2, 3, 1, 0, 2, 4)]
    result = C.paired_bootstrap(len(rows), lambda idx: A.wer_of(rows, idx) - A.wer_of(rows, idx))
    assert result["point"] == 0 and result["ci_low"] == 0 and result["ci_high"] == 0
    assert not result["excludes_zero"]


def test_bootstrap_same_seed_same_result_other_seed_differs():
    values = [0.1, 0.5, 0.2, 0.9, 0.4, 0.7, 0.3, 0.6]
    stat = lambda idx: sum(values[i] for i in idx) / len(idx)  # noqa: E731
    first = C.paired_bootstrap(len(values), stat, seed=7)
    second = C.paired_bootstrap(len(values), stat, seed=7)
    third = C.paired_bootstrap(len(values), stat, seed=8)
    assert first == second
    assert first["mean_of_rounds"] != third["mean_of_rounds"]


def test_bootstrap_interval_contains_zero_for_symmetric_noise():
    values = [1, -1, 1, -1, 1, -1, 1, -1, 2, -2]
    result = C.paired_bootstrap(len(values), lambda idx: sum(values[i] for i in idx) / len(idx))
    assert result["ci_low"] < 0 < result["ci_high"]


def _asr_row(model, clip_id, errors, words, language="vi"):
    return {"dataset_id": C.MAIN_DATASET, "language": language, "model": model, "clip_id": clip_id,
            "errors": errors, "ref_words": words}


def test_asr_compare_is_paired_on_clips():
    """Default is exactly 1 error better on every clip, but clips differ wildly in length and error count. A paired
    bootstrap sees a stable difference (narrow interval, excludes 0); independent resampling of the two systems would
    give a wide interval that contains 0."""
    rows = []
    for i in range(40):
        words = 5 + 15 * (i % 2)
        errors = 1 + 6 * (i % 4)
        rows.append(_asr_row("phowhisper_small_ct2", f"c{i:02d}", errors, words))
        rows.append(_asr_row("zipformer_vi", f"c{i:02d}", errors - 1, words))
    result = A.asr_compare(rows, "vi")["phowhisper_small_ct2"]
    assert result["clips"] == 40
    assert result["point"] < 0 and result["excludes_zero"]
    assert result["ci_high"] < 0
    assert (result["ci_high"] - result["ci_low"]) < 0.05          # an unpaired bootstrap gives ~0.47 here and includes 0


def _mt_row(model, form, clip_id, comet, hypothesis="abc", reference="abd"):
    return {"dataset_id": C.MAIN_DATASET, "direction": "vi-en", "model": model, "source_form": form,
            "clip_id": clip_id, "comet": comet, "hypothesis": hypothesis, "reference_translation": reference}


def test_paired_comet_difference_is_paired():
    rows = []
    for i in range(30):
        base = 0.2 + 0.025 * i                                             # clips differ a lot ...
        rows.append(_mt_row("envit5", "a", f"c{i:02d}", base + 0.01))      # ... but A is always +0.01
        rows.append(_mt_row("opus_mt", "a", f"c{i:02d}", base))
    result = A.paired_mt(rows, C.MAIN_DATASET, "vi-en", ("envit5", "a"), ("opus_mt", "a"), "comet")
    assert abs(result["point"] - 0.01) < 1e-9
    assert result["ci_high"] - result["ci_low"] < 1e-6
    assert result["excludes_zero"]


def test_chrf_corpus_matches_sacrebleu():
    from sacrebleu.metrics import CHRF
    pairs = [("the cat sat", "the cat sat down"), ("a dog", "a dog ran")]
    rows = [{"hypothesis": h, "reference_translation": r} for h, r in pairs]
    ours = A.chrf_corpus(np.array([A.chrf_stats(r) for r in rows]))
    reference = CHRF(word_order=2).corpus_score([h for h, _ in pairs], [[r for _, r in pairs]]).score
    assert abs(ours - reference) < 1e-9


def test_decide_rule_steps():
    better = {"point": -0.02, "excludes_zero": True}
    assert A.decide("asr", "d", "a", "WER", better, True, 1, 2, 10, 20)[:2] == ("d", 3)
    worse = {"point": 0.02, "excludes_zero": True}
    assert A.decide("asr", "d", "a", "WER", worse, True, 1, 2, 10, 20)[:2] == ("a", 3)
    tie = {"point": 0.001, "excludes_zero": False}
    assert A.decide("asr", "d", "a", "WER", tie, True, 2, 1, 10, 20)[:2] == ("a", 4)
    assert A.decide("asr", "d", "a", "WER", tie, True, 1, 1, 30, 20)[:2] == ("a", 5)
