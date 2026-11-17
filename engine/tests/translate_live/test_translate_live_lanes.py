"""E-014b Việc 3 (hợp đồng 2.0.0): translate_live dựng N làn, đổi làn nghe, xả theo thứ tự làn, làn nền nạp lỗi.

Bộ giả (FakePorts): không mô hình, không gói thật. Mọi khẳng định N = 3 ở đây là "chưa kiểm bằng gói thật"."""
from __future__ import annotations

import threading

import pytest
from tl_support import OTHER_SESSION_ID, SESSION_ID, VI_EN, Harness, capture_notice, final, partial, route_dict, wait_until

EN_VI = {"source_lang": "en", "target_lang": "vi"}
JA_VI = {"source_lang": "ja", "target_lang": "vi"}
VI_JA = {"source_lang": "vi", "target_lang": "ja"}
LANE_VI = {"source_lang": "vi", "target_langs": ["en"]}
LANE_EN = {"source_lang": "en", "target_langs": ["vi"]}
LANE_JA = {"source_lang": "ja", "target_langs": ["vi"]}
LANE_RU = {"source_lang": "ru", "target_langs": ["vi"]}
ERR_PACK_MISSING_BODY = {"code": "ERR_PACK_MISSING", "message": "x", "details": None}


def lane_final(lane_id: int, segment_id: int, text: str, language: str, end_ms: int = 2000) -> dict:
    return {**final(SESSION_ID, segment_id, text, end_ms - 1000, end_ms, language=language), "lane_id": lane_id}


def lane_partial(lane_id: int, segment_id: int, text: str, language: str) -> dict:
    return {**partial(SESSION_ID, segment_id, text, language=language), "lane_id": lane_id}


def make(lanes=None, *, max_lanes=None, hold_lane=None, fail_lane=None, **kwargs) -> tuple[Harness, threading.Event]:
    """Harness với các tuyến theo chiều. hold_lane: begin_recognition của làn đó chờ release; fail_lane: làn đó nạp lỗi sau khi được thả."""
    h = Harness(**({"max_lanes": max_lanes} if max_lanes else {}), **kwargs)
    h.ready()
    for direction in (VI_EN, EN_VI, JA_VI, VI_JA, {"source_lang": "ru", "target_lang": "vi"}, {"source_lang": "vi", "target_lang": "vi"}):
        h.ports.routes_by_direction[(direction["source_lang"], direction["target_lang"])] = route_dict(
            direction, mt=direction["source_lang"] != direction["target_lang"])
    targets: dict[int, list[str]] = {}
    release = threading.Event()

    def begin_translation(payload):
        targets[payload["lane_id"]] = [t["target_lang"] for t in payload["targets"]]
        return 200, None

    def translate(payload):
        return 200, [{"session_id": payload["session_id"], "lane_id": payload["lane_id"], "segment_id": payload["segment_id"],
                      "target_lang": t, "text": f"{t}:{payload['text']}"} for t in targets[payload["lane_id"]]]

    def begin_recognition(payload):
        if payload["lane_id"] == hold_lane:
            release.wait(10)
            if fail_lane == hold_lane:
                return 422, {"code": "ERR_PACK_INVALID", "message": "x", "details": None}
        return 200, None

    h.ports.overrides["begin_translation"] = begin_translation
    h.ports.overrides["translate_sentence"] = translate
    h.ports.overrides["begin_recognition"] = begin_recognition
    if hold_lane is None:
        release.set()
    return h, release


def start(h: Harness, lanes=None, **kwargs) -> dict:
    label, body = h.router.start_session({
        "source": {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0},
        "lanes": lanes or [LANE_VI, LANE_EN], "log_text": False, **kwargs,
    })
    assert label == 200, body
    return body


def switch(h: Harness, lane_id, session_id=SESSION_ID):
    return h.router.set_active_lane({"session_id": session_id, "lane_id": lane_id})


def lane_ready_flags(h: Harness) -> list[bool]:
    return [lane["ready"] for lane in h.state()["current"]["lanes"]]


