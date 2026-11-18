"""D-3: ngưỡng chốt câu theo ngôn ngữ của đoạn hiệu chuẩn (bảng ghi đè trong configs.toml); mỗi đoạn theo ngưỡng của nó, máy lấy mức thấp nhất."""
from __future__ import annotations

import pytest
from am_support import Rig, clip, hardware, make_config

from workflows.assess_machine import adapters
from workflows.assess_machine.entities import AssessMachineConfig, advice_for, choose_tier, choose_tier_for_clips


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


def tier_of(rig, vi_finalize, en_finalize) -> str:
    rig.ports.clips = [clip("vi", 0.3, vi_finalize, 100), clip("en", 0.3, en_finalize, 100)]
    return rig.assess_ok()["tier"]


def test_configs_hold_the_approved_english_override_and_keep_the_general_thresholds(rig):
    row = rig.config.finalize_overrides["en"]
    assert (row.finalize_recommended_max_ms, row.finalize_minimum_max_ms) == (1500, 2500)
    assert (rig.config.finalize_recommended_max_ms, rig.config.finalize_minimum_max_ms) == (1000, 1500)
    assert set(rig.config.finalize_overrides) == {"en"}


def test_english_1200_with_vietnamese_600_is_recommended(rig):
    assert tier_of(rig, 600, 1200) == "recommended"


def test_english_boundaries(rig):
    assert tier_of(rig, 600, 1500) == "recommended"


def test_english_1800_is_minimum(tmp_path):
    assert tier_of(Rig(tmp_path), 600, 1800) == "minimum"


def test_english_2600_is_below_minimum(tmp_path):
    assert tier_of(Rig(tmp_path), 600, 2600) == "below_minimum"


def test_english_2500_is_still_minimum(tmp_path):
    assert tier_of(Rig(tmp_path), 600, 2500) == "minimum"


def test_vietnamese_1200_keeps_the_general_threshold_even_when_english_is_good(tmp_path):
    assert tier_of(Rig(tmp_path), 1200, 500) == "minimum"


def test_machine_tier_is_the_lowest_tier_among_clips_not_the_highest(tmp_path):
    # en tốt (recommended), vi 1600 > 1500 (below_minimum) -> below_minimum; lấy mức cao nhất sẽ cho recommended.
    assert tier_of(Rig(tmp_path), 1600, 500) == "below_minimum"


def test_language_without_an_override_uses_the_general_thresholds(rig):
    assert choose_tier(clip("de", 0.3, 1200, 100), rig.config, "de") == "minimum"
    assert choose_tier(clip("en", 0.3, 1200, 100), rig.config, "en") == "recommended"
    assert choose_tier(clip("en", 0.3, 1200, 100), rig.config) == "minimum"  # không báo ngôn ngữ = ngưỡng chung


def test_translate_and_rtf_keep_the_general_thresholds_for_every_clip(rig):
    assert choose_tier(clip("en", 0.3, 800, 301), rig.config, "en") == "minimum"
    assert choose_tier(clip("en", 1.01, 800, 100), rig.config, "en") == "below_minimum"
    assert choose_tier(clip("en", 0.3, 800, 501), rig.config, "en") == "below_minimum"


def test_light_mode_advice_follows_the_decisive_clips_own_threshold(rig):
    # en 2100 ms: minimum, và 2100 >= 2500 * 0.8 = 2000 -> use_light_mode; theo ngưỡng chung 1500 cũng đủ, nên thêm ca en 1700 (minimum, 1700 < 2000).
    rig.ports.clips = [clip("vi", 0.3, 600, 100), clip("en", 0.3, 2100, 100)]
    assert "use_light_mode" in rig.assess_ok()["advice"]


def test_light_mode_not_advised_when_english_minimum_is_far_below_its_own_threshold(tmp_path):
    rig = Rig(tmp_path)
    rig.ports.clips = [clip("vi", 0.3, 600, 100), clip("en", 0.3, 1700, 100)]
    profile = rig.assess_ok()
    assert profile["tier"] == "minimum" and "use_light_mode" not in profile["advice"]


def test_measurements_are_recorded_as_before_worst_per_metric(rig):
    rig.ports.clips = [clip("vi", 0.2, 600, 90), clip("en", 0.4, 1200, 100)]
    assert rig.assess_ok()["measurements"] == {"asr_rtf": 0.4, "finalize_ms": 1200, "translate_ms": 100}


def test_choose_tier_for_clips_returns_the_decisive_clips_minimum_threshold(rig):
    tier, minimum_max = choose_tier_for_clips([clip("vi", 0.3, 600, 100), clip("en", 0.3, 1800, 100)], rig.config)
    assert (tier, minimum_max) == ("minimum", 2500)
    tier, minimum_max = choose_tier_for_clips([clip("vi", 0.3, 1400, 100), clip("en", 0.3, 1800, 100)], rig.config)
    assert (tier, minimum_max) == ("minimum", 1500)  # cả hai minimum: đoạn sát ngưỡng hơn (vi 1400/1500) quyết định
    with pytest.raises(ValueError):
        choose_tier_for_clips([], rig.config)


