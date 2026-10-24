"""Đầu-cuối thật của chế độ web (E-007a Việc 7). Không âm thanh mô phỏng: WAV ghép từ test_wavs của nhà phát hành.

7a (không cần mô hình, chạy mặc định): tiến trình engine thật --mode web --no-browser.
7b, 7c (cần gói thật): bật bằng
    $env:LT_PACKS_DIR="E:\\LiveTranslate_models\\packs"; $env:LT_MODELS_DIR="E:\\LiveTranslate_models"
    ($env:LT_PACK_ARCHIVES_DIR nếu zip gói nằm ở thư mục khác LT_PACKS_DIR)
    engine\\.venv\\Scripts\\python -m pytest engine\\tests\\e2e\\test_e2e_web.py -m e2e -s -q
"""
from __future__ import annotations

import http.client
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import tracemalloc
import wave
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR / "tests" / "web"))
sys.path.insert(0, str(ENGINE_DIR))

from test_replay_e2e import PACKS, VI_SENTENCES, VI_WAVS, splice, vi_wavs  # noqa: E402

pytestmark = pytest.mark.e2e

MAIN_PY = ENGINE_DIR / "main.py"
LISTENING = re.compile(r"^listening: http://127\.0\.0\.1:(\d+)/#api=http%3A%2F%2F127\.0\.0\.1%3A\1&token=([A-Za-z0-9_-]+)$")
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
VI_EN = {"source_lang": "vi", "target_lang": "en"}
POLL_S = 0.25
SESSION_TIMEOUT_S = 180
IS_WINDOWS = sys.platform == "win32"


# ---------------------------------------------------------------- 7a: tiến trình thật

