"""E-009b R1-R7: `engine replay-web` qua Main. Máy chủ web THẬT (uvicorn, 127.0.0.1:0), Router phát phụ đề THẬT; Router phiên là bản giả
chạy vai "bên chạy phiên" để kiểm thứ tự, tệp sẵn sàng, không lộ token, mã thoát. Chuỗi với mô hình thật nằm ở tests/e2e/test_e2e_replay_web.py."""
from __future__ import annotations

import http.client
import json
import socket
import sys
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "web"))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "publish_subtitles"))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "translate_live"))

import main as engine_main  # noqa: E402
from ps_support import item  # noqa: E402
from tl_support import file_request  # noqa: E402
from web_support import FakeRouter, fake_routers  # noqa: E402
from ws_support import WsClient, real_publish_router  # noqa: E402

SUMMARY = {
    "session_id": "s20261020T095300-a1b2", "ended_reason": "source_ended", "error_code": None, "audio_duration_ms": 1000,
    "final_segment_count": 1, "translated_segment_count": 1, "chunks_dropped": 0, "log_path": "C:\\logs\\x.jsonl",
}
ORDER = {"session": file_request(), "ui_wait_ms": 5000, "ui_linger_ms": 100}
CLIENT = "web-1"


def parse_ready(path: Path) -> tuple[int, str, str]:
    """-> (cổng, token, ui_url) từ tệp sẵn sàng."""
    data = json.loads(path.read_text(encoding="utf-8"))
    assert set(data) == {"ui_url"}
    url = urlparse(data["ui_url"])
    fragment = parse_qs(url.fragment)
    assert url.scheme == "http" and url.hostname == "127.0.0.1" and url.path == "/"
    return url.port, fragment["token"][0], data["ui_url"]


