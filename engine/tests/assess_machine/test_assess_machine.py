"""assess_machine (E-008): bảng quyết định A6/A7, luồng assess, PUT tier, hồ sơ hỏng, ghi nguyên tử, đồng thời."""
from __future__ import annotations

import json
import os
import threading

import pytest
from am_support import Rig, clip, hardware, pack

from workflows.assess_machine.adapters import ProfileStore
from workflows.assess_machine.entities import (
    MACHINE_PROFILE_KEYS,
    advice_for,
    aggregate_measurements,
    choose_tier,
    pack_fingerprint,
    tuning_for_tier,
)
from am_support import make_config


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path)


def measured(rtf, finalize, translate) -> dict:
    return {"asr_rtf": rtf, "finalize_ms": finalize, "translate_ms": translate}


# ---- A6: ngưỡng, mỗi ngưỡng một cặp biên ----

@pytest.mark.parametrize("m,expected", [
    (measured(0.3, 1000, 300), "recommended"),
    (measured(1.0, 1000, 300), "recommended"),
    (measured(0.3, 1001, 300), "minimum"),
    (measured(0.3, 1000, 301), "minimum"),
    (measured(1.01, 1000, 300), "below_minimum"),
    (measured(0.3, 1500, 500), "minimum"),
    (measured(1.0, 1500, 500), "minimum"),
    (measured(0.3, 1501, 500), "below_minimum"),
    (measured(0.3, 1500, 501), "below_minimum"),
    (measured(0.3, 1501, 301), "below_minimum"),
    (measured(0.0, 0, 0), "recommended"),
])
def test_choose_tier_decision_table(rig, m, expected):
    assert choose_tier(m, rig.config) == expected


def test_thresholds_in_configs_are_the_numbers_of_table_7_2_and_rtf_is_the_orchestrators(rig):
    c = rig.config
    assert (c.finalize_recommended_max_ms, c.translate_recommended_max_ms) == (1000, 300)
    assert (c.finalize_minimum_max_ms, c.translate_minimum_max_ms) == (1500, 500)
    assert (c.rtf_recommended_max, c.rtf_minimum_max) == (1.0, 1.0)


def test_aggregate_takes_the_worse_clip_per_measure():
    clips = [clip("vi", 0.4, 900, 100), clip("en", 0.2, 1200, 90)]
    assert aggregate_measurements(clips) == {"asr_rtf": 0.4, "finalize_ms": 1200, "translate_ms": 100}
    with pytest.raises(ValueError):
        aggregate_measurements([])


# ---- A7: lời khuyên ----

def advice(tier="recommended", m=None, **hw):
    return advice_for(tier, m or measured(0.3, 800, 200), hardware(**hw), make_config("x"))


def test_second_stick_advice_only_for_one_stick_at_or_below_8192():
    assert "add_second_ram_stick" in advice(ram_stick_count=1, ram_total_mb=8192)
    assert "add_second_ram_stick" not in advice(ram_stick_count=1, ram_total_mb=8193)
    assert "add_second_ram_stick" not in advice(ram_stick_count=2, ram_total_mb=8192)
    assert "add_second_ram_stick" not in advice(ram_stick_count=None, ram_total_mb=8192)


def test_light_mode_advice_only_for_minimum_within_twenty_percent_of_1500():
    near = measured(0.3, 1200, 400)
    assert "use_light_mode" in advice("minimum", near)
    assert "use_light_mode" in advice("minimum", measured(0.3, 1500, 400))
    assert "use_light_mode" not in advice("minimum", measured(0.3, 1199, 400))
    assert "use_light_mode" not in advice("recommended", near)
    assert "use_light_mode" not in advice("below_minimum", near)
    assert "use_light_mode" not in advice("minimum", None)


def test_unsupported_advice_for_below_minimum_missing_avx2_or_ram_under_4096():
    assert "machine_unsupported" in advice("below_minimum")
    assert "machine_unsupported" in advice(cpu_has_avx2=False)
    assert "machine_unsupported" in advice(ram_total_mb=4095)
    assert "machine_unsupported" not in advice(ram_total_mb=4096)
    assert "machine_unsupported" not in advice("minimum")


def test_plug_in_advice_only_on_battery():
    assert advice(power_source="battery") == ["plug_in_power"]
    assert advice(power_source="ac") == [] and advice(power_source="unknown") == []


