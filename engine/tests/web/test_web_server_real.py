"""Việc 3 mục 5, 7 và W10-W15: máy chủ uvicorn thật trên 127.0.0.1:0, launcher, token không lộ."""
from __future__ import annotations

import io
import json
import logging
import socket
import threading
import time
from contextlib import redirect_stderr

import pytest

from cross_cutting.web_server import launcher
from cross_cutting.web_server.launcher import LocalServer, bind_loopback_socket, page_url, stop_active_session

from web_support import TOKEN, FakeRouter, auth, create_app, fake_routers, make_config, raw_request, running_server


def test_server_binds_only_loopback_and_a_second_bind_to_the_same_port_fails():
    with running_server() as (server, _):
        assert server._sock.getsockname()[0] == "127.0.0.1" and server.port == server._sock.getsockname()[1] > 0
        with pytest.raises(OSError):
            bind_loopback_socket(server.port)
        other = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            with pytest.raises(OSError):
                other.bind(("127.0.0.1", server.port))
        finally:
            other.close()


def test_socket_has_no_reuseaddr_and_port_zero_gives_distinct_ports():
    first, second = bind_loopback_socket(0), bind_loopback_socket(0)
    try:
        assert first.getsockname()[1] != second.getsockname()[1]
        assert first.getsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR) == 0
        assert first.getsockname()[0] == "127.0.0.1"
    finally:
        first.close(), second.close()


def test_vietnamese_response_body_is_intact_utf8_over_a_real_socket():
    routers = fake_routers()
    routers["manage_settings"].script["get_settings"] = (200, {"ui_language": "vi", "ghi_chú": "Phụ đề trực tiếp — Đà Nẵng ✓"})
    with running_server(routers) as (server, _):
        status, headers, body = raw_request(server.port, "GET", "/settings", headers={"X-LT-Token": TOKEN})
    assert status == 200 and headers["content-type"] == "application/json; charset=utf-8"
    assert json.loads(body.decode("utf-8"))["ghi_chú"] == "Phụ đề trực tiếp — Đà Nẵng ✓"


def test_vietnamese_request_body_reaches_the_router_intact():
    with running_server() as (server, routers):
        payload = json.dumps({"text": "Xin chào, thế giới"}, ensure_ascii=False).encode("utf-8")
        status, _, _ = raw_request(server.port, "PUT", "/glossary",
                                   headers={"X-LT-Token": TOKEN, "Content-Type": "application/json"}, body=payload)
    assert status == 200 and routers["manage_glossary"].calls == [("save_glossary", ({"text": "Xin chào, thế giới"},))]


@pytest.mark.parametrize("host,origin,expected", [
    (None, None, 200), ("evil.example:1", None, 401), ("127.0.0.1:1", None, 401), ("localhost", None, 401),
    (None, "http://evil.example", 401), (None, "null", 401), ("evil.example", "http://evil.example", 401),
])
def test_raw_host_and_origin_over_a_real_socket(host, origin, expected):
    with running_server() as (server, _):
        headers = {"X-LT-Token": TOKEN}
        if origin:
            headers["Origin"] = origin
        status, _, _ = raw_request(server.port, "GET", "/settings", headers=headers, host=host)
    assert status == expected


def test_localhost_host_header_with_the_real_port_is_accepted():
    with running_server() as (server, _):
        status, _, _ = raw_request(server.port, "GET", "/settings", headers={"X-LT-Token": TOKEN}, host=f"localhost:{server.port}")
    assert status == 200


def test_get_with_token_on_an_unknown_path_is_404_not_a_page():
    with running_server() as (server, _):
        assert raw_request(server.port, "GET", "/machine/unknown", headers={"X-LT-Token": TOKEN})[0] == 404
        assert raw_request(server.port, "GET", "/machine/unknown", headers={"X-LT-Token": "wrong"})[0] == 401
        assert raw_request(server.port, "GET", "/machine/unknown")[0] == 200  # điều hướng của trình duyệt: trang chẩn đoán


def test_token_never_appears_in_stderr_stdout_or_logging(capfd, caplog):
    secret = "SECRET-TOKEN-VALUE-xyz-98765"
    caplog.set_level(logging.DEBUG)
    routers = fake_routers()
    routers["translate_live"].script["start_session"] = RuntimeError(secret)
    with running_server(routers, token=secret) as (server, _):
        for query in ("", f"?token={secret}"):
            raw_request(server.port, "GET", "/settings" + query, headers={"X-LT-Token": secret})
            raw_request(server.port, "GET", "/settings" + query)
            raw_request(server.port, "GET", "/diagnostics/download" + query)
        raw_request(server.port, "POST", "/session/start", headers={"X-LT-Token": secret, "Content-Type": "application/json"}, body=b"{}")
        raw_request(server.port, "GET", "/", headers={"Origin": f"http://evil/{secret}"})
        raw_request(server.port, "GET", "/nope", headers={"X-LT-Token": "other-" + secret})
    captured = capfd.readouterr()
    assert secret not in captured.out + captured.err + caplog.text
    assert "GET /settings" not in captured.err  # nhật ký truy cập của uvicorn tắt


