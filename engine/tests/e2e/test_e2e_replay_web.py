"""Đầu-cuối thật của `engine replay-web` (E-009b Việc 3): tiến trình engine thật, mô hình thật vi->en và vi->vi, WAV ghép từ test_wavs của
nhà phát hành (không âm thanh mô phỏng). Test đóng vai một giao diện: đọc --ready-file, mở WebSocket, hỏi giờ, gửi render_ack dồn.

Bật bằng:  $env:LT_PACKS_DIR="E:\\LiveTranslate_models\\packs"; $env:LT_MODELS_DIR="E:\\LiveTranslate_models"
           engine\\.venv\\Scripts\\python -m pytest engine\\tests\\e2e\\test_e2e_replay_web.py -m e2e -s -q
Chuỗi với trình duyệt thật do B-004 và Orchestrator chạy; ở đây không có trình duyệt.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR / "tests" / "web"))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "translate_live"))

from test_replay_e2e import MAIN_PY, TUNING, VI_SENTENCES, data_root, splice, vi_wavs  # noqa: E402,F401
from ws_support import IDLE, WsClient  # noqa: E402

pytestmark = pytest.mark.e2e

CLIENT = "e2e-ui"
READY_TIMEOUT_S = 60
RUN_TIMEOUT_S = 240


class Engine:
    """`engine --mode cli replay-web` ở tiến trình con; đọc stdout/stderr bằng luồng riêng và ghi mốc thời gian dòng đầu của stdout."""

    def __init__(self, data_root: Path, order: dict, tmp_path: Path):
        self.order_file = tmp_path / "order.json"
        self.order_file.write_text(json.dumps(order), encoding="utf-8")
        self.ready_file = tmp_path / "ready.json"
        env = dict(os.environ)
        env.pop("PYTHONPATH", None)
        self.proc = subprocess.Popen(
            [sys.executable, str(MAIN_PY), "--mode", "cli", "--data-root", str(data_root), "replay-web",
             "--input", str(self.order_file), "--ready-file", str(self.ready_file)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env,
        )
        self.stdout_lines: list[str] = []
        self.stdout_at: float | None = None
        self.stderr_text: list[str] = []
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=lambda: self.stderr_text.extend(self.proc.stderr), daemon=True).start()

    def _read_stdout(self) -> None:
        for line in self.proc.stdout:
            if self.stdout_at is None:
                self.stdout_at = time.monotonic()
            self.stdout_lines.append(line)

    def wait_ready(self) -> tuple[int, str, str]:
        deadline = time.monotonic() + READY_TIMEOUT_S
        while time.monotonic() < deadline:
            if self.ready_file.exists():
                data = json.loads(self.ready_file.read_text(encoding="utf-8"))
                assert set(data) == {"ui_url"}
                url = urlparse(data["ui_url"])
                return url.port, parse_qs(url.fragment)["token"][0], data["ui_url"]
            assert self.proc.poll() is None, f"engine exited early: {self.stderr_text}"
            time.sleep(0.05)
        raise AssertionError("ready file never appeared")

    def finish(self) -> int:
        code = self.proc.wait(RUN_TIMEOUT_S)
        time.sleep(0.2)
        return code

    def kill(self) -> None:
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(10)


def http(port: int, method: str, path: str, token: str, body: dict | None = None) -> tuple[int, object]:
    from web_support import raw_request

    payload = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"X-LT-Token": token}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    status, _, raw = raw_request(port, method, path, headers=headers, body=payload, timeout=30)
    return status, json.loads(raw) if raw else None


def drive_ui(port: int, token: str, *, probe: bool = True, on_first_final=None) -> dict:
    """Một giao diện: kết nối, hỏi giờ, nhận bản tin, gửi render_ack dồn cho bản tin lớn nhất đã nhận. Chạy tới khi bị đóng."""
    client = WsClient(port, f"/ws/subtitles?client_id={CLIENT}&last_seq=0&token={token}", timeout=10)
    assert client.accepted
    result = {"messages": [], "closed": None, "closed_at": None, "acked": 0}
    if probe:
        status, reply = http(port, "POST", "/clock/probe", token, {"client_id": CLIENT, "client_wall_ms": int(time.time() * 1000)})
        assert status == 200 and set(reply) == {"client_wall_ms", "engine_wall_ms"}
    session_id = None
    called = False
    try:
        while True:
            event = client.recv(30)
            if event is IDLE:
                continue
            if event[0] in ("close", "eof"):
                result["closed"], result["closed_at"] = event, time.monotonic()
                break
            message = json.loads(event[1])
            result["messages"].append(message)
            item = message["subtitle"] or message["notice"]
            session_id = item["session_id"]
            if on_first_final and not called and message["channel"] == "subtitle" and message["subtitle"]["kind"] == "source_final":
                called = True
                on_first_final(port, token)
            client.send_json({"client_id": CLIENT, "session_id": session_id, "seq": message["seq"], "rendered_wall_ms": int(time.time() * 1000)})
            result["acked"] = message["seq"]
    finally:
        client.abort()
    return result


def order_for(wav: Path, direction: dict, *, factor=2.0, wait=60_000, linger=1500, log_text=False) -> dict:
    source = {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": factor}
    return {"session": {"source": source, "direction": direction, "log_text": log_text, "tuning": TUNING},
            "ui_wait_ms": wait, "ui_linger_ms": linger}


def log_events(summary: dict) -> list[dict]:
    return [json.loads(line) for line in Path(summary["log_path"]).read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("target", ["en", "vi"])
def test_a_ui_drives_a_full_session_and_everything_is_cleaned_up(e2e_dirs, data_root, tmp_path, target):
    wav = splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav")
    began_ms = int(time.time() * 1000)
    engine = Engine(data_root, order_for(wav, {"source_lang": "vi", "target_lang": target}), tmp_path)
    try:
        port, token, url = engine.wait_ready()
        assert url.startswith(f"http://127.0.0.1:{port}/#api=") and "&token=" in url
        # trong lúc chờ giao diện: giữ chỗ phiên (R4) — start_session 409, kiểm tra máy 409, current active true
        status, body = http(port, "POST", "/session/start", token,
                            {"source": {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0},
                             "lanes": [{"source_lang": "vi", "target_langs": [target]}], "log_text": False})
        assert status == 409 and body["code"] == "ERR_CONFLICT", (status, body)
        assert http(port, "POST", "/machine/assess", token, {"force_recalibration": False})[0] == 409
        assert http(port, "GET", "/session/current", token)[1] == {"active": True, "current": None}
        ui = drive_ui(port, token)
        code = engine.finish()
    finally:
        engine.kill()
        wav.unlink(missing_ok=True)
    out = "".join(engine.stdout_lines)
    err = "".join(engine.stderr_text)
    assert code == 0, (out, err[-2000:])
    assert len(engine.stdout_lines) == 1, out
    summary = json.loads(out)
    print("\nsession_summary:", json.dumps(summary, ensure_ascii=True))
    assert (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert summary["final_segment_count"] == 3 and summary["translated_segment_count"] == (3 if target == "en" else 0)
    assert summary["chunks_dropped"] == 0
    # kết nối bị đóng 1001 khi tắt, trước khi dòng JSON kết quả được in (máy chủ đã tắt trước khi in)
    assert ui["closed"] is not None and ui["closed"][0] == "close" and ui["closed"][1] == 1001, ui["closed"]
    assert engine.stdout_at is not None and ui["closed_at"] <= engine.stdout_at
    assert not engine.ready_file.exists()
    # token không ở stdout, stderr, nhật ký
    assert token not in out and token not in err and url not in err and "listening" not in err
    events = log_events(summary)
    assert all(token not in json.dumps(e) for e in events)
    for path in (Path(summary["log_path"]).parent).glob("*"):
        assert token not in path.read_text(encoding="utf-8", errors="replace")
    # nhật ký có ui_rendered đúng client_id, seq dồn tới bản tin lớn nhất đã nhận, và một lượt hỏi giờ
    rendered = [e for e in events if e["event"] == "ui_rendered"]
    assert rendered and {e["client_id"] for e in rendered} == {CLIENT} and {e["session_id"] for e in rendered} == {summary["session_id"]}
    assert max(e["count"] for e in rendered) == max(m["seq"] for m in ui["messages"]) == ui["acked"]
    # lượt hỏi giờ diễn ra TRƯỚC phiên (engine chờ nó) nên nằm ở tệp nhật ký ngoài phiên (session_id null), cùng thư mục nhật ký
    every = [json.loads(line) for path in Path(summary["log_path"]).parent.glob("*.jsonl") for line in path.read_text(encoding="utf-8").splitlines()]
    offsets = [e for e in every if e["event"] == "clock_offset_estimated" and e["wall_ms"] >= began_ms]  # data_root dùng chung cả module
    assert len(offsets) == 1 and offsets[0]["client_id"] == CLIENT and offsets[0]["session_id"] is None
    kinds = [m["subtitle"]["kind"] for m in ui["messages"] if m["channel"] == "subtitle"]
    assert kinds.count("source_final") == 3 and kinds.count("translation") == (3 if target == "en" else 0)
    finals = [m["subtitle"]["text"] for m in ui["messages"] if m["channel"] == "subtitle" and m["subtitle"]["kind"] == "source_final"]
    assert finals == VI_SENTENCES
    assert "tier=none" in [e for e in events if e["event"] == "session_start"][0]["detail"]
    assert all(e["text"] is None for e in events), "log_text=false: không có chữ trong nhật ký"


def test_no_ui_in_time_is_503_and_the_server_and_file_are_gone(e2e_dirs, data_root, tmp_path):
    wav = splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav")
    engine = Engine(data_root, order_for(wav, {"source_lang": "vi", "target_lang": "en"}, wait=1500, linger=0), tmp_path)
    started = time.monotonic()
    try:
        port, token, _ = engine.wait_ready()
        code = engine.finish()
    finally:
        engine.kill()
        wav.unlink(missing_ok=True)
    out = "".join(engine.stdout_lines)
    assert code == 8, (out, "".join(engine.stderr_text)[-1500:])
    body = json.loads(out)
    assert body == {"code": "ERR_NOT_READY", "message": "no UI connected", "details": "no UI connected within ui_wait_ms"}
    assert len(engine.stdout_lines) == 1 and not engine.ready_file.exists() and time.monotonic() - started >= 1.4
    assert token not in out + "".join(engine.stderr_text)


def test_a_ui_that_connects_but_never_asks_for_the_time_does_not_start_the_session(e2e_dirs, data_root, tmp_path):
    wav = splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav")
    engine = Engine(data_root, order_for(wav, {"source_lang": "vi", "target_lang": "en"}, wait=2000, linger=0), tmp_path)
    try:
        port, token, _ = engine.wait_ready()
        client = WsClient(port, f"/ws/subtitles?client_id={CLIENT}&last_seq=0&token={token}", timeout=10)
        assert client.accepted
        code = engine.finish()
        closed = client.wait_closed(5)
        client.abort()
    finally:
        engine.kill()
        wav.unlink(missing_ok=True)
    assert code == 8 and json.loads("".join(engine.stdout_lines))["code"] == "ERR_NOT_READY"
    assert closed[0] == "close" and closed[1] == 1001


def test_removing_the_packs_of_the_running_web_session_is_409_each(e2e_dirs, data_root, tmp_path):
    wav = splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav")
    engine = Engine(data_root, order_for(wav, {"source_lang": "vi", "target_lang": "en"}, factor=1.0, linger=500), tmp_path)
    answers = {}

    def during(port, token):
        for pack_id in ("mt-envit5", "asr-vi-zipformer", "vad-silero"):
            answers[pack_id] = http(port, "POST", "/packs/remove", token, {"pack_id": pack_id})[0]
        answers["stop_other"] = http(port, "POST", "/session/start", token, {
            "source": {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0},
            "lanes": [{"source_lang": "vi", "target_langs": ["en"]}], "log_text": False})[0]

    try:
        port, token, _ = engine.wait_ready()
        drive_ui(port, token, on_first_final=during)
        code = engine.finish()
    finally:
        engine.kill()
        wav.unlink(missing_ok=True)
    assert code == 0, "".join(engine.stderr_text)[-2000:]
    assert answers == {"mt-envit5": 409, "asr-vi-zipformer": 409, "vad-silero": 409, "stop_other": 409}


def test_post_session_stop_ends_a_web_session_as_user_stop(e2e_dirs, data_root, tmp_path):
    wav = splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav")
    engine = Engine(data_root, order_for(wav, {"source_lang": "vi", "target_lang": "en"}, factor=1.0, linger=500), tmp_path)
    try:
        port, token, _ = engine.wait_ready()
        client = WsClient(port, f"/ws/subtitles?client_id={CLIENT}&last_seq=0&token={token}", timeout=10)
        http(port, "POST", "/clock/probe", token, {"client_id": CLIENT, "client_wall_ms": int(time.time() * 1000)})
        messages = []
        while True:
            message = json.loads(client.recv(30)[1])
            messages.append(message)
            session_id = (message["subtitle"] or message["notice"])["session_id"]
            if message["channel"] == "subtitle" and message["subtitle"]["kind"] == "source_final":
                break
        status, summary = http(port, "POST", "/session/stop", token, {"session_id": session_id})
        assert status == 200 and summary["ended_reason"] == "user_stop", summary
        tail = client.drain_json(1.0)
        client.abort()
        code = engine.finish()
    finally:
        engine.kill()
        wav.unlink(missing_ok=True)
    assert code == 0 and json.loads("".join(engine.stdout_lines))["ended_reason"] == "user_stop"
    codes = [m["notice"]["code"] for m in messages + tail if m["channel"] == "notice"]
    assert codes.count("session_stopped") == 1 and "source_ended" not in codes
