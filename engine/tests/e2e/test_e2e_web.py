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
from machine_support import context_with_calibration_dir, make_calibration_dir  # noqa: E402

pytestmark = pytest.mark.e2e

MAIN_PY = ENGINE_DIR / "main.py"
LISTENING = re.compile(r"^listening: http://127\.0\.0\.1:(\d+)/#api=http%3A%2F%2F127\.0\.0\.1%3A\1&token=([A-Za-z0-9_-]+)$")
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
VI_EN = {"source_lang": "vi", "target_lang": "en"}
LANE_VI_EN = {"source_lang": "vi", "target_langs": ["en"]}  # session_request.lanes (hợp đồng 2.0.0)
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
        # Hợp đồng: chưa gọi POST /machine/assess thì chưa có hồ sơ máy: 503 ERR_NOT_READY. Đây là hành vi đúng, không phải lỗi.
        request = {"source": {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0},
                   "lanes": [LANE_VI_EN], "log_text": False}
        status, _, raw = first.request("POST", "/session/start", body=request)
        assert status == 503 and json.loads(raw)["code"] == "ERR_NOT_READY"
        assert first.request("GET", "/session/current")[2] == b'{"active":false,"current":null}'
        # E-008: báo cáo phần cứng thật; chưa có hồ sơ; chưa có gói / đoạn hiệu chuẩn thì assess 404 ERR_PACK_MISSING (không bịa).
        # Chỉ Windows: bước đọc phần cứng thật dùng API Windows (E-009b C1); các bước khác chạy mọi nơi.
        if sys.platform == "win32":
            status, _, raw = first.request("GET", "/machine/hardware")
            report = json.loads(raw)
            assert status == 200 and report["cpu_logical_threads"] >= report["cpu_physical_cores"] >= 1 and report["ram_total_mb"] > 0
            print("\nhardware_report:", json.dumps(report, ensure_ascii=True))
            assert first.request("GET", "/machine/hardware", token=None)[0] == 401
        status, _, raw = first.request("GET", "/machine/profile")
        assert status == 404 and json.loads(raw)["code"] == "ERR_NOT_FOUND"
        if sys.platform == "win32":  # E-009c D1: hai bước này đọc phần cứng Windows (assess) nên chỉ chạy trên Windows
            status, _, raw = first.request("POST", "/machine/assess", body={"force_recalibration": False})
            assert status == 404 and json.loads(raw)["code"] == "ERR_PACK_MISSING"
            assert first.request("PUT", "/machine/tier", body={"tier": "minimum"})[0] == 409
        assert first.request("POST", "/machine/assess", body={"force_recalibration": 1})[0] == 400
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
    clips_dir = make_calibration_dir(models, root.parent / "calibration")
    routers = engine_main.build_web_routers(context_with_calibration_dir(context, clips_dir))
    for pack in PACKS:
        archive = archives / f"{pack}-1.0.0.zip"
        assert archive.is_file(), archive
        label, body = routers["manage_packs"].import_pack_http({"archive_path": str(archive)})
        assert label == 200, body
    yield routers, Path(models), archives  # chưa có hồ sơ máy: test đầu tiên kiểm 503 rồi gọi assess thật
    event_log.close()


@pytest.fixture(scope="module")
def ready_env(web_env):
    """Hồ sơ máy có được bằng POST /machine/assess thật (hiệu chuẩn theo thời gian thực), không dựng tay."""
    routers, models, archives = web_env
    label, body = routers["assess_machine"].run_assessment({"force_recalibration": False})
    assert label == 200, body
    return routers, models, archives


TIER_ORDER = ("below_minimum", "minimum", "recommended")  # thấp -> cao, như TIER_NAMES của assess_machine
CALIBRATION_TIMEOUT_S = 300 # POST /machine/assess hiệu chuẩn theo thời gian thực, 3 lượt (E-009c): khoảng 80-105 s


def http_json(server, method, path, body=None, token="tok-e2e-web", timeout=15):
    from web_support import raw_request

    payload = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"X-LT-Token": token}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    status, _, raw = raw_request(server.port, method, path, headers=headers, body=payload, timeout=timeout)
    return status, json.loads(raw) if raw else None