def http_call(port: int, method: str, path: str, token: str | None, body: dict | None = None) -> tuple[int, bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    headers = {"X-LT-Token": token} if token else {}
    payload = None
    if body is not None:
        payload = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    connection.request(method, path, body=payload, headers=headers)
    response = connection.getresponse()
    data = response.read()
    connection.close()
    return response.status, data


def refuses_connections(port: int) -> bool:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
        return False
    except OSError:
        return True


class FakeLive(FakeRouter):
    """Router phiên giả: ghi lại điều nó thấy lúc được gọi, rồi chạy `behaviour`."""

    def __init__(self, ready_file: Path, behaviour=None):
        super().__init__()
        self.ready_file = ready_file
        self.behaviour = behaviour
        self.orders: list = []
        self.seen: dict = {}

    def get_session_state(self):
        return 200, {"active": True, "current": None}

    def run_web_file_session(self, order):
        self.orders.append(order)
        self.seen["ready_exists"] = self.ready_file.exists()
        if self.seen["ready_exists"]:
            self.seen["port"], self.seen["token"], self.seen["url"] = parse_ready(self.ready_file)
        if self.behaviour is not None:
            return self.behaviour(self)
        return 200, SUMMARY


@pytest.fixture
def setup(tmp_path, data_root):
    ready = tmp_path / "ready.json"
    order_file = tmp_path / "order.json"
    order_file.write_text(json.dumps(ORDER), encoding="utf-8")
    publish, _log = real_publish_router()

    def make(behaviour=None):
        live = FakeLive(ready, behaviour)
        routers = fake_routers()
        routers["translate_live"] = live
        routers["publish_subtitles"] = publish
        return live, routers

    return type("S", (), {"ready": ready, "order_file": order_file, "make": staticmethod(make), "publish": publish, "tmp": tmp_path,
                          "data_root": data_root})


def run_command(setup, routers, *extra, order_file=None, ready=None):
    argv = ["--mode", "cli", "--data-root", str(setup.data_root), "replay-web", "--input", str(order_file or setup.order_file),
            "--ready-file", str(ready or setup.ready), *extra]
    return argv


def run_in_process(monkeypatch, argv, routers):
    monkeypatch.setattr(engine_main, "build_web_routers", lambda context: routers)
    return engine_main.run(argv)


# ---------------------------------------------------------------- R3: thứ tự, tệp sẵn sàng, tắt

def test_the_server_is_up_the_ready_file_is_valid_and_both_are_gone_when_the_result_is_printed(setup, monkeypatch, capfd):
    live, routers = setup.make()
    code = run_in_process(monkeypatch, run_command(setup, routers), routers)
    out, err = capfd.readouterr()
    assert code == 0
    assert live.seen["ready_exists"] is True
    assert live.orders == [ORDER], "đơn được trao nguyên cho Router phiên"
    assert not setup.ready.exists(), "tệp sẵn sàng bị xóa khi xong"
    assert refuses_connections(live.seen["port"]), "máy chủ đã tắt trước khi lệnh trả"
    assert out.splitlines() == [json.dumps(SUMMARY, ensure_ascii=True, separators=(",", ":"))]
    assert live.seen["token"] not in out + err and live.seen["url"] not in out + err and "listening" not in err


def test_the_url_has_the_fragment_api_and_token_like_the_web_mode(setup, monkeypatch):
    live, routers = setup.make()
    run_in_process(monkeypatch, run_command(setup, routers), routers)
    port, token, url = live.seen["port"], live.seen["token"], live.seen["url"]
    assert url.startswith(f"http://127.0.0.1:{port}/#api=http%3A%2F%2F127.0.0.1%3A{port}&token=") and len(token) >= 32


def test_the_server_enforces_token_host_and_origin_while_the_session_runs(setup, monkeypatch):
    answers = {}

    def behaviour(live):
        port, token = live.seen["port"], live.seen["token"]
        answers["with_token"] = http_call(port, "GET", "/session/current", token)[0]
        answers["no_token"] = http_call(port, "GET", "/session/current", None)[0]
        answers["bad_token"] = http_call(port, "GET", "/session/current", "x" * len(token))[0]
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        connection.request("GET", "/session/current", headers={"X-LT-Token": token, "Host": "evil.example"})
        answers["bad_host"] = connection.getresponse().status
        connection.close()
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        connection.request("GET", "/session/current", headers={"X-LT-Token": token, "Origin": "http://evil.example"})
        answers["bad_origin"] = connection.getresponse().status
        connection.close()
        return 200, SUMMARY

    live, routers = setup.make(behaviour)
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 0
    assert answers["with_token"] == 200 and answers["no_token"] == 401 and answers["bad_token"] == 401
    assert answers["bad_host"] in (400, 401, 403) and answers["bad_origin"] in (400, 401, 403)


def test_a_real_ui_can_connect_probe_and_be_waited_for_and_gets_1001_on_shutdown(setup, monkeypatch):
    seen = {}

    def behaviour(live):
        port, token = live.seen["port"], live.seen["token"]
        seen["waiter"] = threading.Thread(target=lambda: seen.setdefault("info", setup.publish.wait_for_subscriber({"timeout_ms": 5000})))
        seen["waiter"].start()
        client = WsClient(port, f"/ws/subtitles?client_id={CLIENT}&last_seq=0&token={token}")
        assert client.accepted
        label, _ = http_call(port, "POST", "/clock/probe", token, {"client_id": CLIENT, "client_wall_ms": 1_700_000_000_000})
        assert label == 200
        seen["waiter"].join(5)
        setup.publish.publish_item(item("source_final", 1, "xin chào"))
        seen["first"] = client.recv_json(5)
        seen["client"] = client
        return 200, SUMMARY

    live, routers = setup.make(behaviour)
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 0
    assert seen["info"][0] == 200 and seen["info"][1]["client_id"] == CLIENT
    assert seen["first"]["subtitle"]["text"] == "xin chào"
    closed = seen["client"].wait_closed(5)
    assert closed[0] == "close" and closed[1] == 1001, closed
    seen["client"].abort()


def test_the_ready_file_is_written_only_after_the_server_accepts_connections(setup, monkeypatch):
    live, routers = setup.make()
    probes = []
    original = engine_main.write_ready_file

    def checking_write(path, ui_url, suffix):
        port = urlparse(ui_url).port
        try:
            socket.create_connection(("127.0.0.1", port), timeout=1).close()
            probes.append(True)
        except OSError:
            probes.append(False)
        original(path, ui_url, suffix)

    monkeypatch.setattr(engine_main, "write_ready_file", checking_write)
    from cross_cutting.web_server import launcher

    real_serve = launcher.LocalServer.serve_forever

    def slow_start(self):
        time.sleep(0.6)  # máy chủ chậm khởi động: bản ghi tệp quá sớm sẽ thấy cổng chưa nhận kết nối
        real_serve(self)

    monkeypatch.setattr(launcher.LocalServer, "serve_forever", slow_start)
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 0
    assert probes == [True]


def test_the_ready_file_is_written_atomically_with_one_key_and_no_leftover_temp(setup, monkeypatch):
    live, routers = setup.make()
    folder_during = {}

    def behaviour(live):
        folder_during["names"] = sorted(p.name for p in setup.tmp.iterdir())
        return 200, SUMMARY

    live.behaviour = behaviour
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 0
    assert "ready.json" in folder_during["names"] and not [n for n in folder_during["names"] if n.endswith(".tmp")]
    assert sorted(p.name for p in setup.tmp.iterdir() if p.name != "data_root") == ["order.json"]


# ---------------------------------------------------------------- R6/R7: lỗi, tệp xóa, mã thoát

@pytest.mark.parametrize("label,body,code", [
    (503, {"code": "ERR_NOT_READY", "message": "no UI connected", "details": "no UI connected within ui_wait_ms"}, 8),
    (404, {"code": "ERR_PACK_MISSING", "message": "m", "details": None}, 3),
    (422, {"code": "ERR_PACK_INVALID", "message": "m", "details": None}, 5),
    (424, {"code": "ERR_DEVICE_UNAVAILABLE", "message": "m", "details": None}, 6),
    (500, {"code": "ERR_INTERNAL", "message": "m", "details": None}, 1),
])
def test_exit_codes_follow_the_cli_table_and_the_body_is_the_only_stdout_line(setup, monkeypatch, capfd, label, body, code):
    live, routers = setup.make(lambda _live: (label, body))
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == code
    out, err = capfd.readouterr()
    assert json.loads(out) == body and out.count("\n") == 1
    assert not setup.ready.exists() and refuses_connections(live.seen["port"])


def test_200_exits_0(setup, monkeypatch):
    live, routers = setup.make()
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 0


@pytest.mark.parametrize("raised", [RuntimeError("boom"), KeyboardInterrupt()])
def test_a_crash_or_ctrl_c_still_stops_the_server_and_removes_the_ready_file(setup, monkeypatch, capfd, raised):
    def behaviour(_live):
        raise raised

    live, routers = setup.make(behaviour)
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 1
    out, err = capfd.readouterr()
    assert json.loads(out)["code"] == "ERR_INTERNAL" and out.count("\n") == 1
    assert not setup.ready.exists() and refuses_connections(live.seen["port"])
    assert live.seen["token"] not in out + err


def test_a_server_that_does_not_start_is_500_and_no_ready_file_is_written(setup, monkeypatch, capfd):
    from cross_cutting.web_server import launcher

    live, routers = setup.make()

    def failing(*args, **kwargs):
        raise launcher.ServerStartError("web server did not start in time")

    monkeypatch.setattr(launcher, "start_background_server", failing)
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 1
    out, _ = capfd.readouterr()
    assert json.loads(out)["code"] == "ERR_INTERNAL" and live.orders == [] and not setup.ready.exists()


# ---------------------------------------------------------------- R1/R2: cờ và đơn

def test_missing_flags_are_400_and_start_nothing(setup, monkeypatch, capfd):
    live, routers = setup.make()
    base = ["--mode", "cli", "--data-root", str(setup.data_root), "replay-web"]
    for extra in ([], ["--input", str(setup.order_file)], ["--ready-file", str(setup.ready)]):
        assert run_in_process(monkeypatch, base + extra, routers) == 2
        body = json.loads(capfd.readouterr().out)
        assert body["code"] == "ERR_VALIDATION"
    assert live.orders == [] and not setup.ready.exists()


def test_unknown_flags_are_400(setup, monkeypatch, capfd):
    live, routers = setup.make()
    assert run_in_process(monkeypatch, run_command(setup, routers, "--bogus", "1"), routers) == 2
    assert json.loads(capfd.readouterr().out)["code"] == "ERR_VALIDATION" and live.orders == []


@pytest.mark.parametrize("flag", ["--port", "--no-browser"])
def test_web_only_flags_are_400_in_cli_mode(setup, monkeypatch, capfd, flag):
    live, routers = setup.make()
    argv = ["--mode", "cli", flag, *(["4455"] if flag == "--port" else []), "--data-root", str(setup.data_root), "replay-web",
            "--input", str(setup.order_file), "--ready-file", str(setup.ready)]
    assert run_in_process(monkeypatch, argv, routers) == 2
    assert live.orders == []


def test_a_relative_ready_file_is_400(setup, monkeypatch, capfd):
    live, routers = setup.make()
    assert run_in_process(monkeypatch, run_command(setup, routers, ready="ready.json"), routers) == 2
    assert "absolute" in json.loads(capfd.readouterr().out)["message"] and live.orders == []


def test_a_ready_file_in_a_missing_folder_is_400(setup, monkeypatch, capfd):
    live, routers = setup.make()
    assert run_in_process(monkeypatch, run_command(setup, routers, ready=setup.tmp / "nope" / "ready.json"), routers) == 2
    assert live.orders == []


def test_an_existing_ready_file_is_400_and_never_overwritten(setup, monkeypatch, capfd):
    live, routers = setup.make()
    setup.ready.write_text("precious", encoding="utf-8")
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 2
    assert setup.ready.read_text(encoding="utf-8") == "precious" and live.orders == []


@pytest.mark.parametrize("mutate", [
    lambda o: {**o, "ui_wait_ms": 999},
    lambda o: {**o, "ui_wait_ms": 600001},
    lambda o: {**o, "ui_linger_ms": -1},
    lambda o: {**o, "ui_linger_ms": 60001},
    lambda o: {k: v for k, v in o.items() if k != "ui_linger_ms"},
    lambda o: {**o, "extra": 1},
    lambda o: {**o, "session": {**file_request(), "log_text": "yes"}},
])
def test_a_bad_order_is_400_before_any_server_starts(setup, monkeypatch, capfd, mutate):
    live, routers = setup.make()
    setup.order_file.write_text(json.dumps(mutate(ORDER)), encoding="utf-8")
    from cross_cutting.web_server import launcher

    started = []
    monkeypatch.setattr(launcher, "start_background_server", lambda *a, **k: started.append(1))
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 2
    assert json.loads(capfd.readouterr().out)["code"] == "ERR_VALIDATION"
    assert started == [] and live.orders == [] and not setup.ready.exists()


@pytest.mark.parametrize("content", ["not json", "[1]", ""])
def test_an_unreadable_order_is_400(setup, monkeypatch, capfd, content):
    live, routers = setup.make()
    setup.order_file.write_text(content, encoding="utf-8")
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 2
    assert live.orders == []
    capfd.readouterr()


def test_the_order_is_accepted_at_the_range_edges(setup, monkeypatch):
    live, routers = setup.make()
    setup.order_file.write_text(json.dumps({**ORDER, "ui_wait_ms": 1000, "ui_linger_ms": 0}), encoding="utf-8")
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 0
    setup.order_file.write_text(json.dumps({**ORDER, "ui_wait_ms": 600000, "ui_linger_ms": 60000}), encoding="utf-8")
    assert run_in_process(monkeypatch, run_command(setup, routers), routers) == 0


# ---------------------------------------------------------------- A4: glossary_enabled có mặt ở chuỗi phiên (cả engine replay) và dùng chung cài đặt

def test_pipeline_routers_include_the_same_settings_router_that_translate_text_reads(setup, data_root):
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(data_root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = engine_main.build_event_log(config)
    try:
        context = engine_main.EngineContext(config=config, event_log=event_log)
        pipeline = engine_main.build_pipeline_routers(context)
        assert "manage_settings" in pipeline, "engine replay cũng đọc cờ glossary_enabled"
        web = engine_main.build_web_routers(context)
        assert type(web["manage_settings"]).__name__ == "ManageSettingsRouter"
        settings = pipeline["manage_settings"]
        service = pipeline["translate_text"]._service
        assert service._glossary_enabled() is True, "chưa có tệp cài đặt: mặc định bật"
        saved = settings.get_settings()[1] | {"glossary_enabled": False}
        assert settings.save_settings(saved)[0] == 200
        assert service._glossary_enabled() is False
        assert settings.save_settings(saved | {"glossary_enabled": True})[0] == 200
        assert service._glossary_enabled() is True
    finally:
        event_log.close()


def test_the_packs_in_use_hook_of_manage_packs_is_the_translate_live_router(data_root):
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(data_root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = engine_main.build_event_log(config)
    try:
        pipeline = engine_main.build_pipeline_routers(engine_main.EngineContext(config=config, event_log=event_log))
        hook = pipeline["manage_packs"]._service._packs_in_use
        assert hook() == (200, {"pack_ids": []}) == pipeline["translate_live"].get_packs_in_use()
        pipeline["translate_live"]._service._reserved = False
        # nối đúng đối tượng: đổi trạng thái của translate_live thì móc thấy ngay
        pipeline["translate_live"]._service._calibration_pack_ids = ("vad-silero",)
        assert hook() == (200, {"pack_ids": ["vad-silero"]})
    finally:
        event_log.close()