def test_advice_order_follows_the_contract_declaration():
    got = advice("minimum", measured(0.3, 1400, 400), ram_stick_count=1, ram_total_mb=3000, power_source="battery")
    assert got == ["add_second_ram_stick", "use_light_mode", "machine_unsupported", "plug_in_power"]


# ---- A5/A6: số luồng ----

@pytest.mark.parametrize("tier,logical,expected", [
    ("below_minimum", 12, (1, 1, False, 500, 1500)),
    ("minimum", 12, (1, 2, True, 500, 1500)),
    ("recommended", 12, (1, 2, True, 300, 800)),
    ("recommended", 3, (1, 2, True, 300, 800)),
    ("recommended", 2, (1, 1, True, 300, 800)),
    ("minimum", 1, (1, 1, True, 500, 1500)),
])
def test_tuning_for_tier_respects_the_machine_thread_limits(rig, tier, logical, expected):
    t = tuning_for_tier(tier, logical, rig.config)
    assert (t["asr_threads"], t["mt_threads"], t["partials_enabled"], t["partial_interval_min_ms"], t["partial_interval_max_ms"]) == expected


def test_mt_threads_never_exceed_the_cap_from_the_configs(tmp_path):
    rig = Rig(tmp_path, tiers={
        "below_minimum": {"partials_enabled": False, "partial_interval_min_ms": 1, "partial_interval_max_ms": 2, "asr_threads_max": 9, "mt_threads_max": 9},
        "minimum": {"partials_enabled": True, "partial_interval_min_ms": 1, "partial_interval_max_ms": 2, "asr_threads_max": 9, "mt_threads_max": 9},
        "recommended": {"partials_enabled": True, "partial_interval_min_ms": 1, "partial_interval_max_ms": 2, "asr_threads_max": 9, "mt_threads_max": 9},
    })
    assert tuning_for_tier("minimum", 12, rig.config)["mt_threads"] == 3
    assert tuning_for_tier("minimum", 12, rig.config)["asr_threads"] == 1
    assert tuning_for_tier("minimum", 4, rig.config)["mt_threads"] == 3
    assert tuning_for_tier("minimum", 3, rig.config)["mt_threads"] == 2


# ---- A2: dấu vân tay ----

def test_fingerprint_is_order_independent_size_sensitive_and_ignores_failed_packs():
    a, b = pack("a", size=10), pack("b", size=20)
    assert pack_fingerprint([a, b]) == pack_fingerprint([b, a])
    assert pack_fingerprint([a, b]) != pack_fingerprint([a, pack("b", size=21)])
    assert pack_fingerprint([a, b]) != pack_fingerprint([a, pack("b", version="1.0.1", size=20)])
    assert pack_fingerprint([a, b]) == pack_fingerprint([a, b, pack("c", integrity="failed")])
    assert pack_fingerprint([a, b]) != pack_fingerprint([a, b, pack("c", integrity="not_verified")])
    assert len(pack_fingerprint([])) == 64


# ---- A3: assess ----

def test_first_assess_calibrates_once_saves_applies_and_returns_a_contract_profile(rig):
    profile = rig.assess_ok()
    assert list(profile) == list(MACHINE_PROFILE_KEYS)
    assert rig.ports.count("calibrate") == 1 and rig.ports.count("apply") == 1
    assert rig.ports.calls == ["hardware", "packs", "calibrate", "apply"]
    assert rig.ports.applied == [profile]
    assert json.load(open(rig.path, encoding="utf-8")) == profile
    assert profile["tier"] == "recommended" and profile["tier_source"] == "calibration"
    assert profile["measurements"] == {"asr_rtf": 0.5, "finalize_ms": 800, "translate_ms": 200}
    assert profile["calibrated_wall_ms"] == rig.clock.now and len(profile["pack_fingerprint"]) == 64


def test_calibration_request_uses_the_calibration_tier_tuning_for_this_machine(rig):
    rig.ports.hw = hardware(cpu_logical_threads=2)
    rig.assess_ok()
    assert rig.ports.calibration_requests == [{"tuning": {
        "asr_threads": 1, "mt_threads": 1, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500,
    }}]


