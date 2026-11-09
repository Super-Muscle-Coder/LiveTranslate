"""E-007a Việc 5: Main ở chế độ web chỉ ráp. Router thật, tiến trình thật; trình duyệt không bao giờ mở thật."""
from __future__ import annotations

import http.client
import json
import os
import re
import subprocess
import sys
import types
import time
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
LISTENING = re.compile(r"^listening: http://127\.0\.0\.1:(\d+)/#api=http%3A%2F%2F127\.0\.0\.1%3A\1&token=([A-Za-z0-9_-]+)$")
NINE_ROUTERS = {
    "translate_live", "manage_packs", "manage_settings", "manage_glossary", "inspect_audio_input", "publish_subtitles",
    "inspect_hardware", "assess_machine", "export_diagnostics",
}


def import_main():
    sys.path.insert(0, str(ENGINE_DIR))
    import main

    return main


def test_command_table_is_still_exactly_import_pack_and_replay():
    assert set(import_main().CLI_COMMANDS) == {"import-pack", "replay", "replay-web", "translate-text"}


def test_web_options_with_cli_mode_are_validation_errors(run_main, data_root):
    for option in (("--port", "0"), ("--no-browser",)):
        result = run_main("--mode", "cli", "--data-root", str(data_root), *option)
        assert result.returncode == 2, option
        body = json.loads(result.stdout.splitlines()[0])
        assert body["code"] == "ERR_VALIDATION" and len(result.stdout.splitlines()) == 1


