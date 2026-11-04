"""E-014a: translate_live dựng MỘT làn (lane_id = 1) từ direction, mở cổng làn 1 và là nơi cấp segment_id toàn phiên."""
from __future__ import annotations

import pytest
from tl_support import SESSION_ID, Harness, final


def start() -> Harness:
    h = Harness()
    h.ready()
    h.start_ok()
    return h


def test_the_single_lane_is_lane_1_and_its_gate_opens_right_after_begin_recognition():
    h = start()
    assert h.ports.payloads["set_lane_gate"] == [{"session_id": SESSION_ID, "active_lane_id": 1}]
    order = h.timeline.names({"port"})
    assert order.index("begin_recognition") < order.index("set_lane_gate") < order.index("start_capture")
    for name in ("begin_translation", "begin_recognition"):
        assert h.ports.payloads[name][0]["lane_id"] == 1
    h.stop()
    assert h.ports.payloads["end_recognition"] == [{"session_id": SESSION_ID, "lane_id": 1}]
    assert h.ports.payloads["end_translation"] == [{"session_id": SESSION_ID, "lane_id": 1}]


def test_one_target_with_the_whole_route_as_its_hops():
    h = start()
    (begin,) = h.ports.payloads["begin_translation"]
    assert begin["targets"] == [{"target_lang": "en", "hops": h.ports.route["mt_hops"]}]
    h.stop()


def test_segment_ids_are_issued_by_translate_live_one_counter_per_session():
    """Phép cắn (j): bộ đếm segment_id nằm ở translate_live."""
    h = start()
    assert [h.router.allocate_segment_id(SESSION_ID, 1) for _ in range(3)] == [1, 2, 3]
    assert h.router.allocate_segment_id(SESSION_ID, 2) == 4  # mọi làn chung một bộ đếm
    h.stop()
    h2 = Harness()
    h2.ready()
    h2.start_ok()
    assert h2.router.allocate_segment_id(SESSION_ID, 1) == 1  # phiên mới đếm lại từ 1 (bộ đếm cũ đã được dọn)
    h2.stop()


def test_a_translation_result_that_is_not_a_list_stops_the_session_with_translation_failed():
    h = Harness()
    h.ready()
    h.ports.overrides["translate_sentence"] = lambda payload: (200, "not a list")
    h.start_ok()
    h.router.on_final_segment(final(SESSION_ID, 1, end_ms=4000))
    h.wait_inactive()
    assert [n["code"] for n in h.ports.notices if n["code"] == "translation_failed"] == ["translation_failed"]


@pytest.mark.parametrize("missing", ["lane_id", "segment_id"])
def test_final_segment_without_lane_fields_is_rejected(missing):
    h = start()
    payload = final(SESSION_ID, 1)
    del payload[missing]
    with pytest.raises(ValueError):
        h.router.on_final_segment(payload)
    h.stop()


def test_lane_id_zero_is_rejected():
    h = start()
    with pytest.raises(ValueError):
        h.router.on_final_segment({**final(SESSION_ID, 1), "lane_id": 0})
    h.stop()
