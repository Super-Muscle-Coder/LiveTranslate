"""E-010 Việc 3, 5, 6 và 8.1-8.2: vòng đời chế độ desktop với cửa sổ/máy chủ/mutex GIẢ (đối tượng thay cho pywebview)."""
from __future__ import annotations

import sys
import threading
import time
import tomllib
import uuid
from pathlib import Path

import pytest

from cross_cutting.desktop_shell import adapters
from cross_cutting.desktop_shell.config import DesktopConfig
from cross_cutting.desktop_shell.services import DesktopPorts, run_desktop

ENGINE_TOML = Path(__file__).resolve().parents[2] / "configs" / "engine.toml"


def desktop_config(**override) -> DesktopConfig:
    values = tomllib.loads(ENGINE_TOML.read_text(encoding="utf-8"))["desktop"]
    values.update(watch_poll_interval_s=0.02, server_stop_timeout_s=1, **override)
    return DesktopConfig.from_values(values)


class FakeServer:
    ui_url = "http://127.0.0.1:1/#api=x&token=t"

    def __init__(self, order: list, stops_ok=True):
        self.order, self.stops_ok, self._alive = order, stops_ok, True

    def alive(self):
        return self._alive

    def die(self):
        self._alive = False

    def stop(self, timeout_s):
        self.order.append("server.stop")
        self._alive = False
        return self.stops_ok


class FakeShell:
    """Thay pywebview: run() chặn tới khi close() hoặc `script` kết thúc."""

    def __init__(self, order: list, script=None, raises=None, shows=True):
        self.order, self.script, self.raises, self.shows = order, script, raises, shows
        self.shown = False
        self.spec = None
        self._closed = threading.Event()

    def run(self, spec):
        self.spec = spec
        self.order.append("shell.run")
        if self.raises is not None:
            if self.shows:
                self.shown = True
            raise self.raises
        if self.shows:
            self.shown = True
        if self.script is not None:
            self.script(self)
        self._closed.wait(5)

    def close(self):
        self.order.append("shell.close")
        self._closed.set()


class FakeLock:
    def __init__(self, free=True):
        self.free, self.names, self.released = free, [], 0

    def acquire(self, name):
        self.names.append(name)
        return self.free

    def release(self):
        self.released += 1


def make(order, shell, server=None, lock=None, webview2="1.0", fallback_code=77):
    server = server or FakeServer(order)
    lock = lock or FakeLock()
    boxes: list = []
    ports = DesktopPorts(
        shell=shell, lock=lock, webview2_version=lambda: webview2, message_box=lambda t, m: boxes.append((t, m)),
        start_server=lambda: order.append("server.start") or server, stop_session=lambda: order.append("session.stop"),
        fallback_to_web=lambda: order.append("fallback") or fallback_code, js_api=object(),
    )
    return ports, server, lock, boxes


def test_closing_the_window_stops_the_server_then_the_session_and_exits_0(tmp_path):
    order: list = []
    shell = FakeShell(order, script=lambda s: None)
    shell._closed.set()  # người dùng đóng cửa sổ: run() trả về
    ports, server, lock, _ = make(order, shell)
    assert run_desktop(desktop_config(), ports, data_root=str(tmp_path), storage_path=str(tmp_path / "webview2")) == 0
    assert order == ["server.start", "shell.run", "server.stop", "session.stop"]
    assert lock.released == 1
    assert shell.spec.url == server.ui_url and shell.spec.storage_path == str(tmp_path / "webview2")
    assert (shell.spec.title, shell.spec.width, shell.spec.height) == ("Live Translate", 1100, 760)


def test_background_server_dying_closes_the_window_and_exits_nonzero(tmp_path):
    order: list = []
    shell = FakeShell(order)
    ports, server, _, _ = make(order, shell)
    threading.Timer(0.1, server.die).start()
    config = desktop_config()
    code = run_desktop(config, ports, data_root=str(tmp_path), storage_path="s")
    assert code == config.exit_code_shell_failed != 0
    assert "shell.close" in order and order[-2:] == ["server.stop", "session.stop"]


def test_exception_after_the_window_was_shown_does_not_fall_back_and_exits_nonzero(tmp_path):
    order: list = []
    ports, _, lock, _ = make(order, FakeShell(order, raises=RuntimeError("boom"), shows=True))
    config = desktop_config()
    assert run_desktop(config, ports, data_root=str(tmp_path), storage_path="s") == config.exit_code_shell_failed
    assert "fallback" not in order and lock.released == 1 and order[-2:] == ["server.stop", "session.stop"]


def test_exception_before_the_window_shows_falls_back_to_web_after_stopping_the_server(tmp_path):
    order: list = []
    ports, _, lock, _ = make(order, FakeShell(order, raises=RuntimeError("no webview2"), shows=False))
    assert run_desktop(desktop_config(), ports, data_root=str(tmp_path), storage_path="s") == 77
    assert order == ["server.start", "shell.run", "server.stop", "session.stop", "fallback"]
    assert lock.released == 1


def test_start_returning_without_ever_showing_also_falls_back(tmp_path):
    order: list = []
    shell = FakeShell(order, script=lambda s: None, shows=False)
    shell._closed.set()
    ports, _, _, _ = make(order, shell)
    assert run_desktop(desktop_config(), ports, data_root=str(tmp_path), storage_path="s") == 77
    assert order[-1] == "fallback"


def test_missing_webview2_falls_back_before_anything_is_created(tmp_path, capsys):
    order: list = []
    ports, _, lock, _ = make(order, FakeShell(order), webview2=None)
    assert run_desktop(desktop_config(), ports, data_root=str(tmp_path), storage_path="s") == 77
    assert order == ["fallback"] and lock.released == 1
    assert "WebView2" in capsys.readouterr().err


