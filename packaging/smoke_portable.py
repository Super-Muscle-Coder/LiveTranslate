# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-10-31#P001b
# last_updated_at: 2026-10-31T14:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Kiểm khói bản chạy di động (P-001a Việc 4). Chép dist\engine ra hai nơi (đường dẫn thường và đường dẫn có dấu cách + tiếng
#       Việt có dấu), rồi chạy: cli không lệnh con; import-pack bốn gói; replay vi->en và en->vi; web (GET / không token là index.html
#       giao diện, /settings, /machine/hardware, /audio/devices, WebSocket sai token 403, thoát êm bằng CTRL_BREAK_EVENT mã 0);
#       stderr không có dòng process_qos:; calibration có mặt; dist và thư mục data ban đầu không chứa dữ liệu người dùng.
#       KHÔNG chạy POST /machine/assess (nặng). Chỉ kết thúc tiến trình do chính script mở (giữ Popen), không giết theo tên.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
"""Kiểm khói bản chạy di động.

    py -3.11 packaging\\smoke_portable.py [--out E:\\LiveTranslate_build\\p001b] [--skip-engine-run]
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import http.client
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_guard  # noqa: E402

DEFAULT_OUT = Path(r"E:\LiveTranslate_build\p001b")
MODELS = Path(os.environ.get("LT_MODELS_DIR", r"E:\LiveTranslate_models"))
PACKS = Path(os.environ.get("LT_PACKS_DIR", str(MODELS / "packs")))
PACK_NAMES = ("vad-silero", "asr-vi-zipformer", "asr-en-parakeet", "mt-envit5")
VI_WAVS = MODELS / "zipformer_vi_int8_2025_04_20" / "sherpa-onnx-zipformer-vi-int8-2025-04-20" / "test_wavs"
EN_WAVS = MODELS / "parakeet_tdt_0.6b_v2_int8" / "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8" / "test_wavs"
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
LOCATIONS = ("plain", "Thư mục thử nghiệm có dấu")
LISTEN_TIMEOUT_S = 90
HTTP_TIMEOUT_S = 120
STOP_TIMEOUT_S = 30
CLI_TIMEOUT_S = 900
QOS_PREFIX = "process_qos:"
USER_DATA_SUFFIXES = (".log", ".jsonl", ".wav", ".mp3", ".flac")
ALLOWED_WAV = ("cal_vi.wav", "cal_en.wav")
USER_DATA_NAMES = ("settings.json", "glossary.json", "machine_profile.json", "consent")


BUILD_ROOT: Path | None = None


def log(msg: str) -> None:
    print(msg, flush=True)


def _rm(path: Path) -> None:
    """Mọi lần xóa của kiểm khói đi qua build_guard.safe_remove (chỉ dưới <out>\\run, và <out> phải có .lt_build_root)."""
    assert BUILD_ROOT is not None
    build_guard.safe_remove(path, BUILD_ROOT)


class Recorder:
    def __init__(self, label: str) -> None:
        self.label = label
        self.checks: list[dict] = []
        self.stderr_lines: list[str] = []
        self.findings: list[dict] = []

    def check(self, name: str, ok: bool, detail=None) -> bool:
        self.checks.append({"name": name, "ok": bool(ok), "detail": detail})
        log(f"[{self.label}] {'OK  ' if ok else 'FAIL'} {name}" + (f" -- {detail}" if (detail is not None and not ok) else ""))
        return bool(ok)

    @property
    def all_ok(self) -> bool:
        return all(c["ok"] for c in self.checks)


def run_cli(exe: Path, data_root: Path, *args: str, rec: Recorder | None = None) -> tuple[int, str, str, float]:
    t = time.perf_counter()
    r = subprocess.run([str(exe), "--mode", "cli", "--data-root", str(data_root), *args], capture_output=True, text=True,
                       encoding="utf-8", timeout=CLI_TIMEOUT_S)
    if rec is not None:
        rec.stderr_lines.extend(r.stderr.splitlines())
    return r.returncode, r.stdout, r.stderr, time.perf_counter() - t


def splice(sources: list[Path], out: Path) -> Path:
    with wave.open(str(sources[0])) as f:
        rate = f.getframerate()

    def silence(seconds: float) -> bytes:
        return bytes(int(rate * seconds) * 2)

    frames = silence(1)
    for s in sources:
        with wave.open(str(s)) as w:
            frames += w.readframes(w.getnframes()) + silence(2)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(frames)
    return out


def http_req(port: int, method: str, path: str, token: str | None = None, body=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=HTTP_TIMEOUT_S)
    headers = {"Host": f"127.0.0.1:{port}"}
    if token:
        headers["X-LT-Token"] = token
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    c.request(method, path, body=data, headers=headers)
    r = c.getresponse()
    payload = r.read()
    c.close()
    return r.status, payload


def ws_status(port: int, query: str) -> str:
    s = socket.create_connection(("127.0.0.1", port), timeout=30)
    key = base64.b64encode(os.urandom(16)).decode()
    s.sendall((f"GET /ws/subtitles?{query} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
               f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        d = s.recv(4096)
        if not d:
            break
        buf += d
    s.close()
    return buf.decode(errors="replace").splitlines()[0] if buf else ""


@contextlib.contextmanager
def web_session(exe: Path, data_root: Path):
    """Mở `engine.exe --mode web --no-browser`; trả (port, token, stderr_lines, stop_info). Tắt êm khi thoát khối."""
    proc = subprocess.Popen([str(exe), "--mode", "web", "--no-browser", "--data-root", str(data_root)], stderr=subprocess.PIPE,
                            stdout=subprocess.PIPE, text=True, encoding="utf-8", creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    lines: list[str] = []
    listening = threading.Event()
    found: dict = {}

    def pump() -> None:
        for line in proc.stderr:
            lines.append(line.rstrip("\r\n"))
            if line.startswith("listening:") and not found:
                u = urllib.parse.urlparse(line.split(" ", 1)[1].strip())
                found["port"] = u.port
                found["token"] = urllib.parse.parse_qs(u.fragment)["token"][0]
                listening.set()

    threading.Thread(target=pump, daemon=True).start()
    threading.Thread(target=lambda: proc.stdout.read(), daemon=True).start()
    stop: dict = {}
    try:
        if not listening.wait(LISTEN_TIMEOUT_S):
            raise RuntimeError("no 'listening:' line; stderr=" + " | ".join(lines[-5:]))
        yield found["port"], found["token"], lines, stop
    finally:
        t = time.perf_counter()
        graceful = True
        try:
            os.kill(proc.pid, signal.CTRL_BREAK_EVENT)
            proc.wait(STOP_TIMEOUT_S)
        except Exception:  # noqa: BLE001 - dừng cưỡng bức chỉ tiến trình do chính script mở
            graceful = False
            proc.kill()
            proc.wait(10)
        stop.update({"exit": proc.returncode, "seconds": round(time.perf_counter() - t, 2), "graceful": graceful})


def probe_audio_devices(exe: Path, data_root: Path) -> int:
    with web_session(exe, data_root) as (port, token, _lines, _stop):
        status, _ = http_req(port, "GET", "/audio/devices", token)
    return status


def dist_data_findings(dist_engine: Path) -> list[str]:
    bad = []
    for p in dist_engine.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(dist_engine)
        parts = rel.parts
        name = p.name.lower()
        if parts[:2] == ("data",) or (parts and parts[0] == "data"):
            bad.append(str(rel))
        elif name.endswith(USER_DATA_SUFFIXES) and name not in ALLOWED_WAV:
            bad.append(str(rel))
        elif name in USER_DATA_NAMES:
            bad.append(str(rel))
    return bad


def smoke_location(label: str, dist_engine: Path, loc_dir: Path, work: Path, root: Path) -> Recorder:
    rec = Recorder(label)
    _rm(loc_dir)
    loc_dir.mkdir(parents=True)
    target = loc_dir / "engine"
    shutil.copytree(dist_engine, target)
    exe = target / "engine.exe"
    _rm(root)
    log(f"[{label}] engine copied to {target}")

    rec.check("data dir initially empty", target.joinpath("data").is_dir() and not any(target.joinpath("data").iterdir()))
    rec.check("calibration wavs present", all((target / "_internal" / "calibration" / n).is_file() for n in ALLOWED_WAV))
    rec.check("ui/dist/index.html next to engine.exe", (target / "ui" / "dist" / "index.html").is_file())

    rc, out, _err, _t = run_cli(exe, root, rec=rec)
    first = out.splitlines()[0] if out.splitlines() else ""
    rec.check("cli without subcommand: exit 2 + ERR_VALIDATION", rc == 2 and '"ERR_VALIDATION"' in first and len(out.splitlines()) == 1, [rc, out[:200]])

    for name in PACK_NAMES:
        rc, out, err, secs = run_cli(exe, root, "import-pack", "--archive_path", str(PACKS / f"{name}-1.0.0.zip"), rec=rec)
        rec.check(f"import-pack {name}: exit 0", rc == 0, [rc, out[:200], err[-200:]])

    def replay(name: str, wav: Path, direction: dict, factor: float, expect_final: int, expect_translated: int) -> None:
        request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": factor},
                   "direction": direction, "log_text": True, "tuning": TUNING}
        req_file = work / f"{label.replace(' ', '_')}_{name}.json"
        req_file.write_text(json.dumps(request), encoding="utf-8")
        rc, out, err, secs = run_cli(exe, root, "replay", "--input", str(req_file), rec=rec)
        summary = {}
        try:
            summary = json.loads(out.splitlines()[0])
        except Exception:  # noqa: BLE001
            pass
        ok = (rc == 0 and summary.get("ended_reason") == "source_ended" and summary.get("final_segment_count") == expect_final
              and summary.get("translated_segment_count") == expect_translated and summary.get("chunks_dropped") == 0)
        rec.check(f"replay {name}: exit 0, counts match, chunks_dropped=0", ok,
                  {"rc": rc, "s": round(secs, 1), "summary": {k: summary.get(k) for k in ("ended_reason", "final_segment_count", "translated_segment_count", "chunks_dropped")}, "stderr": err[-300:]})

    replay("vi_en", splice([VI_WAVS / f"{n}.wav" for n in (0, 1, 2)], work / "vi.wav"), {"source_lang": "vi", "target_lang": "en"}, 1.0, 3, 3)
    replay("en_vi", splice([EN_WAVS / "0.wav"], work / "en.wav"), {"source_lang": "en", "target_lang": "vi"}, 2.0, 2, 2)

    with web_session(exe, root) as (port, token, lines, stop):
        s, body = http_req(port, "GET", "/")
        rec.check("GET / without token: 200 + UI index.html (id=\"root\")", s == 200 and b'id="root"' in body, [s, body[:120].decode(errors="replace")])
        s, _ = http_req(port, "GET", "/settings", token)
        rec.check("GET /settings with token: 200", s == 200, s)
        s, _ = http_req(port, "GET", "/settings")
        rec.check("GET /settings without token: 401", s == 401, s)
        s, _ = http_req(port, "GET", "/machine/hardware", token)
        rec.check("GET /machine/hardware: 200", s == 200, s)
        s, _ = http_req(port, "GET", "/audio/devices", token)
        rec.check("GET /audio/devices: 200", s == 200, s)
        status_line = ws_status(port, "client_id=smoke&last_seq=0&token=bad")
        rec.check("WebSocket with wrong token: 403", " 403" in status_line, status_line)
    rec.stderr_lines.extend(lines)
    rec.check("web stop by CTRL_BREAK_EVENT: graceful, exit 0", stop.get("graceful") and stop.get("exit") == 0, stop)

    if not str(loc_dir).isascii():
        non_ascii_data_root_finding(rec, exe, loc_dir / "smoke_data", work, replay)

    qos = [x for x in rec.stderr_lines if x.startswith(QOS_PREFIX)]
    rec.check("no 'process_qos:' line on engine stderr", not qos, qos)
    return rec


def non_ascii_data_root_finding(rec: Recorder, exe: Path, root: Path, work: Path, _replay) -> None:
    """Ghi nhận (không làm hỏng kiểm khói): data-root có ký tự không ASCII. Phát hiện P-001a: sentencepiece 0.2.2 không mở được đường
    dẫn không ASCII trên Windows nên gói dịch không nạp được (cũng xảy ra khi chạy từ mã nguồn, không riêng bản .exe)."""
    _rm(root)
    for name in PACK_NAMES:
        run_cli(exe, root, "import-pack", "--archive_path", str(PACKS / f"{name}-1.0.0.zip"), rec=rec)
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(work / "vi.wav"), "realtime_factor": 1.0},
               "direction": {"source_lang": "vi", "target_lang": "en"}, "log_text": True, "tuning": TUNING}
    req_file = work / "nonascii_root_vi_en.json"
    req_file.write_text(json.dumps(request), encoding="utf-8")
    rc, out, _err, _t = run_cli(exe, root, "replay", "--input", str(req_file), rec=rec)
    body = out.splitlines()[0] if out.splitlines() else ""
    ok = rc == 0
    rec.findings.append({"name": "replay vi->en with a NON-ASCII --data-root", "ok": ok, "detail": {"rc": rc, "stdout": body[:300]}})
    log(f"[{rec.label}] FINDING non-ASCII --data-root replay vi->en: {'OK' if ok else 'FAILS'} -- rc={rc} {body[:200]}")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--results", type=Path, default=None, help="tệp JSON kết quả (mặc định <out>\\smoke_results.json)")
    args = ap.parse_args(argv)
    dist_engine = args.out / "dist" / "engine"
    if not (dist_engine / "engine.exe").is_file():
        log(f"no engine.exe at {dist_engine}")
        return 2
    for need in (PACKS, VI_WAVS, EN_WAVS):
        if not need.exists():
            log(f"missing test input: {need}")
            return 2
    global BUILD_ROOT
    BUILD_ROOT = args.out
    work = args.out / "run" / "work"
    try:
        _rm(work)
    except build_guard.UnsafeRemoval as e:
        log(f"refusing to delete: {e} (--out must be a build folder made by build_portable.py)")
        return 2
    work.mkdir(parents=True)
    results: dict = {"dist": str(dist_engine), "locations": {}}
    ok_all = True
    dirty = dist_data_findings(dist_engine)
    results["dist_user_data_findings"] = dirty
    log(f"dist user-data findings: {dirty or 'none'}")
    ok_all &= not dirty
    for i, loc in enumerate(LOCATIONS):
        # Dữ liệu (gói, mô hình) luôn ở đường dẫn ASCII để kiểm riêng vị trí của engine.exe; data-root không ASCII là một phát hiện riêng.
        rec = smoke_location(loc, dist_engine, args.out / "run" / loc, work, work / f"ascii_data_{i}")
        results["locations"][loc] = {"checks": rec.checks, "findings": rec.findings, "qos_lines": [x for x in rec.stderr_lines if x.startswith(QOS_PREFIX)],
                                     "stderr_line_count": len(rec.stderr_lines)}
        ok_all &= rec.all_ok
    results["ok"] = ok_all
    out_file = args.results or (args.out / "smoke_results.json")
    out_file.write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
    log(f"smoke {'PASSED' if ok_all else 'FAILED'}; results: {out_file}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
