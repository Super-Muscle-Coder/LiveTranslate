from __future__ import annotations

import _thread
import threading
import time

import pytest
from tl_support import (
    OTHER_SESSION_ID,
    SESSION_ID,
    VI_VI,
    Harness,
    capture_notice,
    file_request,
    final,
    partial,
    wait_until,
)

PIPELINE = {"port"}


def port_order(h: Harness) -> list[str]:
    return h.timeline.names(PIPELINE)


# ---------------------------------------------------------------- bắt đầu (L3)

def test_start_order_and_session_started_shape():
    h = Harness()
    h.ready()
    started = h.start_ok(log_text=True)
    assert list(started) == ["session_id", "lanes", "active_lane_id", "partials_enabled", "tier", "log_path", "log_text"]
    assert started["lanes"] == [{"lane_id": 1, "source_lang": "vi", "target_langs": ["en"], "pivot_used": False, "ready": True}]
    assert started["active_lane_id"] == 1
    assert started["log_text"] is True
    assert started["session_id"] == SESSION_ID and started["tier"] == "minimum" and started["partials_enabled"] is True
    assert started["log_path"].endswith(SESSION_ID + ".jsonl") 
    assert h.timeline.names({"port", "log"})[:5] == ["resolve_route", "begin_session", "session_start", "begin_translation", "begin_recognition"]
    assert port_order(h) == ["resolve_route", "begin_translation", "begin_recognition", "set_lane_gate", "start_capture"]
    assert h.ports.notice_codes() == ["session_ready"]
    assert h.state() == {"active": True, "current": started}
    assert h.stop()[0] == 200


