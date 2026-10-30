"""E-009b (hợp đồng 1.2.0) cho translate_live: session_started.log_text, session_stopped, get_packs_in_use,
hồ sơ máy áp dụng từ phiên sau, câu rỗng trong hiệu chuẩn, và engine replay-web (run_web_file_session)."""
from __future__ import annotations

import threading
import time

import pytest
from test_translate_live_calibration import Rig
from tl_support import (
    SESSION_ID,
    Harness,
    capture_notice,
    file_request,
    final,
    pack_dict,
    profile,
    route_dict,
    tuning,
    wait_until,
)

VI_EN = {"source_lang": "vi", "target_lang": "en"}
EN_DE = {"source_lang": "en", "target_lang": "de"}


def web_order(**overrides) -> dict:
    return {"session": file_request(), "ui_wait_ms": 5000, "ui_linger_ms": 0, **overrides}


def pivot_route() -> dict:
    route = route_dict(VI_EN)
    route["direction"] = {"source_lang": "vi", "target_lang": "de"}
    route["pivot_used"] = True
    route["mt_hops"] = [
        {"hop_direction": VI_EN, "pack": pack_dict("mt-vi-en", "mt", "ct2_seq2seq", [VI_EN])},
        {"hop_direction": EN_DE, "pack": pack_dict("mt-en-de", "mt", "ct2_seq2seq", [EN_DE])},
    ]
    return route


# ---------------------------------------------------------------- A12 log_text của session_started

@pytest.mark.parametrize("log_text", [True, False])
def test_session_started_carries_the_log_text_of_the_request_at_start_and_in_current(log_text):
    h = Harness()
    h.ready()
    started = h.start_ok(log_text=log_text)
    assert started["log_text"] is log_text
    assert h.state() == {"active": True, "current": started}
    assert list(started)[-1] == "log_text"
    h.stop()


# ---------------------------------------------------------------- A7 session_stopped

def _run_and_stop(h: Harness, *, final_text="xin chào."):
    h.ready()
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1, final_text))
    return h.stop()


def test_session_stopped_comes_after_the_last_translation_and_before_stop_returns():
    h = Harness()
    gate = threading.Event()
    h.ports.overrides["translate_sentence"] = lambda p: (gate.wait(5), (200, {
        "session_id": p["session_id"], "segment_id": p["segment_id"], "target_lang": "en", "text": "T:" + p["text"]}))[1]
    h.ready()
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1))
    threading.Timer(0.3, gate.set).start()
    started = time.monotonic()
    label, summary = h.stop()
    assert label == 200 and summary["translated_segment_count"] == 1
    publishes = [e for e in h.timeline.entries if e[0] == "publish"]
    names = [e[1] for e in publishes]
    assert names.index("translation") < names.index("notice:session_stopped"), names
    assert names.count("notice:session_stopped") == 1 and names[-1] == "notice:session_stopped"
    assert time.monotonic() - started >= 0.25
    log = h.timeline.names({"port", "log", "publish"})
    assert log.index("notice:session_stopped") < log.index("session_end") < log.index("end_session")


def test_session_stopped_notice_shape_and_stream_ms_of_the_last_chunk():
    h = Harness()
    h.ports.chunks_total = 100
    _run_and_stop(h)
    (notice,) = [n for n in h.ports.notices if n["code"] == "session_stopped"]
    assert notice == {"session_id": SESSION_ID, "level": "info", "code": "session_stopped", "detail": None,
                      "stream_ms": 99 * h.config.chunk_ms}


def test_stream_ms_is_null_when_no_chunk_was_processed():
    h = Harness()
    h.ports.chunks_total = 0
    _run_and_stop(h)
    (notice,) = [n for n in h.ports.notices if n["code"] == "session_stopped"]
    assert notice["stream_ms"] is None


