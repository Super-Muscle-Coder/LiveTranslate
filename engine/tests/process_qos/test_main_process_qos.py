"""E-009e Việc 2 (4, 6): Main gọi process_qos đúng một lần, ở cli và web, trước khi dựng Router; không gọi khi enabled = false."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))
import main  # noqa: E402


class Spy:
    def __init__(self, monkeypatch, enabled=True, toml_override=None):
        self.events = []
        monkeypatch.setattr(main.process_qos, "apply_process_qos", lambda cfg: self.events.append(("qos", cfg.enabled, cfg.apply_to_parent)))
        real_read = main.read_toml

        def read(path):
            data = real_read(path)
            if Path(path) == main.ENGINE_TOML:
                data = dict(data)
                if toml_override == "DROP":
                    del data["process_qos"]
                elif toml_override is not None:
                    data["process_qos"] = toml_override
                else:
                    data["process_qos"] = {"enabled": enabled, "apply_to_parent": False}
            return data

        monkeypatch.setattr(main, "read_toml", read)


class FakePacks:
    def import_pack_cli(self, order):
        return 200, {"ok": True}


def test_cli_calls_once_before_the_router_is_built(monkeypatch, tmp_path):
    spy = Spy(monkeypatch)
    monkeypatch.setattr(main, "build_manage_packs_router", lambda ctx, packs_in_use=None: spy.events.append("router") or FakePacks())
    code = main.run(["--mode", "cli", "--data-root", str(tmp_path), "import-pack", "--archive_path", "x.zip"])
    assert code == 0
    assert spy.events == [("qos", True, False), "router"]


def test_web_calls_once_before_routers_are_built(monkeypatch, tmp_path):
    spy = Spy(monkeypatch)
    monkeypatch.setattr(main, "build_web_routers", lambda ctx: spy.events.append("router") or {"translate_live": object()})
    from cross_cutting.web_server import launcher

    monkeypatch.setattr(launcher, "run_web", lambda *a, **k: 0)
    code = main.run(["--mode", "web", "--data-root", str(tmp_path), "--no-browser"])
    assert code == 0
    assert spy.events == [("qos", True, False), "router"]


def test_disabled_flag_is_passed_through_so_the_function_does_nothing(monkeypatch, tmp_path):
    spy = Spy(monkeypatch, enabled=False)
    monkeypatch.setattr(main, "build_manage_packs_router", lambda ctx, packs_in_use=None: FakePacks())
    main.run(["--mode", "cli", "--data-root", str(tmp_path), "import-pack", "--archive_path", "x.zip"])
    assert spy.events == [("qos", False, False)]


def test_disabled_real_function_makes_no_api_call(monkeypatch):
    monkeypatch.setattr(main.process_qos, "load_kernel32", lambda: pytest.fail("API loaded although enabled = false"))
    assert main.process_qos.apply_process_qos(main.process_qos.ProcessQosConfig(False, False)) == {"self": None, "parent": None}


@pytest.mark.parametrize("override", ["DROP", {"enabled": "yes", "apply_to_parent": False}, {"enabled": True}])
def test_bad_section_is_a_clear_error_from_main_and_nothing_is_applied(monkeypatch, tmp_path, capsys, override):
    spy = Spy(monkeypatch, toml_override=override)
    code = main.run(["--mode", "cli", "--data-root", str(tmp_path), "import-pack", "--archive_path", "x.zip"])
    assert code == 1 and spy.events == []
    assert "[process_qos]" in capsys.readouterr().out