def test_payloads_given_to_the_other_workflows():
    h = Harness()
    h.ready()
    h.start_ok(log_text=True)
    ports = h.ports
    assert ports.payloads["resolve_route"][0] == {"source_lang": "vi", "target_lang": "en"}
    begin_t = ports.payloads["begin_translation"][0]
    assert set(begin_t) == {"session_id", "lane_id", "targets", "tuning", "log_text"} and begin_t["log_text"] is True
    assert begin_t["lane_id"] == 1 and begin_t["tuning"]["mt_threads"] == 2
    assert begin_t["targets"] == [{"target_lang": "en", "hops": ports.route["mt_hops"]}]
    begin_r = ports.payloads["begin_recognition"][0]
    assert set(begin_r) == {"session_id", "lane_id", "language", "vad_pack", "asr_pack", "punct_pack", "tuning", "log_text"}
    assert begin_r["lane_id"] == 1 and begin_r["language"] == "vi" and begin_r["vad_pack"]["pack_id"] == "vad-test"
    assert ports.payloads["start_capture"][0] == {"session_id": SESSION_ID, "source": {
        "kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0}}
    h.stop()


def test_session_start_detail_begins_with_engine_version_and_has_no_text_or_paths():
    h = Harness()
    h.ready()
    h.start_ok()
    (event,) = h.log.of("session_start")
    assert event["stage"] == "session" and event["session_id"] == SESSION_ID
    detail = event["detail"]
    assert detail.startswith("engine_version=9.9.9-test;")
    assert "app_version=8.8.8-test" in detail and "tier=minimum" in detail
    assert "vad=vad-test@1.0.0" in detail and "asr=asr-test@1.0.0" in detail and "mt=mt-test@1.0.0" in detail
    assert "asr_threads=1" in detail and "mt_threads=2" in detail and "partials=1" in detail
    assert "\\" not in detail and len(detail) <= 200
    h.stop()


def test_session_start_detail_is_cut_to_the_log_limit_but_keeps_engine_version():
    h = Harness(detail_max_chars=60)
    h.ready()
    h.start_ok()
    detail = h.log.of("session_start")[0]["detail"]
    assert detail.startswith("engine_version=9.9.9-test") and len(detail) <= 60
    h.stop()


def test_start_without_profile_is_not_ready():
    h = Harness()
    label, body = h.start()
    assert label == 503 and body["code"] == "ERR_NOT_READY"
    assert h.timeline.entries == []


def test_start_while_a_session_runs_is_a_conflict():
    h = Harness()
    h.ready()
    h.start_ok()
    label, body = h.start()
    assert label == 409 and body["code"] == "ERR_CONFLICT"
    assert h.ports.count("resolve_route") == 1
    h.stop()


@pytest.mark.parametrize("failing, label, code, expected", [
    ("resolve_route", 404, "ERR_PACK_MISSING", ["resolve_route"]),
    ("begin_translation", 422, "ERR_PACK_INVALID", ["resolve_route", "begin_translation"]),
    ("begin_recognition", 422, "ERR_PACK_INVALID", ["resolve_route", "begin_translation", "begin_recognition", "end_translation"]),
    ("start_capture", 424, "ERR_DEVICE_UNAVAILABLE",
     ["resolve_route", "begin_translation", "begin_recognition", "set_lane_gate", "start_capture", "end_recognition", "end_translation"]),
])
def test_a_failing_step_undoes_the_earlier_steps_in_reverse_order(failing, label, code, expected):
    h = Harness()
    h.ready()
    h.ports.overrides[failing] = lambda payload: (label, {"code": code, "message": "x", "details": None})
    got_label, body = h.start()
    assert got_label == label and body["code"] == code
    assert port_order(h) == expected
    if failing != "resolve_route":
        assert h.timeline.names({"log"})[-1] == "end_session" and h.log.open_session is None
        assert h.log.of("session_error")[0]["detail"] == code
    assert h.state() == {"active": False, "current": None}
    assert h.ports.notice_codes() == []
    # phiên kế tiếp bắt đầu được
    h.ports.overrides.clear()
    assert h.start()[0] == 200
    h.stop(h.state()["current"]["session_id"])


def test_a_step_that_raises_is_an_internal_error_and_rolls_back():
    h = Harness()
    h.ready()

    def boom(payload):
        raise RuntimeError("model exploded")

    h.ports.overrides["begin_recognition"] = boom
    label, body = h.start()
    assert label == 500 and body["code"] == "ERR_INTERNAL" and "model exploded" not in str(body)
    assert port_order(h)[-1] == "end_translation" and h.log.open_session is None


# ---------------------------------------------------------------- chế độ chỉ phụ đề (L6)

def test_subtitle_only_never_touches_translation():
    h = Harness(mt=False, direction=VI_VI)
    h.ready()
    started = h.start_ok(direction=VI_VI)
    assert started["lanes"][0]["pivot_used"] is False and started["lanes"][0]["target_langs"] == ["vi"]
    assert h.router.on_partial_segment(partial(SESSION_ID)) == (200, None)
    assert h.router.on_final_segment(final(SESSION_ID, 1)) == (200, None)
    label, summary = h.stop()
    assert label == 200 and summary["translated_segment_count"] == 0 and summary["final_segment_count"] == 1
    names = port_order(h)
    assert not {"begin_translation", "translate_sentence", "end_translation"} & set(names)
    assert h.ports.items_of("translation") == [] and len(h.ports.items_of("source_final")) == 1
    assert h.log.of("session_start")[0]["detail"].count("mt=none") == 1


# ---------------------------------------------------------------- định tuyến (L7, L8)

def test_routing_of_partials_finals_and_translations():
    h = Harness()
    h.ready()
    h.start_ok()
    assert h.router.on_partial_segment(partial(SESSION_ID, 1, "xin", prefix=2, start_ms=500)) == (200, None)
    assert h.router.on_final_segment(final(SESSION_ID, 1, "Xin chào.", 500, 1500)) == (200, None)
    wait_until(lambda: h.ports.items_of("translation"))
    h.stop()
    (p,) = h.ports.items_of("source_partial")
    assert p == {"session_id": SESSION_ID, "lane_id": 1, "kind": "source_partial", "segment_id": 1, "language": "vi", "text": "xin",
                 "stable_prefix_chars": 2, "stream_ms": 500}
    (f,) = h.ports.items_of("source_final")
    assert f["text"] == "Xin chào." and f["stable_prefix_chars"] is None and f["stream_ms"] == 1500
    (t,) = h.ports.items_of("translation")
    assert t == {"session_id": SESSION_ID, "lane_id": 1, "kind": "translation", "segment_id": 1, "language": "en", "text": "T:Xin chào.",
                 "stable_prefix_chars": None, "stream_ms": 1500}
    order = [e for e in h.timeline.entries if e[0] == "publish" and e[1] in ("source_final", "translation")]
    assert [e[1] for e in order] == ["source_final", "translation"]


@pytest.mark.parametrize("code, level", [
    ("source_ended", "info"), ("mic_recovered", "info"), ("mic_silent", "warn"), ("mic_lost", "warn"),
    ("audio_dropped", "warn"), ("low_quality_microphone", "warn"),
])
def test_capture_notices_are_forwarded_with_their_level(code, level):
    h = Harness()
    h.ready()
    h.start_ok()
    assert h.router.on_capture_notice(capture_notice(SESSION_ID, code, "d", 777)) == (200, None)
    notice = next(n for n in h.ports.notices if n["code"] == code)
    assert notice == {"session_id": SESSION_ID, "level": level, "code": code, "detail": "d", "stream_ms": 777}
    h.stop()


def test_events_for_another_session_or_after_the_end_are_conflicts_and_not_published():
    h = Harness()
    h.ready()
    h.start_ok()
    for call, payload in (
        (h.router.on_partial_segment, partial(OTHER_SESSION_ID)),
        (h.router.on_final_segment, final(OTHER_SESSION_ID)),
        (h.router.on_capture_notice, capture_notice(OTHER_SESSION_ID, "mic_lost")),
        (h.router.on_recognition_failure, {"session_id": OTHER_SESSION_ID, "detail": None, "stream_ms": None}),
    ):
        label, body = call(payload)
        assert label == 409 and body["code"] == "ERR_CONFLICT"
    assert h.ports.items == [] and h.ports.notice_codes() == ["session_ready"]
    h.stop()
    before = (len(h.ports.items), len(h.ports.notices))
    assert h.router.on_final_segment(final(SESSION_ID))[0] == 409
    assert h.router.on_partial_segment(partial(SESSION_ID))[0] == 409
    assert h.router.on_capture_notice(capture_notice(SESSION_ID, "mic_lost"))[0] == 409
    assert (len(h.ports.items), len(h.ports.notices)) == before


# ---------------------------------------------------------------- luồng dịch (L5)

def test_slow_translation_never_blocks_recognition_and_loses_no_final():
    h = Harness()
    h.ready()
    delay = 0.03
    count = 25

    def slow(payload):
        time.sleep(delay)
        return 200, {"session_id": payload["session_id"], "segment_id": payload["segment_id"], "target_lang": "en", "text": "T" + str(payload["segment_id"])}

    h.ports.overrides["translate_sentence"] = slow
    h.start_ok()
    started = time.monotonic()
    for segment in range(1, count + 1):
        assert h.router.on_final_segment(final(SESSION_ID, segment, f"câu {segment}.", end_ms=segment * 1000)) == (200, None)
    feeding = time.monotonic() - started
    assert feeding < count * delay / 3, f"on_final_segment blocked on translation ({feeding:.2f}s)"
    label, summary = h.stop()
    assert label == 200
    assert summary["final_segment_count"] == count and summary["translated_segment_count"] == count
    translations = h.ports.items_of("translation")
    assert [t["segment_id"] for t in translations] == list(range(1, count + 1))
    assert [t["stream_ms"] for t in translations] == [s * 1000 for s in range(1, count + 1)]
    requested = [p["segment_id"] for p in h.ports.payloads["translate_sentence"]]
    assert requested == list(range(1, count + 1))


def test_translation_runs_on_its_own_thread():
    h = Harness()
    h.ready()
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1))
    wait_until(lambda: h.ports.count("translate_sentence") == 1)
    h.stop()
    (thread,) = h.ports.threads["translate_sentence"]
    assert thread is not threading.main_thread() and thread.name.startswith("translate-live-mt-")