def test_web_routers_are_exactly_the_nine_with_network_endpoints_and_shared_instances(data_root):
    main = import_main()
    config = main.build_config(main.read_toml(main.ENGINE_TOML), str(data_root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = main.build_event_log(config)
    try:
        routers = main.build_web_routers(main.EngineContext(config=config, event_log=event_log))
        assert set(routers) == NINE_ROUTERS
        assert type(routers["manage_settings"]).__name__ == "ManageSettingsRouter"
        assert type(routers["publish_subtitles"]).__name__ == "PublishSubtitlesRouter"
        assert routers["translate_live"].get_session_state() == (200, {"active": False, "current": None})
        assert not Path(config.settings_file).exists()  # dựng Router không ghi gì
    finally:
        event_log.close()


def test_web_routers_reuse_the_pipeline_publish_subtitles_router_not_a_second_one(data_root, monkeypatch):
    """E-007b X12: WebSocket và chuỗi phiên phải dùng CHUNG một PublishSubtitlesRouter (một seq, một lịch sử)."""
    main = import_main()
    config = main.build_config(main.read_toml(main.ENGINE_TOML), str(data_root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = main.build_event_log(config)
    try:
        marker = {name: object() for name in ("translate_live", "manage_packs", "manage_glossary", "publish_subtitles")}
        # E-009b A4: manage_settings nay do build_pipeline_routers dựng (translate_text cần get_settings_local), web dùng lại đúng đối tượng đó.
        marker["manage_settings"] = types.SimpleNamespace(get_settings_local=lambda: (200, {}))
        monkeypatch.setattr(main, "build_pipeline_routers", lambda context: marker)
        routers = main.build_web_routers(main.EngineContext(config=config, event_log=event_log))
        assert routers["publish_subtitles"] is marker["publish_subtitles"]
        assert routers["manage_packs"] is marker["manage_packs"] and routers["manage_glossary"] is marker["manage_glossary"]
        assert routers["manage_settings"] is marker["manage_settings"]
    finally:
        event_log.close()


def test_run_dispatches_web_mode_with_parsed_options(data_root, monkeypatch):
    main = import_main()
    seen = {}

    def fake_web_command(args, context, web_values):
        seen.update(port=args.port, no_browser=args.no_browser, values=dict(web_values), root=context.config.data_root)
        return 0

    monkeypatch.setattr(main, "web_command", fake_web_command)
    assert main.run(["--data-root", str(data_root), "--port", "4455", "--no-browser"]) == 0
    assert seen["port"] == 4455 and seen["no_browser"] is True and seen["root"] == str(data_root)
    assert seen["values"]["server_port"] == 0 and seen["values"]["dev_ui_origin"] == ""
    main.run(["--mode", "web", "--data-root", str(data_root)])
    assert seen["port"] is None and seen["no_browser"] is False


def test_web_command_wires_config_token_and_shutdown_without_opening_a_browser(data_root, monkeypatch):
    main = import_main()
    from cross_cutting.web_server import launcher

    recorded = {}

    def fake_run_web(app_factory, config, token, *, open_browser, on_shutdown, **_):
        recorded.update(config=config, token=token, open_browser=open_browser, app=app_factory(4321))
        on_shutdown()
        return 0

    class AnyRouter:
        def __getattr__(self, name):
            return lambda *args: (200, {})

    class FakeLive(AnyRouter):
        def __init__(self):
            self.stopped = []

        def get_session_state(self):
            return 200, {"active": True, "current": {"session_id": "s-9"}}

        def stop_session(self, payload):
            self.stopped.append(payload)
            return 200, {}

    live = FakeLive()
    routers = {name: AnyRouter() for name in NINE_ROUTERS}
    routers["translate_live"] = live
    monkeypatch.setattr(launcher, "run_web", fake_run_web)
    monkeypatch.setattr(main, "build_web_routers", lambda context: routers)
    monkeypatch.setattr("webbrowser.open", lambda *_a, **_k: pytest.fail("a real browser must not be opened"))
    assert main.run(["--data-root", str(data_root), "--port", "4455"]) == 0
    assert recorded["open_browser"] is True and recorded["config"].server_port == 4455
    assert len(recorded["token"]) >= 40 and recorded["app"].title == "FastAPI"
    assert live.stopped == [{"session_id": "s-9"}]
    main.run(["--data-root", str(data_root), "--no-browser"])
    assert recorded["open_browser"] is False and recorded["config"].server_port == 0
    assert Path(recorded["config"].ui_dist_dir) == ENGINE_DIR.parent / "ui" / "dist"


def start_engine(data_root: Path, decoy: Path) -> tuple[subprocess.Popen, int, str, float]:
    env = dict(os.environ, LOCALAPPDATA=str(decoy))
    env.pop("PYTHONPATH", None)
    started = time.monotonic()
    proc = subprocess.Popen(
        [sys.executable, str(ENGINE_DIR / "main.py"), "--mode", "web", "--no-browser", "--data-root", str(data_root)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env,
    )
    line = proc.stderr.readline().strip()
    match = LISTENING.match(line)
    assert match, f"unexpected first stderr line: {line!r}"
    return proc, int(match.group(1)), match.group(2), time.monotonic() - started


def get(port: int, path: str, headers=None) -> tuple[int, bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        conn.request("GET", path, headers=headers or {})
        response = conn.getresponse()
        return response.status, response.read()
    finally:
        conn.close()


def test_real_engine_process_serves_settings_with_a_token_and_nothing_without(data_root, decoy_local_appdata):
    proc, port, token, startup_s = start_engine(data_root, decoy_local_appdata)
    try:
        assert get(port, "/settings")[0] == 401
        status, body = get(port, "/settings", {"X-LT-Token": token})
        assert status == 200 and json.loads(body)["subtitle_theme"] == "system"
        assert get(port, "/")[0] == 200 and get(port, "/docs")[0] == 404
        assert list(decoy_local_appdata.iterdir()) == []
        print(f"\nweb startup to 'listening:' line: {startup_s:.2f}s")
    finally:
        proc.terminate()
        proc.wait(timeout=15)
        proc.stdout.close()
        proc.stderr.close()
    assert not (data_root / "settings.json").exists()


def test_machine_routers_are_wired_to_the_shared_routers_and_main_never_assesses_at_startup(data_root):
    """E-008 M1: assess_machine nhận Router (không phải Services) của inspect_hardware, manage_packs, translate_live; không gọi assess lúc khởi động."""
    main = import_main()
    config = main.build_config(main.read_toml(main.ENGINE_TOML), str(data_root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = main.build_event_log(config)
    try:
        routers = main.build_web_routers(main.EngineContext(config=config, event_log=event_log))
        assert type(routers["inspect_hardware"]).__name__ == "InspectHardwareRouter"
        assert type(routers["assess_machine"]).__name__ == "AssessMachineRouter"
        ports = routers["assess_machine"]._service._ports
        assert ports._hardware is routers["inspect_hardware"]
        assert ports._packs is routers["manage_packs"] and ports._live is routers["translate_live"]
        assert routers["translate_live"]._service._config.calibration_clips_dir == config.calibration_clips_dir
        assert routers["export_diagnostics"]._config.log_dir == config.log_dir
        assert routers["export_diagnostics"]._config.exports_dir == config.exports_dir
        assert routers["export_diagnostics"]._config.accept_target_path is False
        assert Path(config.calibration_clips_dir) == ENGINE_DIR / "calibration"
        request = {
            "source": {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0},
            "lanes": [{"source_lang": "vi", "target_langs": ["en"]}], "log_text": False,
        }
        assert routers["translate_live"].start_session(request)[0] == 503  # chưa ai gọi assess
        assert routers["assess_machine"].get_profile()[0] == 404 and not Path(config.profile_file).exists()
        if sys.platform == "win32":  # đầu dò phần cứng thật chỉ có trên Windows (E-009 F4)
            label, report = routers["inspect_hardware"].get_report_http()
            assert label == 200 and report["cpu_logical_threads"] >= 1
    finally:
        event_log.close()


def test_diagnostics_router_reads_settings_from_the_same_manage_settings_router_that_serves_http(data_root):
    """E-009 Việc 4: export_diagnostics nhận get_settings_local của CHÍNH Router manage_settings (không bản sao tách rời)."""
    main = import_main()
    config = main.build_config(main.read_toml(main.ENGINE_TOML), str(data_root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = main.build_event_log(config)
    try:
        routers = main.build_web_routers(main.EngineContext(config=config, event_log=event_log))
        settings = routers["manage_settings"]
        label, saved = settings.save_settings({**settings.get_settings_local()[1], "subtitle_font_scale": 1.75})
        assert label == 200
        label, bundle = routers["export_diagnostics"].export_bundle({"target_path": None})
        assert label == 200 and Path(bundle["zip_path"]).parent == Path(config.exports_dir)
        import zipfile

        with zipfile.ZipFile(bundle["zip_path"]) as z:
            assert json.loads(z.read("settings.json")) == saved
            assert all(name == "settings.json" or name.startswith("logs/") for name in z.namelist())
    finally:
        event_log.close()
