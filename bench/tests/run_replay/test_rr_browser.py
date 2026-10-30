"""BrowserSession (adapter Playwright) với Playwright và psutil GIẢ, cộng một test trình duyệt thật bật bằng LT_BENCH_BROWSER_TEST=1.

Test trình duyệt thật chỉ mở một trang tĩnh do chính test dựng trên 127.0.0.1 (không cần engine). Mặc định bỏ qua vì máy kiểm của
Orchestrator không có Edge.
"""
from __future__ import annotations

import http.server
import os
import sys
import threading
import types

import pytest

from workflows.run_replay.adapters import BrowserFactory, BrowserSession
from workflows.run_replay.entities import BrowserUnavailable

NAMES = ("msedge.exe", "chrome.exe", "chromium", "headless_shell")
SECRET_URL = "http://127.0.0.1:1/#api=x&token=SECRETTOKEN123"


# ---------------------------------------------------------------- psutil giả
class FakeError(Exception):
    pass


class FakeProc:
    def __init__(self, pid: int, name: str, denied: bool = False) -> None:
        self.pid, self._name, self._denied = pid, name, denied
        self.affinity: list[int] | None = None

    def name(self) -> str:
        return self._name

    def cpu_affinity(self, cpus) -> None:
        if self._denied:
            raise FakeError("access denied")
        self.affinity = list(cpus)


class FakePsutil:
    Error = FakeError

    def __init__(self) -> None:
        self.children: list[FakeProc] = []
        outer = self

        class Process:
            def __init__(self, pid=None) -> None:
                pass

            def children(self, recursive=False):
                return list(outer.children)

        self.Process = Process


@pytest.fixture
def psutil_fake(monkeypatch):
    fake = FakePsutil()
    monkeypatch.setitem(sys.modules, "psutil", fake)
    return fake


# ---------------------------------------------------------------- Playwright giả
class FakePage:
    def __init__(self, log, fail_goto: bool) -> None:
        self._log, self._fail = log, fail_goto

    def goto(self, url, wait_until=None, timeout=None) -> None:
        self._log.append(("goto", url, wait_until, timeout))
        if self._fail:
            raise RuntimeError(f"net::ERR_CONNECTION_REFUSED at {url}")


class FakeContext:
    def __init__(self, log, fail_goto: bool, fail_close: bool) -> None:
        self._log, self._fail_goto, self._fail_close = log, fail_goto, fail_close

    def new_page(self) -> FakePage:
        return FakePage(self._log, self._fail_goto)

    def close(self) -> None:
        self._log.append(("context.close",))
        if self._fail_close:
            raise RuntimeError("boom")


class FakeBrowserObject:
    version = "130.0.2849.80"

    def __init__(self, log, fail_goto: bool, fail_close: bool) -> None:
        self._log, self._fail_goto, self._fail_close = log, fail_goto, fail_close

    def new_context(self, viewport=None) -> FakeContext:
        self._log.append(("new_context", viewport))
        return FakeContext(self._log, self._fail_goto, self._fail_close)

    def close(self) -> None:
        self._log.append(("browser.close",))


class FakeChromium:
    def __init__(self, log, fail_launch: bool, fail_goto: bool, fail_close: bool, on_launch) -> None:
        self._log, self._fail_launch, self._fail_goto, self._fail_close = log, fail_launch, fail_goto, fail_close
        self._on_launch = on_launch

    def launch(self, channel=None, headless=None, timeout=None) -> FakeBrowserObject:
        self._log.append(("launch", channel, headless, timeout))
        if self._fail_launch:
            raise RuntimeError(f"Executable doesn't exist; see {SECRET_URL}")
        self._on_launch()
        return FakeBrowserObject(self._log, self._fail_goto, self._fail_close)


@pytest.fixture
def playwright_fake(monkeypatch, psutil_fake):
    state = types.SimpleNamespace(log=[], fail_launch=False, fail_goto=False, fail_close=False, spawn=lambda: None)

    class Driver:
        def __init__(self) -> None:
            self.chromium = FakeChromium(state.log, state.fail_launch, state.fail_goto, state.fail_close,
                                         lambda: state.spawn())

        def stop(self) -> None:
            state.log.append(("playwright.stop",))

    class Starter:
        def start(self) -> Driver:
            return Driver()

    import playwright.sync_api as sync_api

    monkeypatch.setattr(sync_api, "sync_playwright", lambda: Starter())
    return state


def session(**over) -> BrowserSession:
    args = dict(channel="msedge", headless=True, width=1280, height=720, timeout_ms=5000, process_names=NAMES)
    args.update(over)
    return BrowserSession(**args)


# ---------------------------------------------------------------- mở, đóng
def test_launch_uses_the_channel_headless_flag_and_a_fresh_context(playwright_fake):
    browser = session()
    browser.launch()
    assert ("launch", "msedge", True, 5000) in playwright_fake.log
    assert ("new_context", {"width": 1280, "height": 720}) in playwright_fake.log
    assert browser.version == "130.0.2849.80"


def test_open_page_goes_to_the_url_and_waits_only_for_the_commit(playwright_fake):
    browser = session()
    browser.launch()
    browser.open_page("http://127.0.0.1:9/#a=b&view=subtitles_only")
    assert ("goto", "http://127.0.0.1:9/#a=b&view=subtitles_only", "commit", 5000) in playwright_fake.log