def gates(h: Harness) -> list:
    return [p["active_lane_id"] for p in h.ports.payloads.get("set_lane_gate", [])]


# ---------------------------------------------------------------- dựng làn

def test_lane_1_is_loaded_first_and_active_the_other_lanes_load_in_the_background():
    h, release = make(hold_lane=2)
    started = start(h)
    assert [l["lane_id"] for l in started["lanes"]] == [1, 2] and [l["ready"] for l in started["lanes"]] == [True, False]
    assert started["active_lane_id"] == 1
    assert h.ports.notice_codes() == ["session_ready"]  # làn 2 chưa nạp xong: chưa có lane_ready
    order = h.timeline.names({"port"})
    assert order.index("set_lane_gate") < order.index("start_capture")
    assert h.ports.payloads["set_lane_gate"] == [{"session_id": SESSION_ID, "active_lane_id": 1}]
    release.set()
    wait_until(lambda: lane_ready_flags(h) == [True, True], message="lane 2 never became ready")
    assert h.ports.notice_codes() == ["session_ready", "lane_ready"]
    assert [n for n in h.ports.notices if n["code"] == "lane_ready"][0]["detail"] == "lane=2"
    assert h.state()["current"]["active_lane_id"] == 1
    h.stop()
    assert [p["lane_id"] for p in h.ports.payloads["begin_recognition"]] == [1, 2]
    assert [p["language"] for p in h.ports.payloads["begin_recognition"]] == ["vi", "en"]


def test_every_target_gets_a_route_before_anything_is_loaded_and_a_missing_pack_is_404():
    h, _ = make()
    h.ports.routes_by_direction.pop((("en", "vi")), None)
    h.ports.overrides["resolve_route"] = lambda p: (
        (404, ERR_PACK_MISSING_BODY) if (p["source_lang"], p["target_lang"]) == ("en", "vi") else (200, route_dict(p)))
    label, body = h.router.start_session({"source": h_source(), "lanes": [LANE_VI, LANE_EN], "log_text": False})
    assert (label, body["code"]) == (404, "ERR_PACK_MISSING")
    assert not {"begin_recognition", "begin_translation", "start_capture"} & set(h.timeline.names({"port"}))
    assert h.timeline.names({"log"}) == []  # chưa mở nhật ký
    assert h.state() == {"active": False, "current": None}


def h_source() -> dict:
    return {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0}


def test_one_lane_with_several_targets_and_a_subtitle_only_target():
    h, _ = make()
    lanes = [{"source_lang": "vi", "target_langs": ["vi", "en", "ja"]}]
    started = start(h, lanes)
    assert started["lanes"] == [{"lane_id": 1, "source_lang": "vi", "target_langs": ["vi", "en", "ja"], "pivot_used": False, "ready": True}]
    (begin,) = h.ports.payloads["begin_translation"]
    assert [t["target_lang"] for t in begin["targets"]] == ["en", "ja"]  # đích trùng nguồn chỉ phụ đề: không có chặng dịch
    h.router.on_final_segment(lane_final(1, 1, "xin chào.", "vi"))
    wait_until(lambda: len(h.ports.items_of("translation")) == 2)
    h.stop()
    items = h.ports.items_of("translation")
    assert {(i["segment_id"], i["lane_id"]) for i in items} == {(1, 1)} and {i["language"] for i in items} == {"en", "ja"}


def test_a_lane_whose_only_target_is_its_source_needs_no_translation_at_all():
    h, _ = make()
    start(h, [{"source_lang": "vi", "target_langs": ["vi"]}])
    assert "begin_translation" not in h.timeline.names({"port"})
    h.router.on_final_segment(lane_final(1, 1, "xin chào.", "vi"))
    h.stop()
    assert h.ports.items_of("translation") == [] and "end_translation" not in h.timeline.names({"port"})


# ---------------------------------------------------------------- đổi làn

