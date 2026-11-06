"""E-012 (hợp đồng 1.3.0): hồ sơ hiệu chuẩn below_minimum được đo lại đúng một lần, giữ mức cao hơn."""
from __future__ import annotations

import os

import pytest
from am_support import Rig, clip, pack

SLOW = [clip("vi", rtf=2.0, finalize=4000, translate=900), clip("en", rtf=2.0, finalize=4000, translate=900)]
OK = [clip("vi"), clip("en")]  # recommended
MID = [clip("vi", rtf=0.5, finalize=1300, translate=400), clip("en", rtf=0.5, finalize=1300, translate=400)]  # minimum


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


def _first_below(rig):
    rig.ports.clips = SLOW
    assert rig.assess_ok()["tier"] == "below_minimum"
    assert rig.ports.count("calibrate") == 1


def test_below_then_remeasure_recommended_keeps_the_new_profile(rig):
    _first_below(rig)
    rig.ports.clips = OK
    profile = rig.assess_ok()
    assert profile["tier"] == "recommended" and rig.ports.count("calibrate") == 2
    assert rig.store.read()["tier"] == "recommended" and rig.ports.applied[-1]["tier"] == "recommended"
    rig.assess_ok()
    assert rig.ports.count("calibrate") == 2  # hồ sơ recommended dùng lại


def test_below_remeasured_still_below_marks_and_never_measures_again(rig):
    _first_below(rig)
    assert rig.assess_ok()["tier"] == "below_minimum" and rig.ports.count("calibrate") == 2
    rig.assess_ok()
    rig.assess_ok()
    assert rig.ports.count("calibrate") == 2


def test_remeasure_failure_keeps_the_old_profile_and_does_not_mark(rig):
    _first_below(rig)
    good = rig.ports.calibration_result
    rig.ports.calibration_result = lambda: (404, {"code": "ERR_PACK_MISSING", "message": "m", "details": "cal_vi.wav"})
    before = rig.store.read()
    assert rig.assess_ok() == before and rig.ports.applied[-1] == before
    assert not os.path.exists(rig.path + rig.config.remeasure_marker_suffix)
    rig.ports.calibration_result = good
    rig.ports.clips = OK
    assert rig.assess_ok()["tier"] == "recommended"  # lần sau thử lại


def _raise_runtime():
    raise RuntimeError("calibration port exploded")


@pytest.mark.parametrize("broken", [
    lambda: (200, {"tuning": {}, "clips": "not-a-list"}),              # malformed result (ValueError)
    lambda: (200, {"tuning": {}, "clips": []}),                        # no clips (ValueError)
    lambda: (200, {"tuning": {}, "clips": [{"language": "vi"}]}),      # clip with wrong shape (ValueError)
    lambda: (500, {"code": "ERR_INTERNAL", "message": "m", "details": "d"}),
    _raise_runtime,                                                    # unexpected error outside PortFailure/ValueError
], ids=["clips-not-list", "no-clips", "bad-clip", "label-500", "runtime-error"])
def test_remeasure_failing_in_any_other_way_keeps_the_old_profile_not_500(rig, broken):
    """E-015 N-2: only 404/409/422 used to be survivable; any other failure of the re-measure must keep the stored profile."""
    _first_below(rig)
    good = rig.ports.calibration_result
    rig.ports.calibration_result = broken
    before = rig.store.read()
    assert rig.assess_ok() == before and rig.ports.applied[-1] == before
    assert not os.path.exists(rig.path + rig.config.remeasure_marker_suffix)
    rig.ports.calibration_result = good
    rig.ports.clips = OK
    assert rig.assess_ok()["tier"] == "recommended"  # next time it retries


@pytest.mark.parametrize("tier_clips,tier", [(MID, "minimum"), (OK, "recommended")])
def test_minimum_and_recommended_are_not_remeasured(rig, tier_clips, tier):
    rig.ports.clips = tier_clips
    assert rig.assess_ok()["tier"] == tier
    rig.assess_ok()
    assert rig.ports.count("calibrate") == 1


def test_manual_profile_is_not_remeasured(rig):
    rig.ports.clips = OK
    rig.assess_ok()
    assert rig.set_tier("below_minimum")[0] == 200
    rig.assess_ok()
    assert rig.ports.count("calibrate") == 1


def test_changed_fingerprint_makes_the_old_marker_irrelevant(rig):
    _first_below(rig)
    rig.assess_ok()  # đo lại, đánh dấu
    assert rig.ports.count("calibrate") == 2
    rig.ports.packs = [pack(version="2.0.0")]  # đổi bộ gói -> hồ sơ cũ không hợp lệ, hiệu chuẩn mới
    rig.assess_ok()
    assert rig.ports.count("calibrate") == 3
    rig.assess_ok()  # below, fingerprint mới chưa đánh dấu -> đo lại một lần
    assert rig.ports.count("calibrate") == 4
    rig.assess_ok()
    assert rig.ports.count("calibrate") == 4


def test_corrupt_marker_means_not_remeasured_and_profile_shape_is_unchanged(rig):
    _first_below(rig)
    assert set(rig.store.read()) == {"tier", "tier_source", "tuning", "measurements", "advice", "calibrated_wall_ms", "pack_fingerprint"}
    with open(rig.path + rig.config.remeasure_marker_suffix, "w", encoding="utf-8") as f:
        f.write("{not json")
    rig.assess_ok()
    assert rig.ports.count("calibrate") == 2


def test_tier_chosen_logs_the_final_tier_only_with_existing_event_names(rig):
    _first_below(rig)
    rig.ports.clips = OK
    rig.assess_ok()
    events = [e for e in rig.log.events if e["event"] == "tier_chosen"]
    assert [e["detail"] for e in events] == ["tier=below_minimum;source=calibration", "tier=recommended;source=calibration"]