def test_two_concurrent_stops_announce_once():
    h = Harness()
    h.ready()
    h.start_ok()
    results = []
    threads = [threading.Thread(target=lambda: results.append(h.stop())) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert [r[0] for r in results].count(200) >= 1
    assert h.ports.notice_codes().count("session_stopped") == 1


def test_no_session_stopped_when_the_source_ends():
    h = Harness()
    h.ready()
    h.start_ok()
    h.router.on_capture_notice(capture_notice(SESSION_ID, "source_ended", None, 9000))
    h.wait_inactive()
    assert "session_stopped" not in h.ports.notice_codes()
    assert h.stop()[1]["ended_reason"] == "source_ended"
    assert "session_stopped" not in h.ports.notice_codes()


def test_no_session_stopped_when_the_session_fails():
    h = Harness()
    h.ports.overrides["translate_sentence"] = lambda p: (500, {"code": "ERR_INTERNAL", "message": "m", "details": None})
    h.ready()
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1))
    h.wait_inactive()
    assert "translation_failed" in h.ports.notice_codes() and "session_stopped" not in h.ports.notice_codes()


def test_a_failing_notice_port_does_not_stop_the_stop_from_finishing():
    h = Harness()
    h.ports.publish_notice = lambda payload: (_ for _ in ()).throw(OSError("ws gone"))
    h.ready()
    h.start_ok()
    label, summary = h.stop()
    assert label == 200 and summary["ended_reason"] == "user_stop"


# ---------------------------------------------------------------- A11 get_packs_in_use

def test_packs_in_use_is_empty_without_a_session():
    h = Harness()
    assert h.router.get_packs_in_use() == (200, {"pack_ids": []})


def test_packs_in_use_lists_vad_asr_and_the_mt_pack_while_the_session_runs_and_nothing_after():
    h = Harness()
    h.ready()
    h.start_ok()
    assert h.router.get_packs_in_use() == (200, {"pack_ids": ["asr-test", "mt-test", "vad-test"]})
    h.stop()
    assert h.router.get_packs_in_use() == (200, {"pack_ids": []})


def test_packs_in_use_includes_every_mt_hop_of_a_pivot_route():
    h = Harness()
    h.ports.route = pivot_route()
    h.ready()
    h.start_ok(direction={"source_lang": "vi", "target_lang": "de"})
    assert h.router.get_packs_in_use()[1]["pack_ids"] == ["asr-test", "mt-en-de", "mt-vi-en", "vad-test"]
    h.stop()


def test_packs_in_use_has_no_mt_pack_for_a_same_language_session():
    h = Harness(mt=False)
    h.ready()
    h.start_ok()
    assert h.router.get_packs_in_use()[1]["pack_ids"] == ["asr-test", "vad-test"]
    h.stop()


def test_packs_in_use_stays_until_the_stop_finishes_and_is_clear_after_source_ended():
    h = Harness()
    h.ready()
    h.start_ok()
    seen = []
    h.ports.overrides["end_recognition"] = lambda p: (seen.append(h.router.get_packs_in_use()[1]["pack_ids"]), (200, None))[1]
    h.router.on_capture_notice(capture_notice(SESSION_ID, "source_ended", None, 9000))
    h.wait_inactive()
    assert seen == [["asr-test", "mt-test", "vad-test"]]
    assert h.router.get_packs_in_use()[1]["pack_ids"] == []


def test_a_session_that_fails_to_start_leaves_no_packs_in_use():
    h = Harness()
    h.ports.overrides["start_capture"] = lambda p: (424, {"code": "ERR_DEVICE_UNAVAILABLE", "message": "m", "details": None})
    h.ready()
    assert h.start()[0] == 424
    assert h.router.get_packs_in_use()[1]["pack_ids"] == []


def test_packs_in_use_covers_a_running_calibration_and_is_clear_afterwards():
    rig = Rig()
    seen = []
    original = rig.ports.overrides["start_capture"]

    def spy(payload):
        seen.append(rig.router.get_packs_in_use()[1]["pack_ids"])
        return original(payload)

    rig.ports.overrides["start_capture"] = spy
    rig.calibrate_ok()
    for thread in rig.deliveries:
        thread.join()
    assert seen and all(ids == ["asr-test", "mt-test", "vad-test"] for ids in seen), seen
    assert rig.router.get_packs_in_use() == (200, {"pack_ids": []})