def test_second_assess_with_matching_fingerprint_does_not_calibrate_but_still_applies(rig):
    first = rig.assess_ok()
    second = rig.assess_ok()
    assert second == first
    assert rig.ports.count("calibrate") == 1 and rig.ports.count("apply") == 2
    assert rig.ports.applied == [first, first]


def test_changed_pack_set_calibrates_again(rig):
    first = rig.assess_ok()
    rig.ports.packs = [pack(), pack("mt-x", size=5)]
    second = rig.assess_ok()
    assert rig.ports.count("calibrate") == 2
    assert second["pack_fingerprint"] != first["pack_fingerprint"]


def test_force_recalibration_calibrates_again_even_with_matching_fingerprint(rig):
    rig.assess_ok()
    rig.ports.clips = [clip("vi", 0.5, 1200, 400), clip("en", 0.5, 1100, 100)]
    forced = rig.assess_ok(force=True)
    assert rig.ports.count("calibrate") == 2
    assert forced["tier"] == "minimum" and forced["measurements"]["finalize_ms"] == 1200
    assert rig.assess_ok() == forced and rig.ports.count("calibrate") == 2


@pytest.mark.parametrize("content", [b"{not json", b"[]", b"{}", b"", json.dumps({"tier": "minimum"}).encode()])
def test_a_corrupt_profile_file_counts_as_missing(rig, content):
    os.makedirs(os.path.dirname(rig.path))
    with open(rig.path, "wb") as f:
        f.write(content)
    assert rig.router.get_profile()[0] == 404
    profile = rig.assess_ok()
    assert rig.ports.count("calibrate") == 1
    assert json.load(open(rig.path, encoding="utf-8")) == profile


def test_a_wrongly_typed_stored_profile_is_not_trusted(rig):
    profile = rig.assess_ok()
    for mutate in (
        lambda p: p.update(tier="ultra"), lambda p: p.update(advice=["bogus"]), lambda p: p.update(calibrated_wall_ms="x"),
        lambda p: p["tuning"].update(asr_threads="1"), lambda p: p.update(extra=1), lambda p: p.pop("measurements"),
    ):
        broken = json.loads(json.dumps(profile))
        mutate(broken)
        rig.store.write_atomic(broken)
        assert rig.router.get_profile()[0] == 404


def test_missing_avx2_skips_calibration_and_returns_the_lowest_tier(rig):
    rig.ports.hw = hardware(cpu_has_avx2=False)
    profile = rig.assess_ok()
    assert rig.ports.count("calibrate") == 0 and rig.ports.count("apply") == 1
    assert profile["tier"] == "below_minimum" and profile["tier_source"] == "calibration" and profile["measurements"] is None
    assert profile["tuning"]["partials_enabled"] is False and "machine_unsupported" in profile["advice"]


def test_advice_and_tuning_in_the_stored_profile_follow_the_hardware(tmp_path):
    rig = Rig(tmp_path)
    rig.ports.hw = hardware(ram_stick_count=1, ram_total_mb=8000, power_source="battery", cpu_logical_threads=4)
    rig.ports.clips = [clip("vi", 0.5, 1300, 400), clip("en", 0.4, 900, 100)]
    profile = rig.assess_ok()
    assert profile["tier"] == "minimum" and profile["tuning"]["mt_threads"] == 2
    assert profile["advice"] == ["add_second_ram_stick", "use_light_mode", "plug_in_power"]


def test_assess_events_tier_chosen_once_with_no_text_and_none_on_reuse(rig):
    rig.assess_ok()
    rig.assess_ok()
    chosen = [e for e in rig.log.events if e["event"] == "tier_chosen"]
    assert len(chosen) == 1 and chosen[0]["stage"] == "machine" and chosen[0]["detail"] == "tier=recommended;source=calibration"
    assert all("text" not in e for e in rig.log.events)


# ---- lỗi cổng ra ----

def test_calibration_pack_missing_is_passed_through_as_404_and_nothing_is_saved_or_applied(rig):
    body = {"code": "ERR_PACK_MISSING", "message": "m", "details": None}
    rig.ports.calibration_result = lambda: (404, body)
    assert rig.assess() == (404, body)
    assert not os.path.exists(rig.path) and rig.ports.applied == []


def test_calibration_conflict_is_passed_through_as_409(rig):
    body = {"code": "ERR_CONFLICT", "message": "m", "details": None}
    rig.ports.calibration_result = lambda: (409, body)
    assert rig.assess() == (409, body)