def test_switch_to_a_lane_that_is_not_ready_is_409_and_changes_nothing():
    """Phép cắn (b): set_active_lane cho phép làn chưa ready."""
    h, release = make(hold_lane=2)
    start(h)
    label, body = switch(h, 2)
    assert (label, body["code"]) == (409, "ERR_CONFLICT")
    assert gates(h) == [1] and "lane_switched" not in h.ports.notice_codes()
    release.set()
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    assert switch(h, 2) == (200, {"active_lane_id": 2})
    h.stop()


def test_switching_calls_the_gate_publishes_a_notice_and_logs_the_switch_time():
    """Phép cắn (c): chuyển làn không gọi set_lane_gate."""
    h, _ = make()
    start(h)
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    assert switch(h, 2) == (200, {"active_lane_id": 2})
    assert gates(h) == [1, 2] and h.state()["current"]["active_lane_id"] == 2
    (notice,) = [n for n in h.ports.notices if n["code"] == "lane_switched"]
    assert (notice["level"], notice["detail"], notice["stream_ms"]) == ("info", "lane=2", None)
    (event,) = h.log.of("lane_switched")
    assert event["stage"] == "session" and event["detail"] == "from=1;to=2" and event["value_ms"] >= 0 and event["session_id"] == SESSION_ID
    assert switch(h, 1) == (200, {"active_lane_id": 1})
    assert h.log.of("lane_switched")[1]["detail"] == "from=2;to=1"
    h.stop()


def test_null_pauses_every_lane_and_switching_to_the_current_lane_is_a_quiet_200():
    h, _ = make()
    start(h)
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    assert switch(h, 1) == (200, {"active_lane_id": 1})  # đã nghe làn 1: không phát gì
    assert gates(h) == [1] and h.ports.notice_codes().count("lane_switched") == 0 and h.log.of("lane_switched") == []
    assert switch(h, None) == (200, {"active_lane_id": None})
    assert gates(h) == [1, None]
    assert [n["detail"] for n in h.ports.notices if n["code"] == "lane_switched"] == ["lane=none"]
    assert h.log.of("lane_switched")[0]["detail"] == "from=1;to=none"
    assert h.state()["current"]["active_lane_id"] is None
    assert switch(h, None) == (200, {"active_lane_id": None})
    assert gates(h) == [1, None]
    assert switch(h, 2) == (200, {"active_lane_id": 2})
    h.stop()


@pytest.mark.parametrize("payload", [
    {}, {"session_id": SESSION_ID}, {"lane_id": 1}, {"session_id": SESSION_ID, "lane_id": 1, "extra": 1},
    {"session_id": "nope", "lane_id": 1}, {"session_id": SESSION_ID, "lane_id": 0}, {"session_id": SESSION_ID, "lane_id": "1"},
    {"session_id": SESSION_ID, "lane_id": True}, {"session_id": SESSION_ID, "lane_id": 1.0},
])
def test_set_active_lane_rejects_bad_shapes_with_400(payload):
    h, _ = make()
    start(h)
    label, body = h.router.set_active_lane(payload)
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert gates(h) == [1]
    h.stop()


def test_unknown_session_or_lane_is_404_and_a_stopped_session_is_404():
    h, _ = make()
    start(h)
    assert switch(h, 3)[0] == 404
    assert switch(h, 1, OTHER_SESSION_ID)[0] == 404
    h.stop()
    assert switch(h, 1)[0] == 404
    assert Harness().router.set_active_lane({"session_id": SESSION_ID, "lane_id": 1})[0] == 404


def test_a_gate_refused_by_recognize_speech_is_409_and_nothing_changes():
    h, _ = make()
    start(h)
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    h.ports.overrides["set_lane_gate"] = lambda p: (409, {"code": "ERR_CONFLICT", "message": "x", "details": None})
    label, body = switch(h, 2)
    assert (label, body["code"]) == (409, "ERR_CONFLICT")
    assert h.state()["current"]["active_lane_id"] == 1 and h.ports.notice_codes().count("lane_switched") == 0
    h.ports.overrides.pop("set_lane_gate")
    h.stop()