# ---------------------------------------------------------------- A10 hồ sơ áp dụng từ phiên sau

def test_applying_a_profile_mid_session_changes_the_next_session_not_the_running_one():
    h = Harness()
    h.router.apply_profile(profile(tier="minimum", tuning=tuning(asr_threads=1, mt_threads=2)))
    first = h.start_ok()
    assert first["tier"] == "minimum"
    assert h.router.apply_profile(profile(tier="recommended", tuning=tuning(asr_threads=3, mt_threads=4, partials_enabled=False))) == (200, None)
    assert h.state()["current"]["tier"] == "minimum" and h.state()["current"]["partials_enabled"] is True
    assert h.ports.payloads["begin_recognition"][0]["tuning"]["asr_threads"] == 1
    assert h.ports.payloads["begin_translation"][0]["tuning"]["mt_threads"] == 2
    h.stop()
    h.wait_inactive()
    second = h.start_ok()
    assert second["tier"] == "recommended" and second["partials_enabled"] is False
    assert h.ports.payloads["begin_recognition"][1]["tuning"]["asr_threads"] == 3
    assert h.ports.payloads["begin_translation"][1]["tuning"]["mt_threads"] == 4
    h.stop()


# ---------------------------------------------------------------- C2 câu chốt rỗng trong hiệu chuẩn

def test_blank_final_sentences_are_not_counted_and_not_measured():
    rig = Rig()
    rig.script["vi"]["finals"] = [
        (2.0, 1500, "xin chào."), (4.0, 3700, "tạm biệt."), (9.0, 3800, "   "), (9.5, 3900, ""),
    ]
    label, body = rig.calibrate()
    assert label == 422 and body["code"] == "ERR_PACK_INVALID", "chỉ 2 câu có chữ: dưới ngưỡng 3 dù có 4 câu chốt"
    rig2 = Rig()
    rig2.script["vi"]["finals"] = [
        (2.0, 1500, "xin chào."), (4.0, 3700, "tạm biệt."), (6.8, 6000, "cảm ơn."), (99.0, 100, ""), (99.0, 100, " "),
    ]
    result = rig2.calibrate_ok()
    vi = result["clips"][0]
    assert vi["finalize_ms"] == 800, "câu rỗng tới muộn (99 s) không được vào finalize_ms"
    assert rig2.translate_calls[[s for s, lang in rig2.sessions.items() if lang == "vi"][0]] == 3, "câu rỗng không được dịch"


# ---------------------------------------------------------------- R4 engine replay-web

class WebHarness(Harness):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.waits: list = []
        self.result: list = []

    def feed_on_capture(self, *, end=True, texts=("một câu.",)):
        def start_capture(payload):
            def feed():
                sid = payload["session_id"]
                for index, text in enumerate(texts, start=1):
                    self.router.on_final_segment(final(sid, index, text))
                if end:
                    self.router.on_capture_notice(capture_notice(sid, "source_ended", None, 5000))

            threading.Thread(target=feed, name="fake-capture").start()
            return 200, None

        self.ports.overrides["start_capture"] = start_capture

    def run_in_thread(self, order=None):
        def run():
            self.result.append(self.router.run_web_file_session(order or web_order()))

        thread = threading.Thread(target=run, name="replay-web")
        thread.start()
        return thread