def test_advice_for_uses_the_given_minimum_threshold(rig):
    m = {"asr_rtf": 0.3, "finalize_ms": 1400, "translate_ms": 100}
    assert "use_light_mode" in advice_for("minimum", m, hardware(), rig.config)
    assert "use_light_mode" not in advice_for("minimum", m, hardware(), rig.config, 2500)


# ---- nạp cấu hình ----

def _values(**changes) -> dict:
    values = adapters.read_workflow_configs()
    values.update(changes)
    return values


@pytest.mark.parametrize("bad", [
    {"en": {"finalize_recommended_max_ms": 1500}},
    {"en": {"finalize_recommended_max_ms": 1500, "finalize_minimum_max_ms": 2500, "x": 1}},
    {"en": {"finalize_recommended_max_ms": "1500", "finalize_minimum_max_ms": 2500}},
    {"en": {"finalize_recommended_max_ms": 1500.0, "finalize_minimum_max_ms": 2500}},
    {"en": {"finalize_recommended_max_ms": True, "finalize_minimum_max_ms": 2500}},
    {"en": {"finalize_recommended_max_ms": 0, "finalize_minimum_max_ms": 2500}},
    {"en": {"finalize_recommended_max_ms": 3000, "finalize_minimum_max_ms": 2500}},
    {"en": 1500},
    {"": {"finalize_recommended_max_ms": 1500, "finalize_minimum_max_ms": 2500}},
    [],
    "en",
])
def test_a_bad_override_table_is_a_value_error_at_load_time(bad):
    with pytest.raises(ValueError):
        AssessMachineConfig.from_values("x", _values(finalize_overrides=bad))


def test_a_missing_override_table_is_a_value_error_at_load_time():
    values = adapters.read_workflow_configs()
    del values["finalize_overrides"]
    with pytest.raises(ValueError):
        AssessMachineConfig.from_values("x", values)


def test_an_empty_override_table_means_general_thresholds_everywhere(tmp_path):
    rig = Rig(tmp_path, finalize_overrides={})
    rig.ports.clips = [clip("vi", 0.3, 600, 100), clip("en", 0.3, 1200, 100)]
    assert rig.assess_ok()["tier"] == "minimum"
    assert make_config("x", finalize_overrides={}).finalize_overrides == {}


# ---- bỏ mức tay quay về đúng mức hiệu chuẩn theo ngưỡng từng đoạn ----

def test_clearing_a_manual_tier_returns_to_the_english_decided_calibrated_tier(tmp_path):
    rig = Rig(tmp_path)
    rig.ports.clips = [clip("vi", 0.3, 600, 100), clip("en", 0.3, 1200, 100)]
    base = rig.assess_ok()
    assert base["tier"] == "recommended"
    rig.set_tier("below_minimum")
    assert rig.set_tier(None) == (200, base)  # tính lại theo ngưỡng chung sẽ cho 'minimum'
    rig.ports.clips = [clip("vi", 0.3, 600, 100), clip("en", 0.3, 2352, 100)]
    rig.assess_ok(force=True)
    base = rig.assess_ok()
    assert base["tier"] == "minimum"
    rig.set_tier("recommended")
    rig.set_tier("below_minimum")  # manual -> manual không ghi đè ghi chú
    assert rig.set_tier(None) == (200, base)  # theo ngưỡng chung: below_minimum


def test_without_the_note_clearing_falls_back_to_the_general_thresholds(tmp_path):
    import os

    rig = Rig(tmp_path)
    rig.ports.clips = [clip("vi", 0.3, 600, 100), clip("en", 0.3, 1200, 100)]
    rig.assess_ok()
    rig.set_tier("below_minimum")
    os.unlink(rig.path + rig.config.calibrated_note_suffix)
    assert rig.set_tier(None)[1]["tier"] == "minimum"


def test_a_note_from_another_calibration_is_not_used(tmp_path):
    rig = Rig(tmp_path)
    rig.ports.clips = [clip("vi", 0.3, 600, 100), clip("en", 0.3, 1200, 100)]
    rig.assess_ok()
    rig.set_tier("below_minimum")
    rig.ports.clips = [clip("vi", 0.3, 600, 100), clip("en", 0.3, 2000, 100)]
    other = rig.assess_ok(force=True)  # hiệu chuẩn mới, mức calibration; ghi chú cũ không khớp
    rig.set_tier("recommended")  # ghi chú mới được ghi từ hồ sơ mới
    assert rig.set_tier(None) == (200, other)


@pytest.mark.parametrize("suffix", ["", ".remeasured"])
def test_the_note_suffix_must_be_non_empty_and_differ_from_the_marker_suffix(suffix):
    with pytest.raises(ValueError):
        AssessMachineConfig.from_values("x", _values(calibrated_note_suffix=suffix))
