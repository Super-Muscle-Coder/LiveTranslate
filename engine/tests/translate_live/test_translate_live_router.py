from __future__ import annotations

import pytest
from tl_support import (
    SESSION_ID,
    Harness,
    capture_notice,
    final,
    mic_source,
    partial,
    profile,
    session_request,
    tuning,
)


def test_idle_state():
    assert Harness().state() == {"active": False, "current": None}


def test_returned_state_is_a_copy():
    h = Harness()
    h.ready()
    h.start_ok()
    state = h.state()
    state["current"]["tier"] = "tampered"
    state["current"]["direction"]["source_lang"] = "zz"
    assert h.state()["current"]["tier"] == "minimum" and h.state()["current"]["direction"]["source_lang"] == "vi"
    h.stop()


def test_apply_profile_replaces_the_stored_profile():
    h = Harness()
    h.ready()
    assert h.router.apply_profile(profile(tier="recommended", tuning=tuning(partials_enabled=False))) == (200, None)
    started = h.start_ok()
    assert started["tier"] == "recommended" and started["partials_enabled"] is False
    assert h.ports.payloads["begin_recognition"][0]["tuning"]["partials_enabled"] is False
    h.stop()


def _profile_mutations():
    return [
        lambda p: p.pop("advice"),
        lambda p: p.update(extra=1),
        lambda p: p.update(tier="great"),
        lambda p: p.update(tier_source="guess"),
        lambda p: p.update(advice=["buy_a_new_pc"]),
        lambda p: p.update(advice="use_light_mode"),
        lambda p: p.update(calibrated_wall_ms="now"),
        lambda p: p.update(pack_fingerprint=None),
        lambda p: p.update(measurements={"asr_rtf": 0.5}),
        lambda p: p.update(measurements={"asr_rtf": "fast", "finalize_ms": 1, "translate_ms": 2}),
        lambda p: p["tuning"].pop("mt_threads"),
        lambda p: p["tuning"].update(partials_enabled="yes"),
        lambda p: p["tuning"].update(asr_threads=True),
    ]


@pytest.mark.parametrize("mutate", _profile_mutations())
def test_apply_profile_rejects_bad_shapes_with_400(mutate):
    h = Harness()
    bad = profile()
    mutate(bad)
    label, body = h.router.apply_profile(bad)
    assert label == 400 and body["code"] == "ERR_VALIDATION"
    assert h.start()[0] == 503


def test_apply_profile_accepts_measurements_and_manual_tier():
    h = Harness()
    ok = profile(tier_source="manual", measurements={"asr_rtf": 0.4, "finalize_ms": 120, "translate_ms": 300}, advice=["use_light_mode"])
    assert h.router.apply_profile(ok) == (200, None)


def _request_mutations():
    return [
        lambda r: r.pop("log_text"),
        lambda r: r.update(extra=1),
        lambda r: r.update(log_text=1),
        lambda r: r["direction"].update(target_lang="english"),
        lambda r: r["direction"].pop("source_lang"),
        lambda r: r["source"].update(kind="stream"),
        lambda r: r["source"].update(realtime_factor=2.0),                 # micro luôn 1.0
        lambda r: r["source"].update(file_path="C:\\x.wav"),                # micro không có tệp
        lambda r: r["source"].update(device_name=5),
        lambda r: r["source"].pop("host_api"),
        lambda r: r.update(source="microphone"),
    ]


@pytest.mark.parametrize("mutate", _request_mutations())
def test_start_session_rejects_bad_shapes_with_400_and_touches_nothing(mutate):
    h = Harness()
    h.ready()
    bad = session_request(source=mic_source())
    mutate(bad)
    label, body = h.router.start_session(bad)
    assert label == 400 and body["code"] == "ERR_VALIDATION"
    assert h.timeline.entries == []


def test_start_session_does_not_accept_a_tuning_field():
    h = Harness()
    h.ready()
    request = {**session_request(), "tuning": tuning()}
    assert h.router.start_session(request)[0] == 400


@pytest.mark.parametrize("call, build, mutate", [
    ("on_partial_segment", lambda: partial(SESSION_ID), lambda p: p.pop("update_index")),
    ("on_partial_segment", lambda: partial(SESSION_ID), lambda p: p.update(extra=1)),
    ("on_partial_segment", lambda: partial(SESSION_ID), lambda p: p.update(segment_id=0)),
    ("on_partial_segment", lambda: partial(SESSION_ID), lambda p: p.update(text=None)),
    ("on_partial_segment", lambda: partial(SESSION_ID), lambda p: p.update(stable_prefix_chars=-1)),
    ("on_partial_segment", lambda: partial(SESSION_ID), lambda p: p.update(session_id="x")),
    ("on_final_segment", lambda: final(SESSION_ID), lambda p: p.pop("forced_cut")),
    ("on_final_segment", lambda: final(SESSION_ID), lambda p: p.update(forced_cut=0)),
    ("on_final_segment", lambda: final(SESSION_ID), lambda p: p.update(end_stream_ms=-3)),
    ("on_final_segment", lambda: final(SESSION_ID), lambda p: p.update(language="vie")),
    ("on_capture_notice", lambda: capture_notice(SESSION_ID, "mic_lost"), lambda p: p.update(code="boom")),
    ("on_capture_notice", lambda: capture_notice(SESSION_ID, "mic_lost"), lambda p: p.update(stream_ms=None)),
    ("on_capture_notice", lambda: capture_notice(SESSION_ID, "mic_lost"), lambda p: p.update(detail=3)),
    ("on_recognition_failure", lambda: {"session_id": SESSION_ID, "detail": None, "stream_ms": None}, lambda p: p.update(detail=3)),
    ("on_recognition_failure", lambda: {"session_id": SESSION_ID, "detail": None, "stream_ms": None}, lambda p: p.update(stream_ms=-1)),
    ("on_recognition_failure", lambda: {"session_id": SESSION_ID, "detail": None, "stream_ms": None}, lambda p: p.pop("stream_ms")),
])
def test_malformed_events_are_value_errors(call, build, mutate):
    h = Harness()
    h.ready()
    h.start_ok()
    payload = build()
    mutate(payload)
    with pytest.raises(ValueError):
        getattr(h.router, call)(payload)
    assert h.ports.items == []
    h.stop()


def test_recognition_failure_with_null_stream_position_is_accepted():
    h = Harness()
    h.ready()
    h.start_ok()
    assert h.router.on_recognition_failure({"session_id": SESSION_ID, "detail": None, "stream_ms": None}) == (200, None)
    h.wait_inactive()
    assert h.stop()[1]["ended_reason"] == "error"


def test_route_with_a_missing_key_is_an_internal_error_and_rolls_back():
    h = Harness()
    h.ready()
    del h.ports.route["asr_pack"]
    label, body = h.start()
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    assert h.log.open_session is None and h.state()["active"] is False


def test_route_extra_keys_are_ignored_and_not_forwarded():
    h = Harness()
    h.ready()
    h.ports.route["surprise"] = 1
    h.ports.route["asr_pack"]["surprise"] = 2
    h.ports.route["mt_hops"][0]["pack"]["surprise"] = 3
    h.start_ok()
    assert "surprise" not in h.ports.payloads["begin_recognition"][0]["asr_pack"]
    assert "surprise" not in h.ports.payloads["begin_translation"][0]["targets"][0]["hops"][0]["pack"]
    h.stop()