def test_empty_final_closes_the_sentence_but_is_not_translated_or_counted():
    h = Harness()
    h.ready()
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1, "   "))
    h.router.on_final_segment(final(SESSION_ID, 2, "câu thật."))
    label, summary = h.stop()
    assert [i["segment_id"] for i in h.ports.items_of("source_final")] == [1, 2]
    assert [p["segment_id"] for p in h.ports.payloads["translate_sentence"]] == [2]
    assert summary["final_segment_count"] == 1 and summary["translated_segment_count"] == 1


# ---------------------------------------------------------------- dừng (L4)

def test_stop_order_and_final_sentence_flushed_by_recognition_is_still_translated():
    h = Harness()
    h.ready()
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1, "câu một."))

    def end_recognition(payload):
        # nhận dạng xả câu cuối trên luồng riêng của nó, rồi mới trả về
        worker = threading.Thread(target=lambda: h.router.on_final_segment(final(SESSION_ID, 2, "câu cuối.", end_ms=2500)))
        worker.start()
        worker.join()
        return 200, None

    h.ports.overrides["end_recognition"] = end_recognition
    label, summary = h.stop()
    assert label == 200
    names = port_order(h)
    tail = [n for n in names if n in ("stop_capture", "end_recognition", "end_translation")]
    assert tail == ["stop_capture", "end_recognition", "end_translation"]
    last_translate = max(i for i, n in enumerate(names) if n == "translate_sentence")
    assert names.index("end_translation") > last_translate
    assert [t["segment_id"] for t in h.ports.items_of("translation")] == [1, 2]
    assert summary["final_segment_count"] == 2 and summary["translated_segment_count"] == 2
    log_names = h.timeline.names({"port", "log"})
    assert log_names[-3:] == ["end_translation", "session_end", "end_session"]
    assert h.log.of("session_end")[0]["detail"] == "ended_reason=user_stop"
    assert h.state() == {"active": False, "current": None}


