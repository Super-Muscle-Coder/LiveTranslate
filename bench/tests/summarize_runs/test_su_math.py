"""Phần toán thuần của summarize_runs: tổng lỗi / tổng từ, bootstrap ghép cặp, phân vị tuyến tính, đọc session_start.detail."""
from __future__ import annotations

import pytest
from su_support import load_summarize_config

from workflows.summarize_runs.entities import (
    ClipMean,
    Interval,
    paired_bootstrap,
    parse_session_detail,
    percentile_linear,
    quality_metrics,
)

CONFIG = load_summarize_config()


def clip(clip_id: str, speaker: str = "a", words: float = 10, errors: float = 0, chrf=None, comet=None,
         terms_total: float = 0, terms_correct: float = 0) -> ClipMean:
    return ClipMean(clip_id, speaker, words, errors, words * 5, errors * 5, chrf, comet, terms_total, terms_correct)


def bootstrap(config, baseline, rounds=1000, seed=7) -> dict[str, Interval]:
    return paired_bootstrap({c.clip_id: c for c in config}, {c.clip_id: c for c in baseline}, rounds, seed, 2.5, 97.5)


# ---------------------------------------------------------------- tổng lỗi / tổng từ
def test_wer_is_total_errors_over_total_words_not_the_mean_of_per_clip_rates():
    short_perfect = clip("short", words=2, errors=0)
    long_wrong = clip("long", words=20, errors=10)
    metrics = quality_metrics([short_perfect, long_wrong])
    assert metrics["wer"] == pytest.approx(10 / 22)                 # trung bình theo câu sẽ ra (0 + 0,5) / 2 = 0,25
    assert metrics["wer"] != pytest.approx(0.25)
    assert metrics["cer"] == pytest.approx(50 / 110)


def test_chrf_comet_are_means_over_clips_with_scores_and_terms_are_a_ratio():
    clips = [clip("a", chrf=60.0, comet=0.8, terms_total=2, terms_correct=1), clip("b", chrf=None, comet=None),
             clip("c", chrf=40.0, comet=0.6, terms_total=3, terms_correct=3)]
    metrics = quality_metrics(clips)
    assert metrics["chrf"] == pytest.approx(50.0) and metrics["comet"] == pytest.approx(0.7)
    assert metrics["terms"] == pytest.approx(4 / 5)


def test_metrics_without_a_denominator_are_none():
    metrics = quality_metrics([clip("silent", words=0, errors=0)])
    assert metrics["wer"] is None and metrics["cer"] is None and metrics["terms"] is None
    assert metrics["chrf"] is None and metrics["comet"] is None


# ---------------------------------------------------------------- bootstrap ghép cặp
def test_two_identical_configurations_have_a_zero_width_interval_centered_on_zero():
    clips = [clip(f"c{i}", "a" if i % 2 else "b", errors=i % 4, chrf=50.0 + i, comet=0.5 + i / 100) for i in range(20)]
    result = bootstrap(clips, clips)
    for metric in ("wer", "cer", "chrf", "comet"):
        interval = result[metric]
        assert (interval.difference, interval.low, interval.high) == (0.0, 0.0, 0.0), metric
        assert not interval.excludes_zero


def test_a_clearly_better_configuration_has_an_interval_that_excludes_zero():
    baseline = [clip(f"c{i}", "a" if i % 2 else "b", errors=3 + (i % 3)) for i in range(40)]
    better = [clip(f"c{i}", "a" if i % 2 else "b", errors=i % 2) for i in range(40)]
    wer = bootstrap(better, baseline)["wer"]
    assert wer.excludes_zero and wer.high < 0 and wer.difference < 0


def test_only_common_clips_are_compared():
    config = [clip("shared", errors=0), clip("only_config", errors=10)]
    baseline = [clip("shared", errors=0), clip("only_baseline", errors=10)]
    wer = bootstrap(config, baseline)["wer"]
    assert (wer.difference, wer.low, wer.high) == (0.0, 0.0, 0.0)


def test_the_number_of_clips_per_speaker_is_preserved_in_every_resample():
    # Người nói A có đúng 1 đoạn, nơi cấu hình có 5 lỗi; B có 9 đoạn giống hệt nhau. Nếu giữ số đoạn theo người nói thì đoạn của A
    # luôn được lấy đúng một lần mỗi vòng: hiệu số WER luôn bằng 5 / 100 và khoảng không chứa 0. Lấy mẫu gộp sẽ có vòng không lấy
    # đoạn của A (xác suất khoảng 35%) nên khoảng chứa 0.
    config = [clip("a0", "a", errors=5)] + [clip(f"b{i}", "b", errors=0) for i in range(9)]
    baseline = [clip("a0", "a", errors=0)] + [clip(f"b{i}", "b", errors=0) for i in range(9)]
    wer = bootstrap(config, baseline, rounds=2000)["wer"]
    assert wer.low == pytest.approx(0.05) and wer.high == pytest.approx(0.05)
    assert wer.excludes_zero


def test_resampling_is_paired_the_same_clips_are_drawn_for_both_sides():
    # cấu hình tệ hơn nền đúng 1 lỗi trên MỖI đoạn: nếu hai bên lấy mẫu riêng, hiệu số sẽ dao động; ghép cặp thì mọi vòng đều = 1 / 10.
    config = [clip(f"c{i}", errors=(i % 5) + 1) for i in range(30)]
    baseline = [clip(f"c{i}", errors=(i % 5)) for i in range(30)]
    wer = bootstrap(config, baseline)["wer"]
    assert (wer.low, wer.high) == (pytest.approx(0.1), pytest.approx(0.1))


def test_same_seed_gives_the_same_result_and_another_seed_changes_it():
    config = [clip(f"c{i}", "a" if i % 2 else "b", errors=(i * 7) % 4) for i in range(30)]
    baseline = [clip(f"c{i}", "a" if i % 2 else "b", errors=(i * 5) % 4) for i in range(30)]
    assert bootstrap(config, baseline, seed=11) == bootstrap(config, baseline, seed=11)
    assert bootstrap(config, baseline, seed=11)["wer"] != bootstrap(config, baseline, seed=12)["wer"]


def test_a_metric_that_is_missing_on_either_side_has_no_interval():
    config = [clip("c1", chrf=None, comet=None)]
    baseline = [clip("c1", chrf=50.0, comet=0.5)]
    result = bootstrap(config, baseline)
    assert result["comet"].low is None and result["comet"].difference is None and not result["comet"].excludes_zero


def test_no_common_clip_gives_empty_intervals():
    result = bootstrap([clip("a")], [clip("b")])
    assert all(i.low is None for i in result.values())


# ---------------------------------------------------------------- phân vị tuyến tính, đọc detail
def test_percentile_linear():
    values = [0.0, 10.0, 20.0, 30.0, 40.0]
    assert percentile_linear(values, 0) == 0.0 and percentile_linear(values, 100) == 40.0
    assert percentile_linear(values, 50) == 20.0
    assert percentile_linear(values, 2.5) == pytest.approx(1.0)
    assert percentile_linear([5.0], 97.5) == 5.0


def test_session_detail_pairs():
    pairs = parse_session_detail("engine_version=1;asr=a@1,b@2;mt=none;partials=true", ";", "=")
    assert pairs == {"engine_version": "1", "asr": "a@1,b@2", "mt": "none", "partials": "true"}
    assert parse_session_detail(None, ";", "=") == {} and parse_session_detail("garbage", ";", "=") == {}