def test_fallback_works_without_stderr(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "stderr", None)
    monkeypatch.setattr(sys, "stdout", None)
    order: list = []
    ports, _, _, _ = make(order, FakeShell(order), webview2=None)
    assert run_desktop(desktop_config(), ports, data_root=str(tmp_path), storage_path="s") == 77


def test_second_instance_shows_a_message_and_exits_with_the_named_code(tmp_path):
    order: list = []
    ports, _, lock, boxes = make(order, FakeShell(order), lock=FakeLock(free=False))
    config = desktop_config()
    code = run_desktop(config, ports, data_root=str(tmp_path), storage_path="s")
    assert code == config.exit_code_instance_busy and code not in (0, 1)
    assert order == [] and boxes == [(config.instance_busy_title, config.instance_busy_message)]


def test_server_start_failure_exits_nonzero_without_opening_a_window(tmp_path):
    order: list = []
    ports, _, lock, _ = make(order, FakeShell(order))
    ports = DesktopPorts(**{**ports.__dict__, "start_server": lambda: (_ for _ in ()).throw(OSError("bind"))})
    config = desktop_config()
    assert run_desktop(config, ports, data_root=str(tmp_path), storage_path="s") == config.exit_code_shell_failed
    assert "shell.run" not in order and lock.released == 1


def test_server_that_does_not_stop_in_time_is_reported_but_exit_stays_0(tmp_path, capsys):
    order: list = []
    shell = FakeShell(order, script=lambda s: None)
    shell._closed.set()
    ports, _, _, _ = make(order, shell, server=FakeServer(order, stops_ok=False))
    assert run_desktop(desktop_config(), ports, data_root=str(tmp_path), storage_path="s") == 0
    assert "did not stop in time" in capsys.readouterr().err


# ---- mutex thật (Windows): cùng data_root chặn nhau, khác data_root chạy song song ----

pytestmark_windows = pytest.mark.skipif(sys.platform != "win32", reason="named mutex is a Windows API")


def test_mutex_name_depends_on_the_resolved_data_root_only(tmp_path):
    a = adapters.mutex_name("P.", str(tmp_path / "x"))
    assert a == adapters.mutex_name("P.", str(tmp_path / "x" / ".." / "x"))
    assert a != adapters.mutex_name("P.", str(tmp_path / "y")) and a.startswith("P.")


@pytestmark_windows
def test_real_mutex_blocks_the_same_name_and_not_another():
    name = "Local\\LiveTranslateTest." + uuid.uuid4().hex
    first, second, other = adapters.InstanceLock(), adapters.InstanceLock(), adapters.InstanceLock()
    assert first.acquire(name) is True
    assert second.acquire(name) is False
    assert other.acquire(name + ".other") is True
    first.release()
    assert second.acquire(name) is True
    for lock in (second, other):
        lock.release()


@pytestmark_windows
def test_webview2_version_reads_the_registry_only():
    version = adapters.webview2_version(desktop_config().webview2_client_id)
    assert version is None or version[0].isdigit()
    assert adapters.webview2_version("{00000000-0000-0000-0000-000000000000}") is None


def test_config_rejects_missing_or_extra_keys():
    values = tomllib.loads(ENGINE_TOML.read_text(encoding="utf-8"))["desktop"]
    with pytest.raises(ValueError):
        DesktopConfig.from_values({k: v for k, v in values.items() if k != "window_title"})
    with pytest.raises(ValueError):
        DesktopConfig.from_values({**values, "extra": 1})


def test_real_background_server_alive_reflects_the_thread():
    from cross_cutting.web_server.launcher import BackgroundServer

    stop = threading.Event()

    class Inner:
        def request_exit(self):
            stop.set()

    thread = threading.Thread(target=stop.wait, daemon=True)
    thread.start()
    background = BackgroundServer(Inner(), thread, "http://x")
    assert background.alive() is True
    assert background.stop(2) is True
    time.sleep(0.05)
    assert background.alive() is False


def test_pywebview_shell_passes_safe_options_to_pywebview(monkeypatch):
    """Cửa sổ thật chỉ kiểm bằng tay; ở đây kiểm tham số trao cho pywebview: debug tắt (không devtools/menu chuột phải), gui ép edgechromium,
    storage_path trong data_root, liên kết ngoài mở bằng trình duyệt mặc định, đúng một js_api."""
    import types

    calls: dict = {}

    class Events:
        def __init__(self):
            self.shown = types.SimpleNamespace()

    class Window:
        def __init__(self):
            self.events = types.SimpleNamespace(shown=ShownHook())
            self.destroyed = False

        def destroy(self):
            self.destroyed = True

    class ShownHook:
        def __iadd__(self, fn):
            calls["shown_hook"] = fn
            return self

    window = Window()
    fake = types.SimpleNamespace(
        settings={"OPEN_EXTERNAL_LINKS_IN_BROWSER": False},
        create_window=lambda *a, **k: calls.update(create=(a, k)) or window,
        start=lambda **k: calls.update(start=k),
    )
    monkeypatch.setitem(sys.modules, "webview", fake)
    shell = adapters.PywebviewShell()
    api = object()
    shell.run(adapters.WindowSpec("T", "http://127.0.0.1:5/#x", 1100, 760, 640, 480, "S:/store", api))
    assert calls["start"] == {"gui": "edgechromium", "debug": False, "storage_path": "S:/store"}
    args, kwargs = calls["create"]
    assert args == ("T", "http://127.0.0.1:5/#x") and kwargs["js_api"] is api and kwargs["min_size"] == (640, 480)
    assert fake.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] is True
    assert shell.shown is False
    calls["shown_hook"]()
    assert shell.shown is True
    shell.close()
    assert window.destroyed is True