class EngineProcess:
    def __init__(self, data_root: Path, decoy: Path):
        env = dict(os.environ, LOCALAPPDATA=str(decoy))
        env.pop("PYTHONPATH", None)
        flags = subprocess.CREATE_NEW_PROCESS_GROUP if IS_WINDOWS else 0
        self.proc = subprocess.Popen(
            [sys.executable, str(MAIN_PY), "--mode", "web", "--no-browser", "--data-root", str(data_root)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env, creationflags=flags,
        )
        self.stderr_lines: list[str] = []
        match = None
        while match is None:
            line = self.proc.stderr.readline()
            assert line, f"engine exited early: {self.stderr_lines!r}"
            self.stderr_lines.append(line.rstrip("\n"))
            match = LISTENING.match(line.strip())
        self.port, self.token = int(match.group(1)), match.group(2)
        threading.Thread(target=self._drain, daemon=True).start()

    def _drain(self):
        for line in self.proc.stderr:
            self.stderr_lines.append(line.rstrip("\n"))

    def request(self, method, path, *, body=None, token="__own__", host=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            conn.putheader("Host", host or f"127.0.0.1:{self.port}")
            if token == "__own__":
                token = self.token
            if token is not None:
                conn.putheader("X-LT-Token", token)
            data = None
            if body is not None:
                data = json.dumps(body).encode("utf-8")
                conn.putheader("Content-Type", "application/json")
                conn.putheader("Content-Length", str(len(data)))
            for k, v in (headers or {}).items():
                conn.putheader(k, v)
            conn.endheaders(data)
            response = conn.getresponse()
            raw = response.read()
            return response.status, response.getheader("content-type"), raw
        finally:
            conn.close()

    def stop_gracefully(self, timeout=30) -> int:
        """Ctrl+C: SIGINT trên POSIX, Ctrl+Break (SIGBREAK) trên Windows. Trả mã thoát."""
        self.proc.send_signal(signal.CTRL_BREAK_EVENT if IS_WINDOWS else signal.SIGINT)
        code = self.proc.wait(timeout=timeout)
        self.proc.stdout.close()
        self.proc.stderr.close()
        return code

    def kill(self):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=15)
        self.proc.stdout.close()
        self.proc.stderr.close()


def test_web_engine_process_end_to_end(tmp_path):
    data_root, decoy = tmp_path / "data_root", tmp_path / "decoy"
    decoy.mkdir()
    first = EngineProcess(data_root, decoy)
    try:
        assert first.request("GET", "/settings", token=None)[0] == 401
        assert first.request("GET", "/settings", host="evil.example:80")[0] == 401
        status, _, raw = first.request("GET", "/settings")
        assert status == 200 and json.loads(raw)["subtitle_theme"] == "system"
        saved = json.loads(raw) | {"subtitle_theme": "dark", "subtitle_font_scale": 1.75, "show_source_line": False}
        assert first.request("PUT", "/settings", body=saved)[0] == 200
        status, content_type, page = first.request("GET", "/", token=None)
        assert status == 200 and content_type.startswith("text/html")  # chưa biên dịch ui: trang chẩn đoán (hoặc index.html nếu đã có)
        # Hợp đồng: chưa có hồ sơ máy (E-008) thì 503 ERR_NOT_READY. Đây là hành vi đúng, không phải lỗi.
        request = {"source": {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0},
                   "direction": VI_EN, "log_text": False}
        status, _, raw = first.request("POST", "/session/start", body=request)
        assert status == 503 and json.loads(raw)["code"] == "ERR_NOT_READY"
        assert first.request("GET", "/session/current")[2] == b'{"active":false,"current":null}'
        assert first.stop_gracefully() == 0
        stderr = "\n".join(first.stderr_lines)
        assert stderr.count("listening: ") == 1 and stderr.count(first.token) == 1
    finally:
        first.kill()

    second = EngineProcess(data_root, decoy)
    try:
        status, _, raw = second.request("GET", "/settings")
        assert status == 200 and json.loads(raw) == saved  # còn nguyên sau khi dừng và khởi động lại
        assert second.token != first.token
        assert second.stop_gracefully() == 0
    finally:
        second.kill()
    assert list(decoy.iterdir()) == []


# ---------------------------------------------------------------- 7b, 7c: Router thật, gói thật

@pytest.fixture(scope="module")
def web_env(e2e_dirs, tmp_path_factory):
    packs_dir, models = e2e_dirs
    archives = Path(os.environ.get("LT_PACK_ARCHIVES_DIR") or packs_dir)
    import main as engine_main

    root = tmp_path_factory.mktemp("e2e_web") / "data_root"
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = engine_main.build_event_log(config)
    context = engine_main.EngineContext(config=config, event_log=event_log)
    routers = engine_main.build_web_routers(context)
    for pack in PACKS:
        archive = archives / f"{pack}-1.0.0.zip"
        assert archive.is_file(), archive
        label, body = routers["manage_packs"].import_pack_http({"archive_path": str(archive)})
        assert label == 200, body
    profile = {
        "tier": "minimum", "tier_source": "calibration", "tuning": TUNING, "measurements": None, "advice": [],
        "calibrated_wall_ms": int(time.time() * 1000), "pack_fingerprint": "e2e-hand-made",
    }
    assert routers["translate_live"].apply_profile(profile) == (200, None)  # do chính test gọi: E-008 chưa có
    yield routers, Path(models), archives
    event_log.close()


def http_json(server, method, path, body=None, token="tok-e2e-web"):
    from web_support import raw_request

    payload = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"X-LT-Token": token}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    status, _, raw = raw_request(server.port, method, path, headers=headers, body=payload)
    return status, json.loads(raw) if raw else None