def test_text_arriving_after_recognition_has_ended_is_refused():
    h = Harness()
    h.ready()
    h.start_ok()
    late = {}

    def end_translation(payload):
        late["final"] = h.router.on_final_segment(final(SESSION_ID, 9, "đến muộn."))
        late["partial"] = h.router.on_partial_segment(partial(SESSION_ID, 9))
        late["notice"] = h.router.on_capture_notice(capture_notice(SESSION_ID, "audio_dropped", "1", 10))
        return 200, None

    h.ports.overrides["end_translation"] = end_translation
    label, summary = h.stop()
    assert label == 200 and late["final"][0] == 409 and late["partial"][0] == 409
    assert late["notice"] == (200, None)  # thông báo thu âm còn nhận tới khi phiên kết thúc
    assert h.ports.items == [] and summary["final_segment_count"] == 0


def test_summary_counts_and_log_path():
    h = Harness()
    h.ready()
    h.start_ok()
    h.ports.chunks_total, h.ports.chunks_dropped = 1234, 7
    h.router.on_final_segment(final(SESSION_ID, 1))
    label, summary = h.stop()
    assert list(summary) == ["session_id", "ended_reason", "error_code", "audio_duration_ms", "final_segment_count",
                             "translated_segment_count", "chunks_dropped", "log_path"]
    assert (summary["ended_reason"], summary["error_code"]) == ("user_stop", None)
    assert summary["audio_duration_ms"] == 1234 * 30 and summary["chunks_dropped"] == 7
    assert summary["log_path"].endswith(SESSION_ID + ".jsonl")


def test_source_ended_stops_the_session_on_its_own_thread_and_keeps_the_summary():
    h = Harness()
    h.ready()
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1))
    caller = threading.Thread(target=lambda: h.router.on_capture_notice(capture_notice(SESSION_ID, "source_ended", None, 9000)), name="capture-thread")
    caller.start()
    caller.join()
    h.wait_inactive()
    (stopper,) = h.ports.threads["stop_capture"]
    assert stopper is not caller and stopper.name.startswith("translate-live-stop-")
    assert h.state() == {"active": False, "current": None}
    label, summary = h.stop()
    assert label == 200 and summary["ended_reason"] == "source_ended" and summary["translated_segment_count"] == 1
    assert h.stop()[0] == 404
    assert h.ports.count("stop_capture") == 1


def test_a_new_start_forgets_the_kept_summary():
    h = Harness()
    h.ready()
    h.start_ok()
    h.router.on_capture_notice(capture_notice(SESSION_ID, "source_ended"))
    h.wait_inactive()
    second = h.start_ok()
    assert second["session_id"] != SESSION_ID
    assert h.stop(SESSION_ID)[0] == 404
    assert h.stop(second["session_id"])[0] == 200