def test_fixed_port_busy_exits_with_code_1_and_prints_to_stderr(capfd):
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.bind(("127.0.0.1", 0))
    blocker.listen(1)
    try:
        port = blocker.getsockname()[1]
        code = launcher.run_web(lambda p: None, make_config(server_port=port), TOKEN, open_browser=False)
    finally:
        blocker.close()
    assert code == 1
    assert "cannot bind 127.0.0.1" in capfd.readouterr().err


def test_page_url_uses_a_fragment_not_a_query():
    url = page_url(4321, "tok_en-1")
    assert url == "http://127.0.0.1:4321/#api=http%3A%2F%2F127.0.0.1%3A4321&token=tok_en-1"
    assert "?" not in url


class _RecordingServer(LocalServer):
    last = None

    def __init__(self, app, sock, web_config=None):
        super().__init__(app, sock, web_config)
        type(self).last = self


def _wait_until_thread_gone(name: str, timeout: float) -> None:
    """Bounded wait until no live thread has this name (call only after an event proving it started)."""
    deadline = time.monotonic() + timeout
    while any(t.name == name for t in threading.enumerate()):
        assert time.monotonic() < deadline, f"thread {name!r} still running"
        time.sleep(0.005)


def _run_web_in_thread(monkeypatch, config, **kwargs):
    monkeypatch.setattr(launcher, "LocalServer", _RecordingServer)
    _RecordingServer.last = None
    result = {}
    routers = fake_routers()

    def target():
        result["code"] = launcher.run_web(
            lambda port: create_app(routers, config, TOKEN, port), config, TOKEN, **kwargs)

    thread = threading.Thread(target=target)
    thread.start()
    return thread, result


def test_run_web_announces_once_opens_the_browser_after_start_and_shuts_down_cleanly(monkeypatch, capfd):
    opened, shutdowns = [], []
    started_when_opened = []

    def opener(url):
        opened.append(url)
        started_when_opened.append(_RecordingServer.last.started)

    thread, result = _run_web_in_thread(monkeypatch, make_config(), open_browser=True, browser_opener=opener,
                                        on_shutdown=lambda: shutdowns.append(1))
    deadline = time.monotonic() + 10
    while not opened and time.monotonic() < deadline:
        time.sleep(0.02)
    server = _RecordingServer.last
    assert opened and started_when_opened == [True]
    assert opened[0] == page_url(server.port, TOKEN)
    server.request_exit()
    thread.join(timeout=15)
    assert not thread.is_alive() and result["code"] == 0 and shutdowns == [1]
    err = capfd.readouterr().err
    assert err.count("listening: ") == 1 and err.count(TOKEN) == 1


def test_run_web_with_no_browser_never_calls_the_opener(monkeypatch, capfd):
    opened = []
    thread, result = _run_web_in_thread(monkeypatch, make_config(), open_browser=False, browser_opener=opened.append)
    deadline = time.monotonic() + 10
    while "listening: " not in capfd.readouterr().err and time.monotonic() < deadline:
        time.sleep(0.02)
    _RecordingServer.last.request_exit()
    thread.join(timeout=15)
    assert opened == [] and result["code"] == 0


def test_browser_open_failure_is_only_a_warning(monkeypatch, capfd):
    attempted = threading.Event()

    def broken(_url):
        attempted.set()
        raise OSError("no browser")

    thread, result = _run_web_in_thread(monkeypatch, make_config(), open_browser=True, browser_opener=broken)
    # Deterministic: wait for the announce thread to finish, then read stderr once. Polling capfd.readouterr()
    # while that thread writes truncates the capture file under the writer (lost/garbled lines, flaky 1/8).
    assert attempted.wait(10), "browser opener was never called"
    _wait_until_thread_gone("web-announce", timeout=10)
    seen = capfd.readouterr().err
    server = _RecordingServer.last
    assert raw_request(server.port, "GET", "/settings", headers=auth())[0] == 200  # engine vẫn chạy
    server.request_exit()
    thread.join(timeout=15)
    assert "cannot open the browser (OSError)" in seen and result["code"] == 0


class _LiveStub:
    def __init__(self, state, fail=None):
        self.state, self.fail, self.stopped = state, fail, []

    def get_session_state(self):
        if self.fail:
            raise self.fail
        return 200, self.state

    def stop_session(self, payload):
        self.stopped.append(payload)
        return 200, {}


def test_stop_active_session_stops_only_a_running_session():
    running = _LiveStub({"active": True, "current": {"session_id": "s-1"}})
    stop_active_session(running)
    assert running.stopped == [{"session_id": "s-1"}]
    idle = _LiveStub({"active": False, "current": None})
    stop_active_session(idle)
    assert idle.stopped == []


def test_stop_active_session_never_raises(capfd):
    stop_active_session(_LiveStub(None, fail=RuntimeError("boom")))
    assert "RuntimeError" in capfd.readouterr().err