def test_switching_in_the_middle_of_a_sentence_still_finishes_and_translates_the_old_lane_sentence():
    h, _ = make()
    start(h)
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    h.router.on_partial_segment(lane_partial(1, 1, "xin", "vi"))
    assert switch(h, 2) == (200, {"active_lane_id": 2})
    # câu dở của làn 1 chốt SAU lúc đổi làn (recognize_speech chốt nốt): vẫn hiện, vẫn dịch đủ, đúng lane_id
    assert h.router.on_final_segment(lane_final(1, 1, "xin chào.", "vi")) == (200, None)
    assert h.router.on_partial_segment(lane_partial(2, 2, "hello", "en")) == (200, None)
    assert h.router.on_final_segment(lane_final(2, 2, "hello there.", "en", end_ms=5000)) == (200, None)
    wait_until(lambda: len(h.ports.items_of("translation")) == 2)
    h.stop()
    by_segment = {i["segment_id"]: i for i in h.ports.items_of("translation")}
    assert (by_segment[1]["lane_id"], by_segment[1]["language"], by_segment[1]["text"]) == (1, "en", "en:xin chào.")
    assert (by_segment[2]["lane_id"], by_segment[2]["language"], by_segment[2]["text"]) == (2, "vi", "vi:hello there.")
    assert {(i["kind"], i["lane_id"]) for i in h.ports.items} == {
        ("source_partial", 1), ("source_final", 1), ("translation", 1), ("source_partial", 2), ("source_final", 2), ("translation", 2)}
    names = h.timeline.names({"publish"})
    assert names.index("notice:lane_switched") < names.index("source_final")  # thông báo đổi làn đến trước câu chốt muộn của làn cũ


def test_every_display_item_carries_the_lane_id_of_its_sentence():
    """Phép cắn (a): lane_id bị bỏ khỏi display_item."""
    h, _ = make()
    start(h)
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    h.router.on_partial_segment(lane_partial(1, 1, "xin", "vi"))
    h.router.on_final_segment(lane_final(1, 1, "xin chào.", "vi"))
    wait_until(lambda: h.ports.items_of("translation"))
    h.stop()
    assert all(i["lane_id"] == 1 for i in h.ports.items) and len(h.ports.items) == 3


def test_events_of_an_unknown_lane_are_not_accepted():
    h, _ = make()
    start(h, [LANE_VI])
    assert h.router.on_final_segment(lane_final(2, 1, "x.", "en"))[0] == 409
    assert h.router.on_partial_segment(lane_partial(2, 1, "x", "en"))[0] == 409
    h.stop()


# ---------------------------------------------------------------- làn nền nạp lỗi

def test_a_background_lane_that_fails_to_load_leaves_lane_1_untouched():
    """Phép cắn (d): làn nền nạp sai làm hỏng làn 1. Hợp đồng không có nhãn riêng: làn ở lại ready=false, không có lane_ready, ghi session_error."""
    h, release = make(hold_lane=2, fail_lane=2)
    start(h)
    release.set()
    wait_until(lambda: [e for e in h.log.of("session_error")], message="no session_error for the failed lane")
    assert "lane_load_failed=2:ERR_PACK_INVALID" in h.log.of("session_error")[0]["detail"]
    assert lane_ready_flags(h) == [True, False] and "lane_ready" not in h.ports.notice_codes()
    assert h.state()["active"] is True and h.state()["current"]["active_lane_id"] == 1
    assert switch(h, 2)[0] == 409
    h.router.on_final_segment(lane_final(1, 1, "xin chào.", "vi"))
    wait_until(lambda: h.ports.items_of("translation"))
    label, summary = h.stop()
    assert label == 200 and summary["ended_reason"] == "user_stop" and summary["error_code"] is None
    assert [p["lane_id"] for p in h.ports.payloads["end_recognition"]] == [1]  # làn lỗi chưa mở thì không đóng
    assert not any(n["code"] in ("recognition_failed", "translation_failed") for n in h.ports.notices)