def test_calibration_clip_invalid_is_passed_through_as_422_with_the_clip_name_only(rig):
    """Hợp đồng 1.2.0 nhãn 422 của run_assessment (trước đó thành 500). Test cũ khóa '422 -> 500' đã đổi theo hợp đồng."""
    body = {"code": "ERR_PACK_INVALID", "message": "calibration clip is not usable", "details": "cal_vi.wav: expected 16000 Hz"}
    rig.ports.calibration_result = lambda: (422, body)
    assert rig.assess() == (422, body)
    assert not os.path.exists(rig.path) and rig.ports.applied == []


@pytest.mark.parametrize("label", [500, 503])
def test_other_port_labels_become_500(rig, label):
    rig.ports.calibration_result = lambda: (label, {"code": "ERR_PACK_INVALID", "message": "m", "details": None})
    got, body = rig.assess()
    assert got == 500 and body["code"] == "ERR_INTERNAL" and set(body) == {"code", "message", "details"}
    assert not os.path.exists(rig.path)


def test_hardware_or_pack_listing_failure_is_500(rig):
    rig.ports.hardware_result = lambda: (500, {"code": "ERR_INTERNAL", "message": "m", "details": None})
    assert rig.assess()[0] == 500
    rig.ports.hardware_result = lambda: (200, hardware())
    rig.ports.packs_result = lambda: (500, {"code": "ERR_INTERNAL", "message": "m", "details": None})
    assert rig.assess()[0] == 500 and rig.router.get_profile()[0] == 500


def test_apply_failure_is_500(rig):
    rig.ports.apply_result = lambda: (400, {"code": "ERR_VALIDATION", "message": "m", "details": None})
    assert rig.assess()[0] == 500


@pytest.mark.parametrize("payload", [{}, {"force_recalibration": 1}, {"force_recalibration": None}, {"force_recalibration": False, "x": 1}, [], None, "x"])
def test_assessment_request_shape_is_validated(rig, payload):
    label, body = rig.router.run_assessment(payload)
    assert label == 400 and body["code"] == "ERR_VALIDATION"
    assert rig.ports.calls == []


# ---- đồng thời ----

def test_two_concurrent_assess_calls_one_calibrates_the_other_gets_409(rig):
    rig.ports.calibration_release.clear()
    results = []
    first = threading.Thread(target=lambda: results.append(("first", rig.assess())))
    first.start()
    assert rig.ports.calibration_entered.wait(5)
    second_label, second_body = rig.assess()
    third_label, _ = rig.set_tier("minimum")
    rig.ports.calibration_release.set()
    first.join(10)
    assert second_label == 409 and second_body["code"] == "ERR_CONFLICT" and third_label == 409
    assert results[0][1][0] == 200 and rig.ports.count("calibrate") == 1
    assert rig.assess()[0] == 200  # khóa đã nhả


def test_get_profile_is_not_blocked_by_a_running_assessment(rig):
    rig.assess_ok()
    rig.ports.calibration_release.clear()
    rig.ports.calibration_entered.clear()
    thread = threading.Thread(target=lambda: rig.assess(force=True))
    thread.start()
    assert rig.ports.calibration_entered.wait(5)
    assert rig.router.get_profile()[0] == 200
    rig.ports.calibration_release.set()
    thread.join(10)


# ---- A4: GET /machine/profile ----

def test_get_profile_404_until_assessed_then_200_and_never_applies(rig):
    label, body = rig.router.get_profile()
    assert label == 404 and body["code"] == "ERR_NOT_FOUND"
    profile = rig.assess_ok()
    applied = rig.ports.count("apply")
    assert rig.router.get_profile() == (200, profile)
    assert rig.ports.count("apply") == applied
    rig.ports.packs = [pack(size=1)]
    assert rig.router.get_profile()[0] == 404


# ---- A8: PUT /machine/tier ----

def test_set_tier_without_a_profile_is_409(rig):
    label, body = rig.set_tier("minimum")
    assert label == 409 and body["code"] == "ERR_CONFLICT" and rig.ports.applied == []


def test_set_tier_with_stale_fingerprint_is_409(rig):
    rig.assess_ok()
    rig.ports.packs = [pack(size=2)]
    assert rig.set_tier("minimum")[0] == 409


