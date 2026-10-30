"""E-009b R5: publish_subtitles.wait_for_subscriber (engine replay-web): giao diện phải VỪA đang kết nối VỪA đã hỏi giờ."""
from __future__ import annotations

import threading
import time

import pytest
from ps_support import item, make_router, publish

CLIENT = "web-1"
OTHER = "web-2"


def probe(router, client_id=CLIENT, wall_ms=1_000_100):
    label, body = router.probe_clock({"client_id": client_id, "client_wall_ms": wall_ms})
    assert label == 200, body
    return body


def wait_async(router, timeout_ms=5000):
    result = []
    thread = threading.Thread(target=lambda: result.append(router.wait_for_subscriber({"timeout_ms": timeout_ms})))
    thread.start()
    time.sleep(0.15)
    return thread, result


def test_connected_and_probed_returns_at_once_with_the_clock_offset():
    router, _ = make_router()
    router.subscribe(CLIENT, 0)
    reply = probe(router, wall_ms=1_000_100)
    label, info = router.wait_for_subscriber({"timeout_ms": 1000})
    assert label == 200 and info == {"client_id": CLIENT, "clock_offset_ms": 1_000_100 - reply["engine_wall_ms"]}
    assert list(info) == ["client_id", "clock_offset_ms"]


def test_probed_before_connecting_counts_once_connected():
    router, _ = make_router()
    probe(router)
    assert router.wait_for_subscriber({"timeout_ms": 50})[0] == 503, "chưa kết nối"
    router.subscribe(CLIENT, 0)
    assert router.wait_for_subscriber({"timeout_ms": 50})[0] == 200


def test_connected_but_not_probed_keeps_waiting_then_503():
    router, _ = make_router()
    router.subscribe(CLIENT, 0)
    started = time.monotonic()
    label, body = router.wait_for_subscriber({"timeout_ms": 300})
    assert label == 503 and body["code"] == "ERR_NOT_READY" and set(body) == {"code", "message", "details"}
    assert time.monotonic() - started >= 0.28


def test_no_ui_at_all_is_503_after_the_timeout():
    router, _ = make_router()
    started = time.monotonic()
    assert router.wait_for_subscriber({"timeout_ms": 200})[0] == 503
    assert 0.18 <= time.monotonic() - started < 2


def test_a_waiter_wakes_when_the_probe_arrives():
    router, _ = make_router()
    router.subscribe(CLIENT, 0)
    thread, result = wait_async(router)
    assert result == []
    probe(router)
    thread.join(5)
    assert result and result[0][0] == 200 and result[0][1]["client_id"] == CLIENT


def test_a_waiter_wakes_when_the_connection_arrives_after_the_probe():
    router, _ = make_router()
    probe(router)
    thread, result = wait_async(router)
    assert result == []
    router.subscribe(CLIENT, 0)
    thread.join(5)
    assert result[0][0] == 200


def test_the_wait_is_not_a_busy_loop():
    router, _ = make_router()
    cpu = time.process_time()
    wall = time.monotonic()
    router.wait_for_subscriber({"timeout_ms": 600})
    assert time.process_time() - cpu < 0.2 * (time.monotonic() - wall) + 0.05


def test_a_ui_that_disconnects_before_probing_does_not_satisfy_the_wait():
    router, _ = make_router()
    subscriber = router.subscribe(CLIENT, 0)
    router.unsubscribe(subscriber)
    probe(router)
    assert router.wait_for_subscriber({"timeout_ms": 100})[0] == 503


def test_a_ui_that_disconnects_after_probing_no_longer_counts():
    router, _ = make_router()
    subscriber = router.subscribe(CLIENT, 0)
    probe(router)
    router.unsubscribe(subscriber)
    assert router.wait_for_subscriber({"timeout_ms": 100})[0] == 503


def test_a_waiter_keeps_waiting_when_the_only_ui_leaves_then_a_new_one_comes():
    router, _ = make_router()
    subscriber = router.subscribe(CLIENT, 0)
    thread, result = wait_async(router, 5000)
    router.unsubscribe(subscriber)
    probe(router, CLIENT)
    time.sleep(0.1)
    assert result == []
    router.subscribe(OTHER, 0)
    probe(router, OTHER, 1_000_300)
    thread.join(5)
    assert result[0][0] == 200 and result[0][1]["client_id"] == OTHER


def test_the_earliest_connected_ui_that_probed_wins():
    router, _ = make_router()
    router.subscribe(CLIENT, 0)
    router.subscribe(OTHER, 0)
    probe(router, OTHER, 1_000_200)
    assert router.wait_for_subscriber({"timeout_ms": 100})[1]["client_id"] == OTHER, "web-1 chưa hỏi giờ"
    probe(router, CLIENT, 1_000_300)
    assert router.wait_for_subscriber({"timeout_ms": 100})[1]["client_id"] == CLIENT


def test_the_latest_probe_of_the_chosen_ui_gives_the_offset():
    router, _ = make_router()
    router.subscribe(CLIENT, 0)
    first = probe(router, wall_ms=2_000_000)
    second = probe(router, wall_ms=3_000_000)
    assert router.wait_for_subscriber({"timeout_ms": 100})[1]["clock_offset_ms"] == 3_000_000 - second["engine_wall_ms"]
    assert first["engine_wall_ms"] != second["engine_wall_ms"]


def test_a_replacing_connection_with_the_same_client_id_keeps_the_ui_connected():
    router, _ = make_router()
    old = router.subscribe(CLIENT, 0)
    probe(router)
    router.subscribe(CLIENT, 0)
    router.unsubscribe(old)  # kết nối cũ dọn sau khi kết nối mới đã thay
    assert router.wait_for_subscriber({"timeout_ms": 100})[0] == 200


def test_waiting_does_not_slow_publishing():
    router, _ = make_router()
    router.subscribe(CLIENT, 0)
    thread, _ = wait_async(router, 3000)
    started = time.monotonic()
    for index in range(1, 200):
        publish(router, item("source_final", index, f"c{index}"))
    assert time.monotonic() - started < 1.0
    probe(router)
    thread.join(5)


@pytest.mark.parametrize("payload", [{}, {"timeout_ms": 5, "x": 1}, {"timeout_ms": "5"}, {"timeout_ms": True}, {"timeout_ms": -1},
                                      {"timeout_ms": 1.5}, None, "5"])
def test_wrong_shapes_are_programming_errors(payload):
    router, _ = make_router()
    with pytest.raises(ValueError):
        router.wait_for_subscriber(payload)


def test_zero_timeout_returns_immediately():
    router, _ = make_router()
    assert router.wait_for_subscriber({"timeout_ms": 0})[0] == 503
    router.subscribe(CLIENT, 0)
    probe(router)
    assert router.wait_for_subscriber({"timeout_ms": 0})[0] == 200