def test_session_start_is_503_until_assess_then_a_real_session_runs(web_env, tmp_path):
    """Việc 5: lần đầu chuỗi đầu-cuối chạy qua máy chủ web thật: 503 -> assess thật -> phiên tệp vi->en qua HTTP."""
    from web_support import make_config, running_server

    routers, models, _ = web_env
    wav = splice(vi_wavs(str(models)), tmp_path / "in.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0},
               "lanes": [LANE_VI_EN], "log_text": False}
    with running_server(routers, make_config(), token="tok-e2e-web") as (server, _):
        status, body = http_json(server, "POST", "/session/start", request)
        assert status == 503 and body["code"] == "ERR_NOT_READY"
        assert http_json(server, "GET", "/machine/profile")[0] == 404
        status, hardware = http_json(server, "GET", "/machine/hardware")
        assert status == 200
        began = time.monotonic()
        status, profile = http_json(server, "POST", "/machine/assess", {"force_recalibration": False}, timeout=CALIBRATION_TIMEOUT_S)
        elapsed = time.monotonic() - began
        print(f"\nPOST /machine/assess -> {status} in {elapsed:.1f} s;", "machine_profile:", json.dumps(profile, ensure_ascii=True))
        print("hardware (calibration machine):", json.dumps(hardware, ensure_ascii=True))
        assert status == 200 and profile["tier_source"] == "calibration" and profile["measurements"] is not None
        assert http_json(server, "GET", "/machine/profile") == (200, profile)
        # lần hai (như khi giao diện mở lại): không hiệu chuẩn nữa. Ngoại lệ (hợp đồng 1.3.0, E-012): hồ sơ below_minimum được đo lại ĐÚNG MỘT LẦN
        # ở lần kiểm tra kế tiếp (hiệu chuẩn thật, cần timeout dài, giữ mức cao hơn); chỉ lần sau đó mới dùng lại hồ sơ.
        began = time.monotonic()
        if profile["tier"] == "below_minimum":
            status, second = http_json(server, "POST", "/machine/assess", {"force_recalibration": False}, timeout=CALIBRATION_TIMEOUT_S)
            assert status == 200 and second["tier_source"] == "calibration" and second["measurements"] is not None
            assert TIER_ORDER.index(second["tier"]) >= TIER_ORDER.index(profile["tier"])
            profile = second
            assert http_json(server, "GET", "/machine/profile") == (200, profile)
            began = time.monotonic()
        assert http_json(server, "POST", "/machine/assess", {"force_recalibration": False}) == (200, profile)
        assert time.monotonic() - began < 5
        status, started = http_json(server, "POST", "/session/start", request)
        assert status == 200 and started["tier"] == profile["tier"], started
        deadline = time.monotonic() + SESSION_TIMEOUT_S
        while http_json(server, "GET", "/session/current")[1]["active"]:
            assert time.monotonic() < deadline, "session did not end"
            time.sleep(POLL_S)
        status, summary = http_json(server, "POST", "/session/stop", {"session_id": started["session_id"]})
    wav.unlink(missing_ok=True)
    print("session_summary:", json.dumps(summary, ensure_ascii=True))
    assert status == 200 and (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert summary["final_segment_count"] >= 1 and summary["translated_segment_count"] >= 1


def test_session_over_http_with_real_routers(ready_env, tmp_path):
    from web_support import make_config, running_server

    routers, models, _ = ready_env
    wav = splice(vi_wavs(str(models)), tmp_path / "in.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0},
               "lanes": [LANE_VI_EN], "log_text": False}
    with running_server(routers, make_config(), token="tok-e2e-web") as (server, _):
        status, started = http_json(server, "POST", "/session/start", request)
        assert status == 200 and started["lanes"][0]["source_lang"] == "vi" and started["lanes"][0]["target_langs"] == ["en"] and started["active_lane_id"] == 1 and started["tier"] in ("below_minimum", "minimum", "recommended"), started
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


def test_second_start_while_the_first_is_still_loading_is_a_conflict(ready_env, tmp_path):
    from web_support import make_config, running_server

    routers, models, _ = ready_env
    wav = splice(vi_wavs(str(models)), tmp_path / "in.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 8.0},
               "lanes": [LANE_VI_EN], "log_text": False}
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


def test_diagnostics_exported_during_a_real_measurement_session_contain_no_text(ready_env, tmp_path):
    """E-009: phiên đo thật (log_text = true, nhật ký phiên CÓ chữ) xuất chẩn đoán khi đang chạy, tải về bằng token trong query; gói không chữ."""
    import io
    import zipfile

    from web_support import make_config, raw_request, running_server

    routers, models, _ = ready_env
    wav = splice(vi_wavs(str(models)), tmp_path / "in.wav")
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0},
               "lanes": [LANE_VI_EN], "log_text": True}
    with running_server(routers, make_config(), token="tok-e2e-web") as (server, _):
        status, started = http_json(server, "POST", "/session/start", request)
        assert status == 200, started
        session_log = Path(started["log_path"])
        deadline = time.monotonic() + SESSION_TIMEOUT_S
        while '"event":"final_emitted"' not in session_log.read_text(encoding="utf-8", errors="replace") if session_log.exists() else True:
            assert time.monotonic() < deadline, "no sentence was logged"
            time.sleep(POLL_S)
        assert http_json(server, "GET", "/session/current")[1]["active"] is True  # xuất KHI phiên còn chạy
        status, bundle = http_json(server, "POST", "/diagnostics/export", {"target_path": None})
        assert status == 200, bundle
        name = Path(bundle["zip_path"]).name
        status, headers, content = raw_request(server.port, "GET", f"/diagnostics/download?file_name={name}&token=tok-e2e-web")
        assert status == 200 and headers["content-type"] == "application/zip" and len(content) == bundle["size_bytes"]
        while http_json(server, "GET", "/session/current")[1]["active"]:
            assert time.monotonic() < deadline, "session did not end"
            time.sleep(POLL_S)
        http_json(server, "POST", "/session/stop", {"session_id": started["session_id"]})
    wav.unlink(missing_ok=True)
    original = session_log.read_text(encoding="utf-8")
    texts = [json.loads(row)["text"] for row in original.splitlines() if row]
    real_text = [t for t in texts if t]
    assert real_text, "the original session log must contain recognised text for this test to mean anything"
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        names = sorted(z.namelist())
        print("\ndiagnostic bundle files:", names, "size", len(content))
        assert f"logs/{session_log.name}" in names and "settings.json" in names
        assert all(n == "settings.json" or n.startswith("logs/") for n in names)
        rows = [json.loads(row) for n in names if n.startswith("logs/") for row in z.read(n).decode("utf-8").splitlines() if row]
        assert rows and all(row["text"] is None for row in rows)
        blob = b"".join(z.read(n) for n in names).decode("utf-8")
    assert not any(t in blob for t in real_text) and "tok-e2e-web" not in blob
    print("zip rows:", len(rows), "text fields all null; recognised sentences in the original log:", len(real_text))