def test_stop_errors():
    h = Harness()
    h.ready()
    assert h.stop()[0] == 404
    assert h.router.stop_session({"session_id": "nope"})[0] == 400
    assert h.router.stop_session({})[0] == 400
    h.start_ok()
    assert h.stop(OTHER_SESSION_ID)[0] == 404
    assert h.stop()[0] == 200


def test_stopping_twice_at_once_runs_the_stop_sequence_once():
    h = Harness()
    h.ready()
    h.start_ok()
    results = []
    threads = [threading.Thread(target=lambda: results.append(h.stop())) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(label for label, _ in results) == [200, 404] or [label for label, _ in results] == [200, 200]
    assert h.ports.count("stop_capture") == 1 and h.ports.count("end_recognition") == 1


def test_a_stop_step_that_fails_does_not_prevent_the_rest():
    h = Harness()
    h.ready()
    h.start_ok()

    def broken(payload):
        raise RuntimeError("device gone")

    h.ports.overrides["stop_capture"] = broken
    label, summary = h.stop()
    assert label == 200 and summary["audio_duration_ms"] == 0
    assert port_order(h)[-2:] == ["end_recognition", "end_translation"]
    assert h.log.open_session is None


def test_drain_timeout_does_not_hang_the_stop():
    h = Harness(drain_timeout_ms=150)
    h.ready()
    release = threading.Event()

    def stuck(payload):
        release.wait(10)
        return 200, {"session_id": payload["session_id"], "segment_id": payload["segment_id"], "target_lang": "en", "text": "late"}

    h.ports.overrides["translate_sentence"] = stuck
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1))
    wait_until(lambda: h.ports.count("translate_sentence") == 1)
    started = time.monotonic()
    label, summary = h.stop()
    release.set()
    assert label == 200 and time.monotonic() - started < 3
    assert summary["translated_segment_count"] == 0
    assert any(e["detail"] == "drain_timeout" for e in h.log.of("session_error"))
    time.sleep(0.1)
    assert h.ports.items_of("translation") == []


# ---------------------------------------------------------------- lỗi (L8)

def test_recognition_failure_stops_the_session_with_an_error_notice():
    h = Harness()
    h.ready()
    h.start_ok()
    # Luồng nhận dạng giả: gọi on_recognition_failure rồi kết thúc; end_recognition chờ luồng đó. Dừng đồng bộ trong
    # on_recognition_failure sẽ chờ chính luồng đang gọi và treo.
    box = {}

    def recognition_thread():
        box["result"] = h.router.on_recognition_failure({"session_id": SESSION_ID, "detail": "RuntimeError", "stream_ms": 4200})

    thread = threading.Thread(target=recognition_thread, name="fake-recognition")
    h.ports.overrides["end_recognition"] = lambda payload: (thread.join(3), (200, None))[1]
    thread.start()
    h.wait_inactive()
    assert not thread.is_alive() and box["result"] == (200, None)
    assert h.ports.threads["stop_capture"][0] is not thread and h.ports.threads["end_recognition"][0] is not thread
    notice = next(n for n in h.ports.notices if n["code"] == "recognition_failed")
    assert notice == {"session_id": SESSION_ID, "level": "error", "code": "recognition_failed", "detail": "RuntimeError", "stream_ms": 4200}
    assert h.log.of("session_error")[0]["detail"] == "recognition_failed"
    label, summary = h.stop()
    assert label == 200 and (summary["ended_reason"], summary["error_code"]) == ("error", "ERR_INTERNAL")
    assert h.router.on_recognition_failure({"session_id": SESSION_ID, "detail": None, "stream_ms": None})[0] == 409


@pytest.mark.parametrize("make_failure", [
    lambda payload: (500, {"code": "ERR_INTERNAL", "message": "x", "details": None}),
    lambda payload: (_ for _ in ()).throw(RuntimeError("model died")),
])
def test_translation_failure_stops_the_session_with_an_error_notice(make_failure):
    h = Harness()
    h.ready()
    h.ports.overrides["translate_sentence"] = make_failure
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1, end_ms=4000))
    h.router.on_final_segment(final(SESSION_ID, 2, "câu hai.", end_ms=6000))
    h.wait_inactive()
    notices = [n for n in h.ports.notices if n["code"] == "translation_failed"]
    assert len(notices) == 1 and notices[0]["level"] == "error" and notices[0]["stream_ms"] == 4000
    assert h.log.of("session_error")[0]["detail"] == "translation_failed"
    label, summary = h.stop()
    assert (summary["ended_reason"], summary["error_code"]) == ("error", "ERR_INTERNAL")
    assert summary["translated_segment_count"] == 0 and h.ports.count("translate_sentence") == 1
    assert port_order(h)[-3:] == ["stop_capture", "end_recognition", "end_translation"]