def test_stopping_while_a_lane_is_still_loading_waits_for_it_and_closes_it():
    h, release = make(hold_lane=2)
    start(h)
    results = []
    stopper = threading.Thread(target=lambda: results.append(h.stop()))
    stopper.start()
    wait_until(lambda: "stop_capture" in h.timeline.names({"port"}))
    assert stopper.is_alive()  # chờ làn 2 nạp xong
    release.set()
    stopper.join(10)
    assert results and results[0][0] == 200
    assert [p["lane_id"] for p in h.ports.payloads["end_recognition"]] == [1, 2]
    assert [p["lane_id"] for p in h.ports.payloads["end_translation"]] == [1, 2]


# ---------------------------------------------------------------- dừng theo thứ tự làn

def test_stop_flushes_the_pending_sentence_of_every_lane_in_lane_order_then_closes():
    """Phép cắn (k): dừng phiên không xả làn dở theo thứ tự."""
    h, _ = make()
    start(h)
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    flushed = []

    def end_recognition(payload):
        lane = payload["lane_id"]
        flushed.append(lane)
        # end_recognition chốt nốt câu dở của làn rồi mới trả: câu chốt vào hàng dịch của làn
        assert h.router.on_final_segment(lane_final(lane, 10 + lane, f"cuối {lane}.", "vi" if lane == 1 else "en"))[0] == 200
        return 200, None

    h.ports.overrides["end_recognition"] = end_recognition
    label, summary = h.stop()
    assert label == 200 and flushed == [1, 2]
    order = h.timeline.names({"port"})
    ends = [i for i, n in enumerate(order) if n == "end_recognition"]
    closes = [i for i, n in enumerate(order) if n == "end_translation"]
    assert order.index("stop_capture") < ends[0] < ends[1] < closes[0] < closes[1]
    assert summary["final_segment_count"] == 2 and summary["translated_segment_count"] == 2
    published = h.timeline.names({"publish"})
    assert published.index("notice:session_stopped") > max(i for i, n in enumerate(published) if n == "translation")
    assert [p["lane_id"] for p in h.ports.payloads["end_translation"]] == [1, 2]
    assert sorted(i["lane_id"] for i in h.ports.items_of("translation")) == [1, 2]


