"""Đầu-cuối thật của WebSocket phụ đề (E-007b Việc 6). Không âm thanh mô phỏng: WAV ghép từ test_wavs của nhà phát hành.

7d (không cần mô hình, chạy mặc định): tiến trình engine thật --mode web --no-browser, WebSocket và /clock/probe qua ổ cắm thật.
7e (cần gói thật): bật bằng
    $env:LT_PACKS_DIR="E:\\LiveTranslate_models\\packs"; $env:LT_MODELS_DIR="E:\\LiveTranslate_models"
    engine\\.venv\\Scripts\\python -m pytest engine\\tests\\e2e\\test_e2e_subtitles_ws.py -m e2e -s -q
7e dựng máy chủ web TRONG tiến trình với chuỗi thật của E-006, lấy hồ sơ máy bằng POST /machine/assess thật (E-008, đoạn hiệu chuẩn cắt từ
test_wavs) rồi chạy phiên; cùng một PublishSubtitlesRouter cho chuỗi phiên và WebSocket.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR / "tests" / "web"))
sys.path.insert(0, str(ENGINE_DIR))

from test_e2e_web import (  # noqa: E402
    PACKS,
    SESSION_TIMEOUT_S,
    VI_EN,
    EngineProcess,
    http_json,
    splice,
    vi_wavs,
)

from machine_support import context_with_calibration_dir, make_calibration_dir  # noqa: E402

pytestmark = pytest.mark.e2e

TOKEN = "tok-e2e-ws"


# ---------------------------------------------------------------- 7d: tiến trình thật

def test_engine_process_websocket_clock_probe_and_shutdown_with_open_connections(tmp_path):
    from ws_support import IDLE, WsClient, subtitles_target

    data_root, decoy = tmp_path / "data_root", tmp_path / "decoy"
    decoy.mkdir()
    process = EngineProcess(data_root, decoy)
    clients: list = []
    try:
        refused = [
            WsClient(process.port, subtitles_target(token="wrong")),
            WsClient(process.port, subtitles_target(token=process.token), host="evil.example"),
            WsClient(process.port, subtitles_target(token=process.token), origin="http://evil.example"),
            WsClient(process.port, subtitles_target("BAD", token=process.token)),
        ]
        assert [c.accepted for c in refused] == [False] * 4
        assert [c.rejected for c in refused] == [403, 403, 403, 400]
        assert refused[3].reject_json["code"] == "ERR_VALIDATION"
        for client in refused:
            client.abort()

        probe = {"client_id": "e2e-ui", "client_wall_ms": int(time.time() * 1000)}
        assert process.request("POST", "/clock/probe", body=probe, token=None)[0] == 401
        status, _, raw = process.request("POST", "/clock/probe", body=probe)
        reply = json.loads(raw)
        assert status == 200 and reply["client_wall_ms"] == probe["client_wall_ms"]
        assert abs(reply["engine_wall_ms"] - probe["client_wall_ms"]) < 5000  # cùng máy, cùng đồng hồ hệ thống
        assert process.request("POST", "/clock/probe", body={"client_id": "x"})[0] == 400

        clients = [WsClient(process.port, subtitles_target(f"e2e-ui-{i}", token=process.token)) for i in range(3)]
        assert all(c.accepted for c in clients)
        assert clients[0].recv(0.3) is IDLE  # chưa có phiên (E-008): chưa có bản tin nào
        started = time.monotonic()
        code = process.stop_gracefully(timeout=15)
        elapsed = time.monotonic() - started
        print(f"\nshutdown with 3 open WebSockets: exit {code} in {elapsed:.2f} s")
        assert code == 0 and elapsed < 5
        closes = [c.wait_closed(3) for c in clients]
        assert all(event[0] == "close" and event[1] == 1001 for event in closes), closes
        assert "\n".join(process.stderr_lines).count(process.token) == 1  # token chỉ ở dòng listening:
    finally:
        for client in clients:
            client.abort()
        process.kill()


# ---------------------------------------------------------------- 7e: chuỗi thật, phiên trong tiến trình

@pytest.fixture(scope="module")
def ws_env(e2e_dirs, tmp_path_factory):
    import main as engine_main

    packs_dir, models = e2e_dirs
    root = tmp_path_factory.mktemp("e2e_ws") / "data_root"
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = engine_main.build_event_log(config)
    clips_dir = make_calibration_dir(models, root.parent / "calibration")
    context = engine_main.EngineContext(config=config, event_log=event_log)
    routers = engine_main.build_web_routers(context_with_calibration_dir(context, clips_dir))
    for pack in PACKS:
        archive = Path(packs_dir) / f"{pack}-1.0.0.zip"
        assert archive.is_file(), archive
        label, body = routers["manage_packs"].import_pack_http({"archive_path": str(archive)})
        assert label == 200, body
    label, profile = routers["assess_machine"].run_assessment({"force_recalibration": False})
    assert label == 200, profile
    yield routers, Path(models), config.log_dir
    event_log.close()


def ui_rendered_events(log_dir: str) -> list:
    found = []
    for path in Path(log_dir).glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if '"ui_rendered"' in line:
                found.append(json.loads(line))
    return found


def test_real_session_reaches_two_websocket_clients_in_seq_order_and_render_ack_is_logged(ws_env, tmp_path):
    from web_support import make_config, running_server
    from ws_support import WsClient, subtitles_target

    routers, models, log_dir = ws_env
    wav = splice(vi_wavs(str(models)), tmp_path / "in.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 2.0},
               "lanes": [{"source_lang": "vi", "target_langs": ["en"]}], "log_text": False}
    with running_server(routers, make_config(), token=TOKEN) as (server, _):
        client = WsClient(server.port, subtitles_target("e2e-ui", "0", token=TOKEN))
        other = WsClient(server.port, subtitles_target("e2e-ui-2", "0", token=TOKEN))
        try:
            assert client.accepted and other.accepted
            status, started = http_json(server, "POST", "/session/start", request, token=TOKEN)
            assert status == 200, started
            messages, deadline = [], time.monotonic() + SESSION_TIMEOUT_S
            while True:
                assert time.monotonic() < deadline, "source_ended never arrived"
                message = client.recv_json(60)
                messages.append(message)
                if message["channel"] == "notice" and message["notice"]["code"] == "source_ended":
                    break
            second = other.drain_json(1.0)
            deadline = time.monotonic() + SESSION_TIMEOUT_S
            while http_json(server, "GET", "/session/current", token=TOKEN)[1]["active"]:
                assert time.monotonic() < deadline
                time.sleep(0.25)
            summary = http_json(server, "POST", "/session/stop", {"session_id": started["session_id"]}, token=TOKEN)[1]
        finally:
            client.abort()
            other.abort()
    wav.unlink(missing_ok=True)

    seqs = [m["seq"] for m in messages]
    assert seqs == sorted(set(seqs)) and seqs[0] == 1
    subtitles = [m["subtitle"] for m in messages if m["channel"] == "subtitle"]
    finals = [s for s in subtitles if s["kind"] == "source_final"]
    translations = [s for s in subtitles if s["kind"] == "translation"]
    assert len(finals) == 3 and len(translations) == 3
    assert [t["segment_id"] for t in translations] == [f["segment_id"] for f in finals]
    assert all(t["language"] == "en" for t in translations) and all(f["language"] == "vi" for f in finals)
    assert {s["session_id"] for s in subtitles} == {started["session_id"]}
    second_seqs = [m["seq"] for m in second]
    assert second_seqs and second_seqs == sorted(set(second_seqs)) and set(second_seqs) <= set(seqs)  # giao diện thứ hai nhận cùng luồng
    print(f"\nWebSocket delivered {len(messages)} messages ({len(finals)} finals, {len(translations)} translations); "
          f"second interface got {len(second)}; summary {json.dumps(summary, ensure_ascii=True)}")
    assert summary["final_segment_count"] == 3 and summary["translated_segment_count"] == 3

    # render_ack qua một kết nối mới (nối lại bằng last_seq): một sự kiện ui_rendered trong nhật ký thật
    last = next(m for m in reversed(messages) if m["channel"] == "subtitle")
    with running_server(routers, make_config(), token=TOKEN) as (server2, _):
        ack_client = WsClient(server2.port, subtitles_target("e2e-ui", str(last["seq"]), token=TOKEN))
        try:
            assert ack_client.accepted
            ack_client.send_json({"client_id": "e2e-ui", "session_id": started["session_id"], "seq": last["seq"],
                                  "rendered_wall_ms": int(time.time() * 1000)})
            deadline = time.monotonic() + 10
            while not ui_rendered_events(log_dir) and time.monotonic() < deadline:
                time.sleep(0.1)
        finally:
            ack_client.abort()
    (event,) = ui_rendered_events(log_dir)
    assert (event["stage"], event["session_id"], event["count"], event["client_id"]) == ("ui", started["session_id"], last["seq"], "e2e-ui")
    assert event["text"] is None and isinstance(event["peer_wall_ms"], int)


# ---------------------------------------------------------------- E-009b: gói đang dùng (A11), session_stopped (A7), log_text (A12)

def test_real_session_blocks_removal_of_its_packs_and_announces_session_stopped_after_the_last_translation(ws_env, tmp_path):
    """Kịch bản audit U-003: trong lúc phiên vi->en chạy, gỡ ba gói của nó phải là 409 (trước đây 200 cả ba). Rồi dừng giữa chừng:
    WebSocket nhận session_stopped sau bản tin phụ đề cuối, trước khi POST /session/stop trả."""
    from web_support import make_config, running_server
    from ws_support import WsClient, subtitles_target

    routers, models, _ = ws_env
    packs_dir = Path(__import__("os").environ["LT_PACKS_DIR"])
    wav = splice(vi_wavs(str(models)), tmp_path / "in.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0},
               "lanes": [{"source_lang": "vi", "target_langs": ["en"]}], "log_text": True}
    in_use = ("mt-envit5", "asr-vi-zipformer", "vad-silero")
    with running_server(routers, make_config(), token=TOKEN) as (server, _):
        client = WsClient(server.port, subtitles_target("e2e-stop", "0", token=TOKEN))
        try:
            status, started = http_json(server, "POST", "/session/start", request, token=TOKEN)
            assert status == 200 and started["log_text"] is True, started
            assert http_json(server, "GET", "/session/current", token=TOKEN)[1]["current"]["log_text"] is True
            messages, deadline = [], time.monotonic() + SESSION_TIMEOUT_S
            while not any(m["channel"] == "subtitle" and m["subtitle"]["kind"] == "translation" for m in messages):
                assert time.monotonic() < deadline, "no translation arrived"
                messages.append(client.recv_json(60))
            for pack_id in in_use:
                status, body = http_json(server, "POST", "/packs/remove", {"pack_id": pack_id}, token=TOKEN)
                assert status == 409 and body["code"] == "ERR_CONFLICT" and body["message"] == "pack in use by the running session", (pack_id, body)
            status, body = http_json(server, "POST", "/packs/import", {"archive_path": str(packs_dir / "vad-silero-1.0.0.zip")}, token=TOKEN)
            assert status == 409 and body["code"] == "ERR_CONFLICT", body
            installed = {p["pack_id"] for p in http_json(server, "GET", "/packs", token=TOKEN)[1]}
            assert set(in_use) <= installed
            assert http_json(server, "POST", "/machine/assess", {"force_recalibration": True}, token=TOKEN)[0] == 409
            status, summary = http_json(server, "POST", "/session/stop", {"session_id": started["session_id"]}, token=TOKEN, timeout=60)
            assert status == 200 and summary["ended_reason"] == "user_stop", summary
            messages += client.drain_json(1.5)
            # sau khi phiên xong, gói gỡ được (rồi nhập lại để các test sau còn gói)
            assert http_json(server, "POST", "/packs/remove", {"pack_id": "vad-silero"}, token=TOKEN)[0] == 200
            label, body = routers["manage_packs"].import_pack_http({"archive_path": str(packs_dir / "vad-silero-1.0.0.zip")})
            assert label == 200, body
        finally:
            client.abort()
    wav.unlink(missing_ok=True)

    stopped = [m for m in messages if m["channel"] == "notice" and m["notice"]["code"] == "session_stopped"]
    assert len(stopped) == 1 and stopped[0]["notice"]["level"] == "info" and stopped[0]["notice"]["session_id"] == started["session_id"]
    last_subtitle = max(m["seq"] for m in messages if m["channel"] == "subtitle")
    assert stopped[0]["seq"] > last_subtitle, "session_stopped phát sau bản tin phụ đề cuối của phiên"
    assert messages[-1]["seq"] == stopped[0]["seq"] or all(m["channel"] == "notice" for m in messages if m["seq"] > stopped[0]["seq"])
    print(f"\nsession_stopped seq {stopped[0]['seq']} after last subtitle seq {last_subtitle}; summary {json.dumps(summary, ensure_ascii=True)}")
