"""E-010 Việc 1 và 8.1: Main ráp chế độ desktop (cổng giả), process_qos chạy ở desktop, web/cli không đổi."""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))
import main  # noqa: E402
from cross_cutting.desktop_shell.services import DesktopPorts  # noqa: E402
from cross_cutting.native_dialogs.routers import NativeDialogsBridge  # noqa: E402


def test_desktop_rejects_a_subcommand_like_web(tmp_path, capsys):
    code = main.run(["--mode", "desktop", "--data-root", str(tmp_path), "replay"])
    assert code == 2
    assert "desktop mode has no subcommands" in capsys.readouterr().err


def test_default_path_builds_routers_with_accept_target_path_true_and_hands_a_three_method_bridge(monkeypatch, tmp_path):
    seen: dict = {}

    def routers(ctx, *, accept_target_path=False):
        seen["accept"] = accept_target_path
        return {"translate_live": object()}

    class Shell:
        shown = True

        def run(self, spec):
            seen["js_api"] = spec.js_api
            window = types.SimpleNamespace(url=Server.ui_url, get_current_url=lambda: window.url)
            self.current_window = lambda: window
            # "bogus" không bao giờ chạm hệ điều hành: qua kiểm nguồn thì lỗi là của target, không qua thì lỗi là của nguồn
            seen["own"] = spec.js_api.open_system_settings("bogus")["message"]
            window.url = "https://example.com/"
            seen["foreign"] = spec.js_api.open_system_settings("bogus")["message"]
            seen["title"] = spec.title
            seen["storage"] = spec.storage_path

        def close(self):
            pass

        def current_window(self):
            return None

    class Server:
        ui_url = "http://127.0.0.1:1/#x"

        def alive(self):
            return True

        def stop(self, t):
            return True

    class Lock:
        def acquire(self, n):
            return True

        def release(self):
            pass

    monkeypatch.setattr(main, "build_web_routers", routers)
    from cross_cutting.desktop_shell import adapters
    from cross_cutting.web_server import app as web_app
    from cross_cutting.web_server import launcher

    monkeypatch.setattr(adapters, "PywebviewShell", Shell)
    monkeypatch.setattr(adapters, "InstanceLock", Lock)
    monkeypatch.setattr(adapters, "webview2_version", lambda client: "1.0")
    monkeypatch.setattr(web_app, "create_app", lambda *a, **k: object())
    monkeypatch.setattr(launcher, "start_background_server", lambda factory, cfg, token, start_timeout_s: (factory(1), Server())[1])
    monkeypatch.setattr(launcher, "stop_active_session", lambda r: seen.setdefault("stopped", True))
    assert main.run(["--mode", "desktop", "--data-root", str(tmp_path)]) == 0
    assert isinstance(seen["js_api"], NativeDialogsBridge) and seen["title"] == "Live Translate"
    assert seen["accept"] is True and seen["stopped"] is True
    assert seen["storage"] == str(tmp_path / "webview2")
    assert seen["own"] == "target must be 'microphone_privacy'" and seen["foreign"] == "window origin not allowed"


def test_desktop_command_uses_injected_ports_and_returns_their_code(monkeypatch, tmp_path):
    lock_names: list = []

    class Lock:
        def acquire(self, name):
            lock_names.append(name)
            return False

        def release(self):
            pass

    ports = DesktopPorts(
        shell=object(), lock=Lock(), webview2_version=lambda: "1", message_box=lambda t, m: None, start_server=lambda: None,
        stop_session=lambda: None, fallback_to_web=lambda: 0, js_api=object(),
    )
    ctx = main.EngineContext(config=main.build_config(main.read_toml(main.ENGINE_TOML), str(tmp_path)), event_log=None)
    args = main.parse_args(["--mode", "desktop"])
    code = main.desktop_command(args, ctx, main.read_toml(main.ENGINE_TOML), ports=ports)
    assert code == main.read_toml(main.ENGINE_TOML)["desktop"]["exit_code_instance_busy"]
    assert len(lock_names) == 1 and lock_names[0].startswith("Local\\LiveTranslate.Desktop.")


def test_process_qos_runs_once_for_desktop_before_anything_is_built(monkeypatch, tmp_path):
    events: list = []
    monkeypatch.setattr(main.process_qos, "apply_process_qos", lambda cfg: events.append("qos"))
    monkeypatch.setattr(main, "desktop_command", lambda *a, **k: events.append("desktop") or 0)
    assert main.run(["--mode", "desktop", "--data-root", str(tmp_path)]) == 0
    assert events == ["qos", "desktop"]


def test_engine_toml_desktop_exit_codes_are_distinct_from_cli_and_bind_codes():
    toml = main.read_toml(main.ENGINE_TOML)
    used = set(toml["cli_exit_codes"].values()) | {0, 1}
    assert {toml["desktop"]["exit_code_shell_failed"], toml["desktop"]["exit_code_instance_busy"]}.isdisjoint(used)
    assert toml["desktop"]["exit_code_shell_failed"] != toml["desktop"]["exit_code_instance_busy"]