def test_the_slot_is_reserved_at_once_while_waiting_for_the_ui():
    h = WebHarness()
    h.ready()
    release = threading.Event()
    h.ports.overrides["wait_for_subscriber"] = lambda p: (release.wait(10), (200, {"client_id": "web-1", "clock_offset_ms": 3}))[1]
    h.feed_on_capture()
    thread = h.run_in_thread()
    wait_until(lambda: h.ports.count("wait_for_subscriber") == 1)
    assert h.start()[0] == 409, "POST /session/start phải 409 trong lúc chờ giao diện"
    assert h.state() == {"active": True, "current": None}
    assert h.router.run_calibration({"tuning": tuning()})[0] == 409
    assert h.ports.count("begin_recognition") == 0, "chưa phát khi chưa có giao diện"
    release.set()
    thread.join(10)
    (label, summary), = h.result
    assert label == 200 and summary["ended_reason"] == "source_ended"
    assert h.state() == {"active": False, "current": None}


def test_the_wait_asks_for_ui_wait_ms_and_the_session_runs_like_run_file_session():
    h = WebHarness()
    h.feed_on_capture(texts=("một câu.", "hai câu."))
    thread = h.run_in_thread(web_order(ui_wait_ms=7000))
    thread.join(10)
    assert h.ports.payloads["wait_for_subscriber"] == [{"timeout_ms": 7000}]
    (label, summary), = h.result
    assert label == 200 and (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert summary["final_segment_count"] == 2 and summary["translated_segment_count"] == 2
    assert "tier=none" in h.log.of("session_start")[0]["detail"]
    assert h.ports.payloads["begin_recognition"][0]["tuning"] == tuning()
    order = h.timeline.names({"port"})
    assert order.index("wait_for_subscriber") < order.index("resolve_route")


def test_no_ui_in_time_is_503_err_not_ready_and_releases_the_slot():
    h = WebHarness()
    h.ready()
    h.ports.overrides["wait_for_subscriber"] = lambda p: (503, {"code": "ERR_NOT_READY", "message": "m", "details": None})
    label, body = h.router.run_web_file_session(web_order())
    assert label == 503 and body["code"] == "ERR_NOT_READY" and body["details"] == "no UI connected within ui_wait_ms"
    assert set(body) == {"code", "message", "details"}
    assert h.state() == {"active": False, "current": None}
    assert h.ports.count("resolve_route") == 0 and h.ports.count("begin_recognition") == 0
    assert h.start()[0] == 200, "chỗ phải được nhả"
    h.stop()


def test_another_port_failure_while_waiting_is_500_not_503():
    h = WebHarness()
    h.ports.overrides["wait_for_subscriber"] = lambda p: (500, {"code": "ERR_INTERNAL", "message": "m", "details": None})
    assert h.router.run_web_file_session(web_order())[0] == 500
    assert h.state()["active"] is False


def test_linger_holds_the_slot_for_ui_linger_ms_after_the_session_ended():
    h = WebHarness()
    h.feed_on_capture()
    sleeps = []

    class Clock:
        def __init__(self):
            self.now = 100.0

        def utc_stamp(self):
            return "20261026T100000"

        def monotonic(self):
            return self.now

        def sleep(self, seconds):
            sleeps.append(seconds)
            self.now += seconds

        def process_cpu(self):
            return 0.0

    from tl_support import SequentialIds
    from workflows.translate_live.routers import TranslateLiveRouter

    h.router = TranslateLiveRouter(h.config, h.log, h.ports, clock=Clock(), id_source=SequentialIds())
    h.ready()
    states = []
    original = Clock.sleep

    def spying_sleep(self, seconds):
        states.append((h.start()[0], h.state()["active"]))
        original(self, seconds)

    Clock.sleep = spying_sleep
    label, summary = h.router.run_web_file_session(web_order(ui_linger_ms=1500))
    assert label == 200 and summary["ended_reason"] == "source_ended"
    assert abs(sum(sleeps) - 1.5) < 1e-6 and states and all(s == (409, True) for s in states)
    assert h.state() == {"active": False, "current": None}


def test_without_linger_there_is_no_sleep():
    h = WebHarness()
    h.feed_on_capture()
    label, _ = h.router.run_web_file_session(web_order(ui_linger_ms=0))
    assert label == 200


def test_post_session_stop_mid_run_ends_it_as_user_stop_with_session_stopped():
    h = WebHarness()
    h.feed_on_capture(end=False)
    thread = h.run_in_thread()
    wait_until(lambda: h.ports.count("start_capture") == 1)
    sid = h.ports.payloads["begin_recognition"][0]["session_id"]
    label, summary = h.router.stop_session({"session_id": sid})
    assert label == 200 and summary["ended_reason"] == "user_stop"
    thread.join(10)
    (got_label, got_summary), = h.result
    assert got_label == 200 and got_summary == summary
    assert h.ports.notice_codes().count("session_stopped") == 1


@pytest.mark.parametrize("mutate", [
    lambda o: {k: v for k, v in o.items() if k != "ui_linger_ms"},
    lambda o: {**o, "extra": 1},
    lambda o: {**o, "ui_wait_ms": 999},
    lambda o: {**o, "ui_wait_ms": 600001},
    lambda o: {**o, "ui_linger_ms": -1},
    lambda o: {**o, "ui_linger_ms": 60001},
    lambda o: {**o, "ui_wait_ms": "5000"},
    lambda o: {**o, "ui_wait_ms": True},
    lambda o: {**o, "ui_linger_ms": 1.5},
    lambda o: {**o, "session": {**file_request(), "extra": 1}},
    lambda o: {**o, "session": {k: v for k, v in file_request().items() if k != "tuning"}},
    lambda o: {**o, "session": {**file_request(), "source": {"kind": "microphone", "device_name": None, "host_api": None,
                                                             "file_path": None, "realtime_factor": 1.0}}},
    lambda o: "not an object",
])
def test_bad_orders_are_400_and_reserve_nothing(mutate):
    h = WebHarness()
    label, body = h.router.run_web_file_session(mutate(web_order()))
    assert label == 400 and body["code"] == "ERR_VALIDATION"
    assert h.ports.count("wait_for_subscriber") == 0 and h.state()["active"] is False


@pytest.mark.parametrize("edge", [{"ui_wait_ms": 1000}, {"ui_wait_ms": 600000}, {"ui_linger_ms": 0}, {"ui_linger_ms": 60000}])
def test_range_edges_are_accepted(edge):
    h = WebHarness()
    h.ports.overrides["wait_for_subscriber"] = lambda p: (503, {"code": "ERR_NOT_READY", "message": "m", "details": None})
    assert h.router.run_web_file_session(web_order(**edge))[0] == 503, "qua kiểm tra miền tới bước chờ"


@pytest.mark.parametrize("failing,label,code", [
    ("resolve_route", 404, "ERR_PACK_MISSING"), ("begin_recognition", 422, "ERR_PACK_INVALID"),
    ("start_capture", 424, "ERR_DEVICE_UNAVAILABLE"),
])
def test_start_failures_keep_their_labels_and_release_the_slot(failing, label, code):
    h = WebHarness()
    h.ports.overrides[failing] = lambda p: (label, {"code": code, "message": "m", "details": None})
    got, body = h.router.run_web_file_session(web_order())
    assert got == label and body["code"] == code
    assert h.state() == {"active": False, "current": None}


def test_a_second_web_file_session_while_one_is_reserved_is_a_programming_error():
    h = WebHarness()
    release = threading.Event()
    h.ports.overrides["wait_for_subscriber"] = lambda p: (release.wait(10), (200, {"client_id": "w", "clock_offset_ms": 0}))[1]
    h.feed_on_capture()
    thread = h.run_in_thread()
    wait_until(lambda: h.ports.count("wait_for_subscriber") == 1)
    with pytest.raises(ValueError):
        h.router.run_web_file_session(web_order())
    release.set()
    thread.join(10)


def test_ctrl_c_while_waiting_for_the_ui_releases_the_slot():
    h = WebHarness()

    def interrupted(payload):
        raise KeyboardInterrupt

    h.ports.overrides["wait_for_subscriber"] = interrupted
    with pytest.raises(KeyboardInterrupt):
        h.router.run_web_file_session(web_order())
    assert h.state()["active"] is False
