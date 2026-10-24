"""E-007b Việc 4: WebSocket phụ đề qua máy chủ uvicorn+wsproto THẬT trên 127.0.0.1:0, máy khách wsproto trên ổ cắm thô.

Router publish_subtitles là bản thật (đồng hồ và nhật ký giả của ps_support); các Router khác là bản giả.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "publish_subtitles"))
from ps_support import OTHER_SESSION_ID, SESSION_ID, item, notice, publish  # noqa: E402
from web_support import TOKEN, make_config, raw_request, running_server  # noqa: E402
from ws_support import (  # noqa: E402
    IDLE,
    WsClient,
    real_publish_router,
    routers_with_publish,
    subtitles_target,
    wait_until,
)

CONTRACT_KEYS = ["seq", "channel", "engine_wall_ms", "subtitle", "notice"]


class SpyRouter:
    """Bọc Router thật: ghi mọi subscribe/unsubscribe để chứng minh dọn dẹp đúng một lần."""

    def __init__(self, inner):
        self.inner = inner
        self.subscribed: list = []
        self.subscribers: list = []
        self.unsubscribed: list = []

    def subscribe(self, client_id, last_seq):
        subscriber = self.inner.subscribe(client_id, last_seq)
        self.subscribed.append(client_id)
        self.subscribers.append(subscriber)
        return subscriber

    def unsubscribe(self, subscriber):
        self.unsubscribed.append(subscriber)
        self.inner.unsubscribe(subscriber)

    def live(self) -> int:
        return sum(1 for subscriber in self.subscribers if not subscriber.closed)

    def __getattr__(self, name):
        return getattr(self.inner, name)


def serve(spy_overrides=None, *, log=None, **config_overrides):
    router, log = real_publish_router(log, **(spy_overrides or {}))
    spy = SpyRouter(router)
    return running_server(routers_with_publish(spy), make_config(**config_overrides)), spy, router, log


def connect(server, client_id="web-1", last_seq="0", **kwargs) -> WsClient:
    client = WsClient(server.port, subtitles_target(client_id, last_seq), **kwargs)
    assert client.accepted, (client.rejected, client.reject_body)
    return client


def refused(server, target=None, **kwargs) -> WsClient:
    client = WsClient(server.port, target or subtitles_target(), **kwargs)
    assert not client.accepted
    return client


def seqs(messages) -> list:
    return [m["seq"] for m in messages]


# ---------------------------------------------------------------- cổng kiểm trước khi chấp nhận

GUARD_CASES = {
    "no token": dict(target=subtitles_target(token=None)),
    "wrong token": dict(target=subtitles_target(token="wrong-token")),
    "empty token": dict(target=subtitles_target(token="")),
    "token twice": dict(target=subtitles_target(extra=f"&token={TOKEN}")),
    "foreign host": dict(host="evil.example"),
    "foreign host port": dict(host="127.0.0.1:1"),
    "foreign origin": dict(origin="http://evil.example"),
    "origin null": dict(origin="null"),
    "cross-site fetch": dict(headers=[("Sec-Fetch-Site", "cross-site")]),
}


@pytest.mark.parametrize("case", list(GUARD_CASES))
def test_handshake_is_refused_before_accept_and_nothing_is_subscribed_or_sent(case):
    server_ctx, spy, router, _ = serve()
    with server_ctx as (server, _):
        publish(router, notice())
        client = refused(server, **{"target": subtitles_target(), **GUARD_CASES[case]})
        assert client.rejected == 403
        assert client.recv(0.3)[0] in ("eof",) or client.recv(0.3) is IDLE
        publish(router, item())
        time.sleep(0.2)
        assert spy.subscribed == [] and spy.unsubscribed == []
        client.abort()


def test_same_origin_and_same_site_fetch_metadata_are_accepted():
    server_ctx, spy, *_ = serve()
    with server_ctx as (server, _):
        with connect(server, origin=f"http://127.0.0.1:{server.port}", headers=[("Sec-Fetch-Site", "same-origin")]):
            assert spy.subscribed == ["web-1"]
        with connect(server, "web-2", host=f"localhost:{server.port}", origin=f"http://localhost:{server.port}"):
            assert spy.subscribed == ["web-1", "web-2"]


# ---------------------------------------------------------------- nhận bản tin

def test_messages_published_after_connect_arrive_in_order_with_the_exact_stream_message_shape():
    server_ctx, spy, router, _ = serve()
    with server_ctx as (server, _), connect(server) as client:
        publish(router, notice())
        publish(router, item("source_partial", 1, "xin"))
        publish(router, item("source_final", 1, "xin chào."))
        publish(router, item("translation", 1, "hello.", language="en"))
        messages = client.recv_all_json(4)
        assert seqs(messages) == [1, 2, 3, 4]
        for message in messages:
            assert list(message) == CONTRACT_KEYS
        assert messages[0]["channel"] == "notice" and messages[0]["notice"] == notice() and messages[0]["subtitle"] is None
        assert messages[3]["subtitle"] == item("translation", 1, "hello.", language="en")
        assert client.recv(0.3) is IDLE


def test_frames_are_utf8_text_frames_not_escaped_and_not_binary():
    server_ctx, _, router, _ = serve()
    with server_ctx as (server, _), connect(server) as client:
        publish(router, item("source_final", 1, "Việt Nam – 你好"))
        kind, text = client.recv(5)
        assert kind == "text" and "Việt Nam – 你好" in text and "\\u" not in text


def test_last_seq_zero_means_only_new_messages():
    server_ctx, _, router, _ = serve()
    with server_ctx as (server, _):
        publish(router, item(segment_id=1))
        publish(router, item(segment_id=2))
        with connect(server, last_seq="0") as client:
            assert client.recv(0.4) is IDLE
            publish(router, item(segment_id=3))
            assert seqs(client.recv_all_json(1)) == [3]


def test_resume_inside_history_sends_from_last_seq_plus_one_without_superseded_partials():
    server_ctx, _, router, _ = serve()
    with server_ctx as (server, _):
        publish(router, item("source_partial", 1, "xin"))        # 1
        publish(router, item("source_partial", 1, "xin chào"))   # 2
        publish(router, item("source_final", 1, "xin chào."))    # 3
        publish(router, item("translation", 1, "hello.", language="en"))  # 4
        publish(router, item("source_partial", 2, "tạm"))        # 5
        publish(router, item("source_partial", 2, "tạm biệt"))   # 6
        publish(router, notice("source_ended"))                  # 7
        with connect(server, last_seq="1") as client:
            assert seqs(client.drain_json()) == [3, 4, 6, 7]
            publish(router, item("source_final", 2, "tạm biệt."))
            assert seqs(client.recv_all_json(1)) == [8]


def test_resume_with_last_seq_too_old_or_beyond_the_latest_sends_only_finals_and_translations():
    server_ctx, _, router, _ = serve({"history_max": 4})
    with server_ctx as (server, _):
        for index in range(1, 4):
            publish(router, item("source_partial", index, f"p{index}"))
            publish(router, item("source_final", index, f"f{index}"))
            publish(router, item("translation", index, f"t{index}", language="en"))
        # lịch sử giữ 4 bản cuối (seq 6..9); last_seq=1 đã quá cũ
        with connect(server, last_seq="1") as old:
            got = old.drain_json()
            assert got and all(m["subtitle"]["kind"] in ("source_final", "translation") for m in got)
            assert seqs(got) == sorted(seqs(got)) and set(seqs(got)) <= {6, 7, 8, 9}
        # last_seq lớn hơn seq hiện có (giao diện nhớ từ lần chạy engine trước)
        with connect(server, "web-2", last_seq="99999") as ahead:
            got = ahead.drain_json()
            assert got and all(m["subtitle"]["kind"] in ("source_final", "translation") for m in got)


def test_a_huge_last_seq_within_18_digits_is_accepted_not_an_error():
    server_ctx, _, router, _ = serve()
    with server_ctx as (server, _):
        publish(router, item("source_final", 1, "x"))
        with connect(server, last_seq="9" * 18) as client:
            assert seqs(client.drain_json()) == [1]


# ---------------------------------------------------------------- nhiều giao diện

def test_three_interfaces_receive_every_message_and_one_closing_does_not_affect_the_others():
    server_ctx, spy, router, _ = serve()
    with server_ctx as (server, _):
        clients = [connect(server, f"web-{i}") for i in range(3)]
        try:
            for index in range(1, 4):
                publish(router, item("source_final", index, f"c{index}"))
            for client in clients:
                assert seqs(client.recv_all_json(3)) == [1, 2, 3]
            clients[0].close()
            assert wait_until(lambda: spy.live() == 2)
            for index in range(4, 7):
                publish(router, item("source_final", index, f"c{index}"))
            for client in clients[1:]:
                assert seqs(client.recv_all_json(3)) == [4, 5, 6]
        finally:
            for client in clients:
                client.abort()


def test_reconnecting_with_the_same_client_id_replaces_the_old_connection():
    server_ctx, spy, router, _ = serve()
    with server_ctx as (server, _):
        old = connect(server, "same-id")
        publish(router, item("source_final", 1, "một"))
        assert seqs(old.recv_all_json(1)) == [1]
        new = connect(server, "same-id", last_seq="1")
        closed = old.wait_closed(5)
        assert closed[0] == "close" and closed[1] == 1000 and closed[2] == "replaced"
        publish(router, item("source_final", 2, "hai"))
        assert seqs(new.recv_all_json(1)) == [2]
        assert wait_until(lambda: spy.live() == 1)
        new.close()
        assert wait_until(lambda: spy.live() == 0)
        assert len(spy.unsubscribed) == len(spy.subscribers) == 2


# ---------------------------------------------------------------- tham số hỏng và giới hạn

BAD_TARGETS = {
    "client_id missing": subtitles_target(None),
    "last_seq missing": subtitles_target(last_seq=None),
    "extra key": subtitles_target(extra="&x=1"),
    "client_id twice": subtitles_target(extra="&client_id=other"),
    "last_seq twice": subtitles_target(extra="&last_seq=1"),
    "client_id upper": subtitles_target("Web-1"),
    "client_id long": subtitles_target("a" * 65),
    "client_id empty": subtitles_target(""),
    "client_id underscore": subtitles_target("web_1"),
    "client_id encoded space": subtitles_target("web%201"),
    "client_id slash": subtitles_target("a%2Fb"),
    "last_seq negative": subtitles_target(last_seq="-1"),
    "last_seq plus": subtitles_target(last_seq="%2B1"),
    "last_seq decimal": subtitles_target(last_seq="1.5"),
    "last_seq word": subtitles_target(last_seq="abc"),
    "last_seq empty": subtitles_target(last_seq=""),
    "last_seq space": subtitles_target(last_seq="1%20"),
    "last_seq arabic digit": subtitles_target(last_seq="%D9%A3"),
    "last_seq too long": subtitles_target(last_seq="1" * 19),
    "bare key": f"/ws/subtitles?client_id=web-1&last_seq=0&token={TOKEN}&flag",
    "empty field": f"/ws/subtitles?client_id=web-1&&last_seq=0&token={TOKEN}",
}


@pytest.mark.parametrize("case", list(BAD_TARGETS))
def test_bad_subscribe_parameters_are_refused_with_http_400_err_validation_before_accept(case):
    server_ctx, spy, *_ = serve()
    with server_ctx as (server, _):
        client = refused(server, BAD_TARGETS[case])
        assert client.rejected == 400, (client.rejected, client.reject_body)
        body = client.reject_json
        assert set(body) == {"code", "message", "details"} and body["code"] == "ERR_VALIDATION"
        assert TOKEN not in json.dumps(body)
        assert spy.subscribed == []
        client.abort()


def test_ws_max_clients_refuses_the_extra_interface_before_accept_but_allows_a_replacement():
    server_ctx, spy, router, _ = serve(ws_max_clients=2)
    with server_ctx as (server, _):
        first, second = connect(server, "web-1"), connect(server, "web-2")
        third = refused(server, subtitles_target("web-3"))
        assert third.rejected == 403 and "web-3" not in spy.subscribed
        third.abort()
        again = connect(server, "web-1")  # cùng client_id thay kết nối cũ, không tính thêm
        assert first.wait_closed(5)[:2] == ("close", 1000)
        publish(router, item())
        assert seqs(again.recv_all_json(1)) == [1] and seqs(second.recv_all_json(1)) == [1]
        again.close()
        assert wait_until(lambda: len([c for c in spy.subscribers if not c.closed]) == 1)
        fourth = connect(server, "web-3")  # chỗ trống sau khi một giao diện đi
        for client in (second, fourth):
            client.close()


# ---------------------------------------------------------------- người nhận chậm

def _big(index: int) -> str:
    return f"{index:04d}-" + "x" * 30000


def test_a_receiver_that_does_not_read_never_slows_the_publisher_nor_the_other_interface():
    server_ctx, spy, router, log = serve({"subscriber_queue_max": 5, "history_max": 50}, ws_send_timeout_s=60.0)
    with server_ctx as (server, _):
        slow, fast = connect(server, "slow", rcvbuf=4096), connect(server, "fast")
        try:
            count = 400
            received: list = []

            def read_fast():
                while True:
                    message = fast.recv_json(60)
                    received.append(message)
                    if message["subtitle"]["kind"] == "source_final":
                        return

            reader = threading.Thread(target=read_fast)
            reader.start()
            durations = []
            for index in range(1, count + 1):
                started = time.monotonic()
                publish(router, item("source_partial", 1, _big(index)))
                durations.append(time.monotonic() - started)
            publish(router, item("source_final", 1, "câu chốt cuối"))
            reader.join(60)
            assert not reader.is_alive()
            assert seqs(received) == sorted(set(seqs(received))) and received[-1]["seq"] == count + 1  # tăng ngặt, không trùng
            assert max(durations) < 1.0, max(durations)
            assert log.of("queue_replaced"), "chữ tạm của người nhận chậm phải bị bỏ theo EXP-002"
            # người nhận chậm bắt đầu đọc: câu chốt vẫn tới, không bao giờ bị bỏ
            final_text, deadline = None, time.monotonic() + 30
            while final_text is None and time.monotonic() < deadline:
                event = slow.recv(2)
                if event is IDLE or event[0] != "text":
                    break
                message = json.loads(event[1])
                if message["subtitle"]["kind"] == "source_final":
                    final_text = message["subtitle"]["text"]
            assert final_text == "câu chốt cuối"
        finally:
            slow.abort()
            fast.abort()


def test_a_receiver_stuck_for_longer_than_ws_send_timeout_is_closed_and_unsubscribed():
    server_ctx, spy, router, _ = serve({"subscriber_queue_max": 5, "history_max": 20}, ws_send_timeout_s=0.5)
    with server_ctx as (server, _):
        stuck = connect(server, "stuck", rcvbuf=4096)
        other = connect(server, "other")
        try:
            seen_texts: list = []
            stop_reading = threading.Event()

            def read_other():
                while not stop_reading.is_set():
                    event = other.recv(0.2)
                    if event is not IDLE and event[0] == "text":
                        seen_texts.append(json.loads(event[1])["subtitle"]["text"][:20])
                    elif event is not IDLE:
                        return

            def flood():
                for index in range(1, 3000):
                    publish(router, item("source_partial", 1, _big(index)))
                    if spy.live() < 2:
                        return
                    time.sleep(0.002)

            reading = threading.Thread(target=read_other)
            reading.start()
            flooding = threading.Thread(target=flood)
            flooding.start()
            assert wait_until(lambda: spy.live() == 1, timeout=30)
            flooding.join(30)
            assert [s.client_id for s in spy.subscribers if s.closed] == ["stuck"]
            publish(router, item("source_final", 1, "vẫn sống"))
            assert wait_until(lambda: "vẫn sống" in seen_texts, 20)
            stop_reading.set()
            reading.join(5)
        finally:
            stuck.abort()
            other.abort()


# ---------------------------------------------------------------- render_ack

def ack(**overrides) -> dict:
    return {"client_id": "web-1", "session_id": SESSION_ID, "seq": 1, "rendered_wall_ms": 1_700_000_000_000, **overrides}


def test_valid_render_ack_makes_exactly_one_ui_rendered_event_with_the_right_fields():
    server_ctx, spy, router, log = serve()
    with server_ctx as (server, _), connect(server) as client:
        client.send_json(ack(seq=5, rendered_wall_ms=1_700_000_000_123))
        assert wait_until(lambda: len(log.of("ui_rendered")) == 1)
        time.sleep(0.2)
        (event,) = log.of("ui_rendered")
        assert (event["stage"], event["session_id"], event["count"]) == ("ui", SESSION_ID, 5)
        assert event["peer_wall_ms"] == 1_700_000_000_123 and event["client_id"] == "web-1"
        client.send_json(ack(seq=6, session_id=OTHER_SESSION_ID))
        assert wait_until(lambda: len(log.of("ui_rendered")) == 2)
        assert spy.live() == 1


MALFORMED_ACKS = {
    "not json": lambda c: c.send_text("{not json"),
    "json list": lambda c: c.send_json([ack()]),
    "json string": lambda c: c.send_json("render_ack"),
    "json null": lambda c: c.send_text("null"),
    "missing key": lambda c: c.send_json({k: v for k, v in ack().items() if k != "seq"}),
    "extra key": lambda c: c.send_json(ack(extra=1)),
    "seq bool": lambda c: c.send_json(ack(seq=True)),
    "seq string": lambda c: c.send_json(ack(seq="1")),
    "bad session": lambda c: c.send_json(ack(session_id="nope")),
    "other client_id": lambda c: c.send_json(ack(client_id="web-2")),
    "client_id uppercase": lambda c: c.send_json(ack(client_id="WEB-1")),
    "binary frame": lambda c: c.send_bytes(json.dumps(ack()).encode()),
    "deep nesting": lambda c: c.send_text("[" * 1200 + "]" * 1200),
}


@pytest.mark.parametrize("case", list(MALFORMED_ACKS))
def test_malformed_render_ack_is_dropped_with_one_content_free_stderr_line_and_the_connection_lives(case, capfd):
    server_ctx, spy, router, log = serve()
    with server_ctx as (server, _), connect(server) as client:
        capfd.readouterr()
        MALFORMED_ACKS[case](client)
        time.sleep(0.4)
        assert log.of("ui_rendered") == []
        publish(router, item())
        assert seqs(client.recv_all_json(1)) == [1], "kết nối phải còn sống"
        assert spy.live() == 1
        err = capfd.readouterr().err
    assert err.count("ignored malformed render_ack") == 1, err
    assert SESSION_ID not in err and TOKEN not in err and "web-2" not in err and "nope" not in err


def test_malformed_ack_writes_exactly_one_line_per_bad_frame(capfd):
    server_ctx, *_ = serve()
    with server_ctx as (server, _), connect(server) as client:
        capfd.readouterr()
        for _ in range(3):
            client.send_text("{broken")
        time.sleep(0.5)
        err = capfd.readouterr().err
    assert err.count("ignored malformed render_ack") == 3


def test_a_frame_over_ws_max_message_bytes_closes_the_connection_with_1009():
    server_ctx, spy, router, log = serve()
    with server_ctx as (server, _), connect(server) as client:
        client.send_text(json.dumps(ack(client_id="web-1")) + " " * 5000)
        closed = client.wait_closed(5)
        assert closed[0] == "close" and closed[1] == 1009
        assert wait_until(lambda: spy.live() == 0) and log.of("ui_rendered") == []


# ---------------------------------------------------------------- dọn dẹp

def _threads() -> int:
    return threading.active_count()


def test_every_way_a_connection_ends_unsubscribes_exactly_once_and_leaves_no_thread():
    server_ctx, spy, router, _ = serve()
    with server_ctx as (server, _):
        publish(router, item())
        baseline = _threads()
        # đóng lịch sự
        polite = connect(server, "polite")
        polite.close()
        # đứt đột ngột
        sudden = connect(server, "sudden")
        sudden.abort()
        # bị thay
        first, second = connect(server, "dup"), connect(server, "dup")
        first.abort()
        second.abort()
        # đóng khi đang có tin chờ
        busy = connect(server, "busy")
        for index in range(20):
            publish(router, item("source_final", index + 1, f"b{index}"))
        busy.abort()
        assert wait_until(lambda: spy.live() == 0, 10)
        assert wait_until(lambda: len(spy.unsubscribed) == len(spy.subscribers), 10)
        assert len({id(s) for s in spy.unsubscribed}) == len(spy.unsubscribed), "mỗi người nhận hủy đúng một lần"
        assert wait_until(lambda: _threads() <= baseline, 10), (baseline, _threads())
        assert not [t for t in threading.enumerate() if t.name.startswith("ws-pump-")]


def test_shutdown_closes_every_connection_with_1001_unsubscribes_and_returns_quickly():
    router, log = real_publish_router()
    spy = SpyRouter(router)
    ctx = running_server(routers_with_publish(spy), make_config())
    server, _ = ctx.__enter__()
    clients = [connect(server, f"web-{i}") for i in range(3)]
    exited = threading.Event()

    def stop():
        ctx.__exit__(None, None, None)
        exited.set()

    started = time.monotonic()
    threading.Thread(target=stop).start()
    try:
        for client in clients:
            closed = client.wait_closed(5)
            assert closed[0] == "close" and closed[1] == 1001, closed
        assert exited.wait(8), "tắt máy chủ phải xong trong vài giây dù có kết nối mở"
        assert time.monotonic() - started < 6
        assert spy.live() == 0 and len(spy.unsubscribed) == 3
        assert not [t for t in threading.enumerate() if t.name.startswith("ws-pump-")]
    finally:
        for client in clients:
            client.abort()


# ---------------------------------------------------------------- không lộ token / chữ phụ đề

def test_token_and_subtitle_text_never_reach_stderr_or_logging(capfd, caplog):
    secret_text = "câu-nói-bí-mật-xyz"
    server_ctx, spy, router, _ = serve()
    caplog.set_level(0)
    with server_ctx as (server, _):
        capfd.readouterr()
        with connect(server) as good:
            publish(router, item("source_final", 1, secret_text))
            good.recv_all_json(1)
            good.send_text("{bad")
            good.send_json(ack())
        refused(server, subtitles_target(token="wrong-token")).abort()
        refused(server, subtitles_target("BAD")).abort()
        refused(server, subtitles_target(), origin="http://evil.example").abort()
        time.sleep(0.3)
    err = capfd.readouterr().err
    logged = "\n".join(record.getMessage() for record in caplog.records)
    for blob in (err, logged):
        assert TOKEN not in blob and "wrong-token" not in blob and secret_text not in blob


# ---------------------------------------------------------------- POST /clock/probe qua HTTP thật

def test_clock_probe_over_http_goes_through_the_guard_and_answers_200_or_400():
    server_ctx, spy, router, log = serve()
    with server_ctx as (server, _):
        body = json.dumps({"client_id": "web-1", "client_wall_ms": 1_000_250}).encode()
        headers = {"X-LT-Token": TOKEN, "Content-Type": "application/json"}
        status, _, data = raw_request(server.port, "POST", "/clock/probe", headers=headers, body=body)
        assert status == 200
        reply = json.loads(data)
        assert list(reply) == ["client_wall_ms", "engine_wall_ms"] and reply["client_wall_ms"] == 1_000_250
        (event,) = log.of("clock_offset_estimated")
        assert event["client_id"] == "web-1" and event["clock_offset_ms"] == 1_000_250 - reply["engine_wall_ms"]
        status, _, data = raw_request(server.port, "POST", "/clock/probe", headers=headers, body=b'{"client_id":"web-1"}')
        assert status == 400 and json.loads(data)["code"] == "ERR_VALIDATION"
        status, _, _ = raw_request(server.port, "POST", "/clock/probe", headers={"Content-Type": "application/json"}, body=body)
        assert status == 401
        assert len(log.of("clock_offset_estimated")) == 1


def test_a_replaced_connection_finishing_does_not_free_the_slot_of_its_replacement():
    server_ctx, spy, router, _ = serve(ws_max_clients=2)
    with server_ctx as (server, _):
        old, other = connect(server, "web-1"), connect(server, "web-2")
        new = connect(server, "web-1")
        assert old.wait_closed(5)[:2] == ("close", 1000)
        old.abort()
        assert wait_until(lambda: len(spy.unsubscribed) >= 1)
        time.sleep(0.3)  # đủ để dọn dẹp của kết nối cũ chạy xong
        third = refused(server, subtitles_target("web-3"))
        assert third.rejected == 403, "chỗ của kết nối thay thế vẫn phải được tính"
        third.abort()
        new.abort()
        other.abort()