# ---------------------------------------------------------------- phiên tệp (L9)

def test_run_file_session_returns_when_the_source_ends():
    h = Harness()

    def start_capture(payload):
        def feed():
            sid = payload["session_id"]
            h.router.on_partial_segment(partial(sid, 1))
            h.router.on_final_segment(final(sid, 1, "một câu."))
            h.router.on_capture_notice(capture_notice(sid, "source_ended", None, 5000))

        threading.Thread(target=feed, name="fake-capture").start()
        return 200, None

    h.ports.overrides["start_capture"] = start_capture
    label, summary = h.router.run_file_session(file_request())
    assert label == 200
    assert (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert summary["final_segment_count"] == 1 and summary["translated_segment_count"] == 1
    assert "tier=none" in h.log.of("session_start")[0]["detail"]
    assert h.ports.payloads["begin_recognition"][0]["tuning"]["asr_threads"] == 1
    assert h.ports.payloads["start_capture"][0]["source"]["kind"] == "file"
    assert h.log.of("session_start")[0]["detail"].startswith("engine_version=")
    assert h.state() == {"active": False, "current": None}


def test_run_file_session_returns_the_error_summary_when_the_pipeline_fails_midway():
    h = Harness()

    def start_capture(payload):
        threading.Thread(target=lambda: h.router.on_recognition_failure(
            {"session_id": payload["session_id"], "detail": "OSError", "stream_ms": None})).start()
        return 200, None

    h.ports.overrides["start_capture"] = start_capture
    label, summary = h.router.run_file_session(file_request())
    assert label == 200 and (summary["ended_reason"], summary["error_code"]) == ("error", "ERR_INTERNAL")


@pytest.mark.parametrize("failing, label, code", [
    ("resolve_route", 404, "ERR_PACK_MISSING"), ("begin_recognition", 422, "ERR_PACK_INVALID"),
    ("start_capture", 424, "ERR_DEVICE_UNAVAILABLE"),
])
def test_run_file_session_start_failures_keep_their_labels(failing, label, code):
    h = Harness()
    h.ports.overrides[failing] = lambda payload: (label, {"code": code, "message": "x", "details": None})
    got, body = h.router.run_file_session(file_request())
    assert (got, body["code"]) == (label, code)
    assert h.state() == {"active": False, "current": None}


def test_run_file_session_rejects_bad_requests_with_400():
    h = Harness()
    from tl_support import mic_source

    cases = [
        file_request(source=mic_source()),
        {k: v for k, v in file_request().items() if k != "tuning"},
        {**file_request(), "extra": 1},
        {**file_request(), "log_text": "yes"},
        file_request(tuning_value={"asr_threads": 1}),
    ]
    for case in cases:
        label, body = h.router.run_file_session(case)
        assert label == 400 and body["code"] == "ERR_VALIDATION", case
    assert h.timeline.entries == []


def test_run_file_session_with_a_running_session_is_a_programming_error():
    h = Harness()
    h.ready()
    h.start_ok()
    with pytest.raises(ValueError):
        h.router.run_file_session(file_request())
    h.stop()


def test_ctrl_c_during_a_file_session_stops_it_in_order_and_propagates():
    h = Harness()

    def start_capture(payload):
        threading.Timer(0.2, _thread.interrupt_main).start()
        return 200, None

    h.ports.overrides["start_capture"] = start_capture
    with pytest.raises(KeyboardInterrupt):
        h.router.run_file_session(file_request())
    assert port_order(h)[-3:] == ["stop_capture", "end_recognition", "end_translation"]
    assert h.state() == {"active": False, "current": None} and h.log.open_session is None
    assert h.log.of("session_end")[0]["detail"] == "ended_reason=user_stop"