def test_manual_tier_keeps_measurements_and_fingerprint_and_applies_and_saves(rig):
    base = rig.assess_ok()
    label, manual = rig.set_tier("below_minimum")
    assert label == 200
    assert manual["tier"] == "below_minimum" and manual["tier_source"] == "manual"
    assert manual["measurements"] == base["measurements"] and manual["pack_fingerprint"] == base["pack_fingerprint"]
    assert manual["calibrated_wall_ms"] == base["calibrated_wall_ms"]
    assert manual["tuning"] == tuning_for_tier("below_minimum", 12, rig.config)
    assert rig.ports.applied[-1] == manual and json.load(open(rig.path, encoding="utf-8")) == manual
    assert rig.ports.count("calibrate") == 1
    chosen = [e for e in rig.log.events if e["event"] == "tier_chosen"]
    assert chosen[-1]["detail"] == "tier=below_minimum;source=manual"
    # lần assess sau (khởi động lại) dùng lại hồ sơ tay, không hiệu chuẩn
    assert rig.assess_ok() == manual and rig.ports.count("calibrate") == 1


def test_clearing_the_manual_choice_returns_to_the_calibrated_tier(rig):
    base = rig.assess_ok()
    rig.set_tier("below_minimum")
    label, back = rig.set_tier(None)
    assert label == 200 and back == base
    assert rig.ports.applied[-1] == back and json.load(open(rig.path, encoding="utf-8")) == base


def test_clearing_when_already_calibrated_returns_the_same_profile(rig):
    base = rig.assess_ok()
    assert rig.set_tier(None) == (200, base)


def test_clearing_recomputes_the_tier_from_kept_measurements(rig):
    rig.ports.clips = [clip("vi", 0.5, 1300, 400), clip("en", 0.4, 900, 100)]
    base = rig.assess_ok()
    assert base["tier"] == "minimum"
    rig.set_tier("recommended")
    assert rig.set_tier(None)[1] == base


def test_clearing_without_measurements_is_409(rig):
    rig.ports.hw = hardware(cpu_has_avx2=False)
    rig.assess_ok()
    assert rig.set_tier("minimum")[1]["measurements"] is None
    assert rig.set_tier(None)[0] == 409


@pytest.mark.parametrize("payload", [{}, {"tier": "ultra"}, {"tier": 1}, {"tier": "minimum", "x": 1}, {"tier": ""}, None, []])
def test_tier_choice_shape_is_validated(rig, payload):
    rig.assess_ok()
    label, body = rig.router.set_tier(payload)
    assert label == 400 and body["code"] == "ERR_VALIDATION"


# ---- A1: ghi nguyên tử ----

def test_write_atomic_failure_keeps_the_old_file_and_leaves_no_temp_file(tmp_path, monkeypatch):
    path = tmp_path / "d" / "machine_profile.json"
    store = ProfileStore(str(path))
    store.write_atomic({"v": 1})
    monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("disk")))
    with pytest.raises(OSError):
        store.write_atomic({"v": 2})
    monkeypatch.undo()
    assert json.loads(path.read_text(encoding="utf-8")) == {"v": 1}
    assert [p.name for p in path.parent.iterdir()] == ["machine_profile.json"]


def test_write_failure_midway_leaves_no_partial_file(tmp_path, monkeypatch):
    path = tmp_path / "machine_profile.json"
    store = ProfileStore(str(path))
    monkeypatch.setattr(os, "fsync", lambda fd: (_ for _ in ()).throw(OSError("full")))
    with pytest.raises(OSError):
        store.write_atomic({"v": 1})
    monkeypatch.undo()
    assert list(tmp_path.iterdir()) == []


def test_assess_with_an_unwritable_profile_is_500_and_not_applied(rig, monkeypatch):
    monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("disk")))
    label, body = rig.assess()
    monkeypatch.undo()
    assert label == 500 and body["code"] == "ERR_INTERNAL" and rig.ports.applied == []
    assert not os.path.exists(rig.path)


def test_the_profile_file_is_utf8_json_with_exactly_the_contract_keys(rig):
    rig.assess_ok()
    raw = open(rig.path, "rb").read()
    assert list(json.loads(raw.decode("utf-8"))) == list(MACHINE_PROFILE_KEYS)