def test_two_concurrent_stops_return_the_same_summary_and_close_each_lane_once():
    """Xác định, không phụ thuộc thời gian (E-014c). Lần dừng thứ nhất bị giữ ở giữa lúc xả (stop_capture giả chờ cổng)
    cho tới khi lần dừng thứ hai đã vào _stop (đã chụp phiên) và đang chờ khóa dừng; rồi mới mở cổng.
    Hợp đồng chỉ có 404 ERR_NOT_FOUND cho "không có phiên": lần dừng đến SAU khi lần đầu đã xong và đã tiêu thụ bản tóm tắt
    nhận 404 là đúng, nên hai lệnh phải chồng nhau thật mới là phép thử của tính "cùng một bản tóm tắt"."""
    h, _ = make()
    start(h)
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    service = h.router._service
    real_stop = service._stop
    entered = []
    entered_lock = threading.Lock()
    second_inside = threading.Event()

    def counting_stop(*args, **kwargs):
        with entered_lock:
            entered.append(threading.current_thread().name)
            if len(entered) == 2:
                second_inside.set()
        return real_stop(*args, **kwargs)

    gate_opened = []

    def gated_stop_capture(payload):
        gate_opened.append(second_inside.wait(10))  # giữ lần dừng thứ nhất đang xả
        return 200, {"session_id": payload["session_id"], "chunks_total": h.ports.chunks_total,
                     "chunks_dropped": h.ports.chunks_dropped, "native_sample_rate": 16000}

    service._stop = counting_stop
    h.ports.overrides["stop_capture"] = gated_stop_capture
    results = []
    threads = [threading.Thread(target=lambda: results.append(h.stop())) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
    assert gate_opened == [True], "the second stop never entered while the first was still draining"
    assert len(results) == 2 and results[0][0] == results[1][0] == 200 and results[0][1] == results[1][1]
    assert h.ports.count("end_recognition") == 2 and h.ports.count("end_translation") == 2
    assert h.ports.notice_codes().count("session_stopped") == 1


def test_the_session_summary_counts_every_lane():
    h, _ = make()
    start(h)
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    h.router.on_final_segment(lane_final(1, 1, "một.", "vi"))
    switch(h, 2)
    h.router.on_final_segment(lane_final(2, 2, "two.", "en", end_ms=4000))
    wait_until(lambda: len(h.ports.items_of("translation")) == 2)
    label, summary = h.stop()
    assert (summary["final_segment_count"], summary["translated_segment_count"]) == (2, 2)


# ---------------------------------------------------------------- kiểm định dạng yêu cầu

@pytest.mark.parametrize("lanes", [
    [], "vi", [LANE_VI, LANE_EN, LANE_JA, LANE_RU],  # vượt max_lanes (3, từ hợp đồng 2.3.0)
    [LANE_VI, {"source_lang": "vi", "target_langs": ["ja"]}],  # source_lang trùng
    [{"source_lang": "vi", "target_langs": []}], [{"source_lang": "vi", "target_langs": ["en", "en"]}],
    [{"source_lang": "vi", "target_langs": "en"}], [{"source_lang": "vietnamese", "target_langs": ["en"]}],
    [{"source_lang": "vi", "target_langs": ["english"]}], [{"source_lang": "vi"}], [{"target_langs": ["en"]}],
    [{**LANE_VI, "extra": 1}], [None], ["vi"],
])
def test_bad_lanes_are_400_and_touch_nothing(lanes):
    h, _ = make()
    label, body = h.router.start_session({"source": h_source(), "lanes": lanes, "log_text": False})
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert h.timeline.entries == [] and h.state()["active"] is False


def test_the_old_direction_field_is_no_longer_accepted_on_session_request():
    h, _ = make()
    label, _ = h.router.start_session({"source": h_source(), "direction": VI_EN, "log_text": False})
    assert label == 400


def test_max_lanes_comes_from_the_config_not_from_the_code():
    """Phép cắn (g): max_lanes ghi cứng 2."""
    h, _ = make(max_lanes=3)
    assert h.config.max_lanes == 3
    started = start(h, [LANE_VI, LANE_EN, LANE_JA])
    assert [l["lane_id"] for l in started["lanes"]] == [1, 2, 3]
    h.stop()
    one, _ = make(max_lanes=1)
    assert one.router.start_session({"source": h_source(), "lanes": [LANE_VI, LANE_EN], "log_text": False})[0] == 400


def test_three_lanes_with_fake_ports_rotate_the_gate_and_stop_in_order():
    """N = 3 CHỈ bằng bộ giả (max_lanes tăng trong test); chưa kiểm bằng gói thật."""
    h, _ = make(max_lanes=3)
    start(h, [LANE_VI, LANE_EN, LANE_JA])
    wait_until(lambda: lane_ready_flags(h) == [True, True, True])
    assert [n["detail"] for n in h.ports.notices if n["code"] == "lane_ready"].count("lane=2") == 1
    assert sorted(n["detail"] for n in h.ports.notices if n["code"] == "lane_ready") == ["lane=2", "lane=3"]
    for lane in (2, 3, 1, 3, None, 2):
        assert switch(h, lane) == (200, {"active_lane_id": lane})
    assert gates(h) == [1, 2, 3, 1, 3, None, 2]
    h.router.on_final_segment(lane_final(3, 1, "こんにちは。", "ja"))
    wait_until(lambda: h.ports.items_of("translation"))
    h.stop()
    assert [p["lane_id"] for p in h.ports.payloads["end_recognition"]] == [1, 2, 3]
    assert [p["lane_id"] for p in h.ports.payloads["end_translation"]] == [1, 2, 3]
    (t,) = h.ports.items_of("translation")
    assert (t["lane_id"], t["language"]) == (3, "vi")


def test_get_session_state_reports_the_live_ready_flags_as_a_copy():
    h, release = make(hold_lane=2)
    start(h)
    state = h.state()["current"]
    state["lanes"][0]["ready"] = False
    state["active_lane_id"] = 9
    assert lane_ready_flags(h) == [True, False] and h.state()["current"]["active_lane_id"] == 1
    release.set()
    wait_until(lambda: lane_ready_flags(h) == [True, True])
    h.stop()


# ---------------------------------------------------------------- R1-01: luồng thu chết thì phiên kết thúc có báo lỗi

def test_capture_thread_death_ends_the_session_with_an_error_and_adds_no_new_notice():
    """Phép cắn (e): ended_reason im lặng khi luồng thu chết."""
    h, _ = make()
    start(h, [LANE_VI])
    assert h.router.on_capture_notice(capture_notice(SESSION_ID, "mic_lost", "internal_error"))[0] == 200
    h.wait_inactive()
    label, summary = h.stop()
    assert label == 200 and summary["ended_reason"] == "error" and summary["error_code"] == "ERR_INTERNAL"
    codes = h.ports.notice_codes()
    assert codes.count("mic_lost") == 1 and "recognition_failed" not in codes and "translation_failed" not in codes
    assert set(codes) <= {"session_ready", "mic_lost"}  # không nhãn mới


def test_a_recoverable_mic_loss_does_not_end_the_session():
    h, _ = make()
    start(h, [LANE_VI])
    assert h.router.on_capture_notice(capture_notice(SESSION_ID, "mic_lost", None))[0] == 200
    assert h.router.on_capture_notice(capture_notice(SESSION_ID, "mic_lost", "device"))[0] == 200
    assert h.state()["active"] is True
    assert h.stop()[1]["ended_reason"] == "user_stop"


def test_a_real_capture_audio_thread_that_dies_ends_the_translate_live_session():
    """Tái hiện R1-01 (phụ lục A.5 của results/review/r001_report.md) với Harness thật của capture_audio nối vào translate_live."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "capture_audio"))
    import numpy as np
    from ca_support import Harness as CaptureHarness, start_payload  # noqa: E402

    h, _ = make()
    start(h, [LANE_VI])
    seen: list[dict] = []

    def notice_sink(notice: dict) -> None:
        seen.append(notice)
        h.router.on_capture_notice(notice)

    capture = CaptureHarness(notice_sink=notice_sink)
    try:
        assert capture.start(start_payload(SESSION_ID))[0] == 200
        stream = capture.backend.streams[0]
        stream.push(np.full(480, 1, dtype="<i2").tobytes())  # một khối 30 ms hợp lệ
        stream.push(b"\x01\x02\x03")  # buffer lẻ: mix_to_mono ném ValueError trong luồng thu
        wait_until(lambda: [n for n in seen if n["code"] == "mic_lost"], message="capture_audio never reported mic_lost")
        assert [n["detail"] for n in seen if n["code"] == "mic_lost"] == ["internal_error"]
        h.wait_inactive()
        label, summary = h.stop()
        assert summary["ended_reason"] == "error" and summary["error_code"] == "ERR_INTERNAL"
    finally:
        capture.cleanup()


# ---------------------------------------------------------------- E-023: ba làn theo max_lanes mặc định của shared_values (2.3.0)

def test_default_max_lanes_is_three_and_a_three_lane_session_starts():
    """Phép cắn: để max_lanes 2 trong shared_values.toml."""
    h, _ = make()
    assert h.config.max_lanes == 3
    started = start(h, [LANE_VI, LANE_EN, LANE_RU])
    assert [(l["lane_id"], l["source_lang"]) for l in started["lanes"]] == [(1, "vi"), (2, "en"), (3, "ru")]
    wait_until(lambda: lane_ready_flags(h) == [True, True, True])
    h.stop()


def test_four_lanes_are_400_with_the_default_config_and_touch_nothing():
    h, _ = make()
    label, body = h.router.start_session({"source": h_source(), "lanes": [LANE_VI, LANE_EN, LANE_JA, LANE_RU], "log_text": False})
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert h.timeline.entries == [] and h.state()["active"] is False


def test_three_lanes_with_three_different_sources_are_required():
    h, _ = make()
    label, body = h.router.start_session({"source": h_source(), "lanes": [LANE_VI, LANE_EN, {"source_lang": "en", "target_langs": ["ru"]}], "log_text": False})
    assert (label, body["code"]) == (400, "ERR_VALIDATION")


def test_switching_through_all_three_lanes_and_back():
    h, _ = make([LANE_VI, LANE_EN, LANE_RU])
    start(h, [LANE_VI, LANE_EN, LANE_RU])
    wait_until(lambda: lane_ready_flags(h) == [True, True, True])
    for lane in (2, 3, 1, 3, 2, 1):
        assert switch(h, lane) == (200, {"active_lane_id": lane})
    assert gates(h) == [1, 2, 3, 1, 3, 2, 1]
    h.stop()


def test_a_third_lane_that_is_not_ready_is_409_while_the_second_is_switchable():
    h, release = make(hold_lane=3)
    start(h, [LANE_VI, LANE_EN, LANE_RU])
    wait_until(lambda: lane_ready_flags(h)[1])
    assert switch(h, 2) == (200, {"active_lane_id": 2})
    label, body = switch(h, 3)
    assert (label, body["code"]) == (409, "ERR_CONFLICT")
    assert gates(h) == [1, 2]
    release.set()
    wait_until(lambda: lane_ready_flags(h) == [True, True, True])
    assert switch(h, 3) == (200, {"active_lane_id": 3})
    h.stop()


def test_a_pending_sentence_of_the_old_lane_still_finishes_when_switching_on_to_the_third_lane():
    h, _ = make([LANE_VI, LANE_EN, LANE_RU])
    start(h, [LANE_VI, LANE_EN, LANE_RU])
    wait_until(lambda: lane_ready_flags(h) == [True, True, True])
    h.router.on_partial_segment(lane_partial(1, 1, "xin", "vi"))
    assert switch(h, 3) == (200, {"active_lane_id": 3})
    assert h.router.on_final_segment(lane_final(1, 1, "xin chào.", "vi")) == (200, None)
    assert h.router.on_final_segment(lane_final(3, 2, "привет.", "ru", end_ms=5000)) == (200, None)
    wait_until(lambda: len(h.ports.items_of("translation")) == 2)
    h.stop()
    by_segment = {i["segment_id"]: i for i in h.ports.items_of("translation")}
    assert (by_segment[1]["lane_id"], by_segment[1]["text"]) == (1, "en:xin chào.")
    assert (by_segment[2]["lane_id"], by_segment[2]["language"], by_segment[2]["text"]) == (3, "vi", "vi:привет.")


def test_segment_ids_stay_unique_across_the_whole_three_lane_session():
    h, _ = make([LANE_VI, LANE_EN, LANE_RU])
    start(h, [LANE_VI, LANE_EN, LANE_RU])
    wait_until(lambda: lane_ready_flags(h) == [True, True, True])
    sentences = [(1, 1, "một.", "vi"), (2, 2, "two.", "en"), (3, 3, "три.", "ru"), (1, 4, "bốn.", "vi"), (3, 5, "пять.", "ru")]
    for lane, segment, text, language in sentences:
        assert h.router.on_final_segment(lane_final(lane, segment, text, language, end_ms=1000 * segment + 1000)) == (200, None)
    wait_until(lambda: len(h.ports.items_of("translation")) == 5)
    h.stop()
    translations = h.ports.items_of("translation")
    assert sorted(i["segment_id"] for i in translations) == [1, 2, 3, 4, 5]
    assert {i["segment_id"]: i["lane_id"] for i in translations} == {1: 1, 2: 2, 3: 3, 4: 1, 5: 3}