def test_close_runs_context_then_browser_then_driver_and_may_be_called_twice(playwright_fake):
    browser = session()
    browser.launch()
    browser.close()
    browser.close()
    order = [entry[0] for entry in playwright_fake.log if entry[0].endswith(("close", "stop"))]
    assert order == ["context.close", "browser.close", "playwright.stop"]


def test_close_swallows_errors_and_still_stops_the_driver(playwright_fake):
    playwright_fake.fail_close = True
    browser = session()
    browser.launch()
    browser.close()
    assert ("playwright.stop",) in playwright_fake.log


def test_a_launch_failure_reports_only_the_error_class_never_the_message(playwright_fake):
    playwright_fake.fail_launch = True
    browser = session()
    with pytest.raises(BrowserUnavailable) as caught:
        browser.launch()
    assert caught.value.reason == "RuntimeError" and "SECRETTOKEN123" not in repr(caught.value) + str(caught.value)
    assert ("playwright.stop",) in playwright_fake.log                         # đã dọn driver


def test_an_open_failure_reports_only_the_error_class_never_the_url(playwright_fake):
    playwright_fake.fail_goto = True
    browser = session()
    browser.launch()
    with pytest.raises(BrowserUnavailable) as caught:
        browser.open_page(SECRET_URL)
    assert caught.value.reason == "RuntimeError" and "SECRETTOKEN123" not in repr(caught.value) + str(caught.value)
    assert caught.value.__cause__ is None and caught.value.__suppress_context__


# ---------------------------------------------------------------- ghim nhân
def test_only_browser_processes_born_after_the_launch_are_pinned(playwright_fake, psutil_fake):
    old = FakeProc(10, "msedge.exe")                         # đã có trước lúc mở: không phải của lần chạy này
    other = FakeProc(11, "python.exe")
    psutil_fake.children = [old, other]
    born = [FakeProc(20, "msedge.exe"), FakeProc(21, "MSEDGE.EXE"), FakeProc(22, "headless_shell"), FakeProc(23, "chromium")]
    playwright_fake.spawn = lambda: psutil_fake.children.extend(born)
    browser = session()
    browser.launch()
    browser.repin([0, 1])
    assert [p.affinity for p in born] == [[0, 1]] * 4
    assert old.affinity is None and other.affinity is None
    assert browser.pinned_count == 4


def test_processes_that_appear_later_are_pinned_by_the_next_pass_and_counted_once(playwright_fake, psutil_fake):
    browser = session()
    browser.launch()
    first = FakeProc(30, "msedge.exe")
    psutil_fake.children = [first]
    browser.repin([0])
    browser.repin([0])
    late = FakeProc(31, "msedge.exe")
    psutil_fake.children.append(late)
    browser.repin([0])
    assert browser.pinned_count == 2 and late.affinity == [0]


def test_a_process_that_refuses_the_affinity_is_skipped_not_counted_and_does_not_raise(playwright_fake, psutil_fake):
    browser = session()
    browser.launch()
    denied, fine = FakeProc(40, "msedge.exe", denied=True), FakeProc(41, "msedge.exe")
    psutil_fake.children = [denied, fine]
    browser.repin([0])
    assert browser.pinned_count == 1 and fine.affinity == [0]


def test_pin_repeats_during_the_settle_window(playwright_fake, psutil_fake):
    browser = session()
    browser.launch()
    calls = []
    original = browser.repin
    browser.repin = lambda cpus: (calls.append(1), original(cpus))[1]
    browser.pin([0], 120, 20)
    assert len(calls) >= 3


def test_the_factory_builds_a_new_session_each_time():
    factory = BrowserFactory("msedge", True, 1280, 720, 5000, NAMES)
    a, b = factory.new(), factory.new()
    assert a is not b and isinstance(a, BrowserSession)


# ---------------------------------------------------------------- trình duyệt thật (bật bằng LT_BENCH_BROWSER_TEST=1)
@pytest.mark.browser
@pytest.mark.skipif(os.environ.get("LT_BENCH_BROWSER_TEST") != "1", reason="cần Edge; bật bằng LT_BENCH_BROWSER_TEST=1")
def test_real_edge_opens_a_static_page_pins_its_process_tree_and_closes():
    import psutil

    hits: list[str] = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):                                         # noqa: N802
            hits.append(self.path)
            body = b"<html><body>static page for the bench browser test</body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    browser = BrowserSession("msedge", True, 800, 600, 60000, NAMES)
    try:
        browser.launch()
        assert re_version(browser.version)
        browser.pin([0], 500, 50)
        browser.open_page(f"http://127.0.0.1:{server.server_port}/static.html")
        browser.pin([0], 500, 50)
        deadline = __import__("time").monotonic() + 10
        while not hits and __import__("time").monotonic() < deadline:
            __import__("time").sleep(0.05)
        assert hits and hits[0] == "/static.html"
        assert browser.pinned_count >= 1
        pinned = [p for p in browser._browser_processes() if p.pid in browser._pinned]
        assert pinned and all(p.cpu_affinity() == [0] for p in pinned)
        pids = [p.pid for p in browser._browser_processes() if p.pid not in browser._before]
    finally:
        browser.close()
        server.shutdown()
    deadline = __import__("time").monotonic() + 10
    while any(psutil.pid_exists(pid) for pid in pids) and __import__("time").monotonic() < deadline:
        __import__("time").sleep(0.1)
    assert not any(psutil.pid_exists(pid) for pid in pids)


def re_version(text: str) -> bool:
    import re

    return re.fullmatch(r"\d+(\.\d+){2,3}", text) is not None