def test_session_over_http_with_real_routers(web_env, tmp_path):
    from web_support import make_config, running_server

    routers, models, _ = web_env
    wav = splice(vi_wavs(str(models)), tmp_path / "in.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0},
               "direction": VI_EN, "log_text": False}
    with running_server(routers, make_config(), token="tok-e2e-web") as (server, _):
        status, started = http_json(server, "POST", "/session/start", request)
        assert status == 200 and started["direction"] == VI_EN and started["tier"] == "minimum", started
        assert http_json(server, "GET", "/session/current")[1]["active"] is True
        status, conflict = http_json(server, "POST", "/session/start", request)
        assert status == 409 and conflict["code"] == "ERR_CONFLICT"
        deadline = time.monotonic() + SESSION_TIMEOUT_S
        while http_json(server, "GET", "/session/current")[1]["active"]:
            assert time.monotonic() < deadline, "session did not end"
            time.sleep(POLL_S)
        status, summary = http_json(server, "POST", "/session/stop", {"session_id": started["session_id"]})
    wav.unlink(missing_ok=True)
    print("\nsession_summary:", json.dumps(summary, ensure_ascii=True))
    assert status == 200
    assert (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert summary["final_segment_count"] == 3 and summary["translated_segment_count"] == 3


def test_second_start_while_the_first_is_still_loading_is_a_conflict(web_env, tmp_path):
    from web_support import make_config, running_server

    routers, models, _ = web_env
    wav = splice(vi_wavs(str(models)), tmp_path / "in.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 8.0},
               "direction": VI_EN, "log_text": False}
    results: dict = {}
    with running_server(routers, make_config(), token="tok-e2e-web") as (server, _):
        first = threading.Thread(target=lambda: results.update(first=http_json(server, "POST", "/session/start", request)))
        first.start()
        time.sleep(0.05)  # đang nạp mô hình: _open đã đặt phiên hiện tại ngay từ đầu nên bản thứ hai thấy xung đột
        second = http_json(server, "POST", "/session/start", request)
        first.join(timeout=60)
        started = results["first"][1]
        deadline = time.monotonic() + SESSION_TIMEOUT_S
        while http_json(server, "GET", "/session/current")[1]["active"]:
            assert time.monotonic() < deadline
            time.sleep(POLL_S)
        http_json(server, "POST", "/session/stop", {"session_id": started["session_id"]})
    wav.unlink(missing_ok=True)
    print("\nsecond start while loading:", second[0])
    assert results["first"][0] == 200 and second[0] == 409


def multipart_body(file_name: str, content: bytes) -> tuple[bytes, str]:
    boundary = "----e2eboundary"
    head = (f'--{boundary}\r\nContent-Disposition: form-data; name="file_name"\r\n\r\n{file_name}\r\n'
            f'--{boundary}\r\nContent-Disposition: form-data; name="content"; filename="x"\r\n'
            "Content-Type: application/octet-stream\r\n\r\n").encode()
    return head + content + f"\r\n--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def upload(server, file_name: str, content: bytes, token="tok-e2e-web"):
    from web_support import raw_request

    body, content_type = multipart_body(file_name, content)
    status, _, raw = raw_request(server.port, "POST", "/packs/upload", headers={"X-LT-Token": token, "Content-Type": content_type}, body=body)
    return status, json.loads(raw)


def test_pack_upload_with_a_real_zip_a_broken_zip_and_a_big_file(web_env, tmp_path):
    from web_support import make_config, running_server

    routers, _, archives = web_env
    smallest = min((archives / f"{pack}-1.0.0.zip" for pack in PACKS), key=lambda p: p.stat().st_size)
    data = smallest.read_bytes()
    with running_server(routers, make_config(upload_max_mb=400), token="tok-e2e-web") as (server, _):
        status, result = upload(server, smallest.name, data)
        assert status == 200, result
        listed = http_json(server, "GET", "/packs")[1]
        assert result["pack_id"] in {p["pack_id"] for p in listed}
        assert upload(server, "broken-1.0.0.zip", data[: len(data) // 2])[0] == 422
        assert upload(server, "garbage-1.0.0.zip", b"not a zip at all")[0] == 422

        # Dụng cụ đo truyền tải (KHÔNG phải số đo mô hình): 300 MB dữ liệu ngẫu nhiên đặt tên x.zip phải bị 422.
        size = 300 * 1024 * 1024
        blob = os.urandom(size)
        body, content_type = multipart_body("x.zip", blob)
        del blob
        from web_support import raw_request

        tracemalloc.start()
        tracemalloc.reset_peak()
        status, _, raw = raw_request(server.port, "POST", "/packs/upload",
                                     headers={"X-LT-Token": "tok-e2e-web", "Content-Type": content_type}, body=body)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        print(f"\n300 MB upload -> {status}; Python allocation peak {peak / size:.2f} x file size ({peak / 2**20:.0f} MiB)")
        assert status == 422 and json.loads(raw)["code"] == "ERR_PACK_INVALID"
    with running_server(routers, make_config(upload_max_mb=1), token="tok-e2e-web") as (small_server, _):
        assert upload(small_server, "big.zip", b"z" * (1024 * 1024 + 1))[0] == 400
