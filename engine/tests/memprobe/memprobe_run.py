# ===WCA-CHECKPOINT-START===
# workflow: tests.memprobe
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-31#E009g
# last_updated_at: 2026-10-31T21:00:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS:
#   - problem: >
#       Âm thanh 60 s của mỗi chiều là các tệp test_wavs thật của nhà phát hành, lặp lại cách nhau 1 s lặng (không tổng hợp âm thanh mới).
#     status: open
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Bộ đo bộ nhớ engine (E-009g Việc 1). Chạy:  engine\.venv\Scripts\python engine\tests\memprobe\memprobe_run.py --work-dir D --packs-dir P --models-dir M
#       --label L --runs 3 [--cache-max 1]. Khởi `--mode web` như tiến trình con (LOCALAPPDATA trỏ vào thư mục mồi: không chạm data_root thật), lấy mẫu
#       mỗi giây cả cây tiến trình, chụp mốc m0..m7 (kèm duyệt vùng nhớ), ghi JSONL (chỉ số, không chữ, không âm thanh). Chỉ kết thúc tiến trình do chính nó
#       mở (Ctrl+Break rồi, nếu cần, các pid đã ghi nhận của cây con). --cache-max dựng bản sao mã engine (không .venv, không tests) trong work-dir với
#       model_cache_max đổi; mã trong kho không bị sửa.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import memprobe_win as win  # noqa: E402

ENGINE_DIR = HERE.parents[1]
PACKS = ("vad-silero", "asr-vi-zipformer", "asr-en-parakeet", "mt-envit5")
VI_WAVS = "zipformer_vi_int8_2025_04_20/sherpa-onnx-zipformer-vi-int8-2025-04-20/test_wavs"
EN_WAVS = "parakeet_tdt_0.6b_v2_int8/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/test_wavs"
LISTENING = re.compile(r"^listening: http://127\.0\.0\.1:(\d+)/#api=\S+&token=([A-Za-z0-9_-]+)$")
SAMPLE_INTERVAL_S = 1.0
AUDIO_SECONDS = 62
GAP_SECONDS = 1.0
MID_SESSION_S = 45
LOAD_TIMEOUT_S = 120
SESSION_END_TIMEOUT_S = 150
REST_S = 30
ASSESS_TIMEOUT_S = 400
START_TIMEOUT_S = 90
STOP_TIMEOUT_S = 30
CHILD_EXIT_GRACE_S = 8
SETTLE_S = 3
MIN_SCAN_PRIVATE = 50 * 1024 * 1024
DIRECTIONS = {"vi_en": {"source_lang": "vi", "target_lang": "en"}, "en_vi": {"source_lang": "en", "target_lang": "vi"}}


def build_wav(sources: list[Path], out: Path) -> Path:
    with wave.open(str(sources[0])) as first:
        rate, channels, width = first.getframerate(), first.getnchannels(), first.getsampwidth()
    gap = bytes(int(rate * GAP_SECONDS) * channels * width)
    frames = bytearray(gap)
    while len(frames) / (rate * channels * width) < AUDIO_SECONDS:
        for source in sources:
            with wave.open(str(source)) as w:
                assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (rate, channels, width)
                frames += w.readframes(w.getnframes()) + gap
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return out


class Engine:
    """`--mode web` ở tiến trình con. Sở hữu duy nhất các pid mà nó có thể kết thúc."""

    def __init__(self, main_py: Path, data_root: Path, decoy: Path, python: str = sys.executable, extra_env: dict | None = None) -> None:
        env = dict(os.environ, LOCALAPPDATA=str(decoy), **(extra_env or {}))
        env.pop("PYTHONPATH", None)
        self.proc = subprocess.Popen(
            [python, str(main_py), "--mode", "web", "--no-browser", "--data-root", str(data_root)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if win.IS_WINDOWS else 0,
        )
        self.owned_pids = {self.proc.pid}
        self.stderr_tail: list[str] = []
        match = None
        deadline = time.monotonic() + START_TIMEOUT_S
        while match is None and time.monotonic() < deadline:
            line = self.proc.stderr.readline()
            if not line:
                raise RuntimeError(f"engine exited early: {self.stderr_tail[-5:]}")
            self.stderr_tail.append(line.rstrip("\n"))
            match = LISTENING.match(line.strip())
        if match is None:
            self.stop()
            raise RuntimeError("engine never printed the listening line")
        self.port, self.token = int(match.group(1)), match.group(2)
        threading.Thread(target=self._drain, args=(self.proc.stderr,), daemon=True).start()
        threading.Thread(target=self._drain, args=(self.proc.stdout,), daemon=True).start()

    def _drain(self, stream) -> None:
        for line in stream:
            self.stderr_tail = (self.stderr_tail + [line.rstrip("\n")])[-20:]

    def tree_pids(self) -> list[int]:
        pids = [self.proc.pid, *win.descendants(self.proc.pid)]
        self.owned_pids.update(pids)
        return pids

    def request(self, method: str, path: str, body: dict | None = None, timeout: float = 60) -> tuple[int, object]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            payload = None if body is None else json.dumps(body).encode("utf-8")
            headers = {"X-LT-Token": self.token, "Host": f"127.0.0.1:{self.port}"}
            if payload is not None:
                headers["Content-Type"] = "application/json"
            conn.request(method, path, body=payload, headers=headers)
            response = conn.getresponse()
            raw = response.read()
            return response.status, (json.loads(raw) if raw else None)
        finally:
            conn.close()

    def stop(self) -> int | None:
        """Ctrl+Break tới nhóm tiến trình riêng của nó; quá hạn thì kết thúc đúng các pid đã ghi nhận (không theo tên)."""
        code = None
        if self.proc.poll() is None:
            try:
                self.proc.send_signal(signal.CTRL_BREAK_EVENT if win.IS_WINDOWS else signal.SIGINT)
                code = self.proc.wait(STOP_TIMEOUT_S)
            except Exception:
                pass
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(10)
        deadline = time.monotonic() + CHILD_EXIT_GRACE_S
        leftovers = {pid for pid in self.owned_pids - {self.proc.pid} if win.process_counters(pid) is not None}
        while leftovers and time.monotonic() < deadline:  # con của ta tự thoát theo cha; chỉ pid đã ghi nhận lúc cha còn sống mới bị kết thúc
            time.sleep(0.25)
            leftovers = {pid for pid in leftovers if win.process_counters(pid) is not None}
        for pid in leftovers:
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
        for stream in (self.proc.stdout, self.proc.stderr):
            try:
                stream.close()
            except Exception:
                pass
        return code if code is not None else self.proc.returncode


class Recorder:
    def __init__(self, out_path: Path, label: str, run: int, engine: Engine, env_info: dict) -> None:
        self.out = out_path.open("a", encoding="utf-8")
        self.label, self.run, self.engine = label, run, engine
        self.lock = threading.Lock()
        self.stop_flag = threading.Event()
        self.t0 = time.monotonic()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.write({"kind": "run_start", "env": env_info})
        self.thread.start()

    def write(self, row: dict) -> None:
        row = {"label_set": self.label, "run": self.run, "t": round(time.monotonic() - self.t0, 3), **row}
        with self.lock:
            self.out.write(json.dumps(row, ensure_ascii=True) + "\n")
            self.out.flush()

    def tree(self) -> dict:
        procs = {}
        threads = win.thread_counts()
        for pid in self.engine.tree_pids():
            counters = win.process_counters(pid)
            if counters:
                procs[str(pid)] = {**counters, "threads": threads.get(pid)}
        total = {k: sum(p[k] for p in procs.values()) for k in ("private", "working_set", "commit", "peak_working_set", "peak_commit")}
        return {"tree": total, "procs": procs}

    def _loop(self) -> None:
        while not self.stop_flag.wait(SAMPLE_INTERVAL_S):
            snap = self.tree()
            self.write({"kind": "sample", "tree": {k: snap["tree"][k] for k in ("private", "working_set", "commit")}})

    def milestone(self, name: str, scan: bool = True) -> dict:
        time.sleep(SETTLE_S)
        snap = self.tree()
        row = {"kind": "milestone", "label": name, "system": win.system_memory(), **snap}
        if scan:
            row["regions"] = {pid: win.scan_regions(int(pid)) for pid, c in snap["procs"].items() if c["private"] >= MIN_SCAN_PRIVATE}
        self.write(row)
        print(f"  [{self.label}#{self.run}] {name}: private {snap['tree']['private'] >> 20} MB, ws {snap['tree']['working_set'] >> 20} MB, commit {snap['tree']['commit'] >> 20} MB", flush=True)
        return row

    def close(self) -> None:
        self.stop_flag.set()
        self.thread.join(5)
        self.out.close()


def wait_log_event(log_path: str, needle: str, timeout_s: float) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            text = Path(log_path).read_text(encoding="utf-8")
            if any('"pack_loaded"' in line and needle in line for line in text.splitlines()):
                return True
        except OSError:
            pass
        time.sleep(0.25)
    return False


def start_session(engine: Engine, wav: Path, direction: dict) -> dict:
    source = {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0}
    status, started = engine.request("POST", "/session/start", {"source": source, "direction": direction, "log_text": False})
    if status != 200:
        raise RuntimeError(f"start_session -> {status} {started}")
    return started


def wait_session_end(engine: Engine, started: dict) -> None:
    deadline = time.monotonic() + SESSION_END_TIMEOUT_S
    while engine.request("GET", "/session/current")[1]["active"]:
        if time.monotonic() > deadline:
            raise RuntimeError("session did not end")
        time.sleep(0.5)
    engine.request("POST", "/session/stop", {"session_id": started["session_id"]})


def run_phase(rec: Recorder, engine: Engine, wav: Path, direction: dict, labels: tuple[str, ...], asr_pack: str, mt_pack: str | None) -> None:
    began = time.monotonic()
    started = start_session(engine, wav, direction)
    log_path = started["log_path"]
    wait_log_event(log_path, asr_pack, LOAD_TIMEOUT_S)
    rec.milestone(labels[0])
    if mt_pack:
        wait_log_event(log_path, mt_pack, LOAD_TIMEOUT_S)
        rec.milestone(labels[1])
    time.sleep(max(0.0, MID_SESSION_S - (time.monotonic() - began)))
    rec.milestone(labels[2])
    wait_session_end(engine, started)


def one_run(args, run: int, main_py: Path, python: str, data_root: Path, decoy: Path, wavs: dict[str, Path], env_info: dict) -> None:
    engine = Engine(main_py, data_root, decoy, python, extra_env=dict(item.split("=", 1) for item in args.env))
    rec = Recorder(Path(args.out), args.label, run, engine, env_info)
    try:
        time.sleep(1.0)
        rec.milestone("m0_listening")
        status, profile = engine.request("POST", "/machine/assess", {"force_recalibration": False}, timeout=ASSESS_TIMEOUT_S)  # nạp hồ sơ đã lưu (0 s)
        rec.write({"kind": "note", "assess_reuse_status": status, "tier": profile.get("tier") if isinstance(profile, dict) else None,
                   "tuning": profile.get("tuning") if isinstance(profile, dict) else None})
        run_phase(rec, engine, wavs["vi"], DIRECTIONS["vi_en"], ("m1_asr_vi_loaded", "m2_mt_loaded", "m3_mid_vi_en"), "asr-vi-zipformer", "mt-envit5")
        run_phase(rec, engine, wavs["en"], DIRECTIONS["en_vi"], ("m4_asr_en_loaded", "", "m5_mid_en_vi"), "asr-en-parakeet", None)
        time.sleep(REST_S)
        rec.milestone("m6_idle_after_sessions")
        if not args.no_assess:
            status, _ = engine.request("POST", "/machine/assess", {"force_recalibration": True}, timeout=ASSESS_TIMEOUT_S)
            rec.write({"kind": "note", "assess_status": status})
            rec.milestone("m7_after_assess")
        rec.write({"kind": "peaks", **rec.tree()["tree"]})
    finally:
        rec.close()
        code = engine.stop()
        print(f"  engine exit code {code}", flush=True)


def prepare_data_root(work: Path, packs_dir: Path, main_py: Path, python: str, decoy: Path) -> Path:
    data_root = work / "data_root"
    marker = work / "data_root.ready"
    if marker.exists():
        return data_root
    for pack in PACKS:
        archive = packs_dir / f"{pack}-1.0.0.zip"
        result = subprocess.run([python, str(main_py), "--mode", "cli", "--data-root", str(data_root), "import-pack", "--archive_path", str(archive)],
                                capture_output=True, text=True, encoding="utf-8", env=dict(os.environ, LOCALAPPDATA=str(decoy)))
        if result.returncode != 0:
            raise RuntimeError(f"import-pack {pack}: {result.stdout[-500:]} {result.stderr[-500:]}")
    engine = Engine(main_py, data_root, decoy, python)
    try:
        status, _ = engine.request("POST", "/machine/assess", {"force_recalibration": False}, timeout=ASSESS_TIMEOUT_S)
        if status != 200:
            raise RuntimeError(f"prepare assess -> {status}")
    finally:
        engine.stop()
    marker.write_text("ok", encoding="utf-8")
    return data_root


def pin_profile(work: Path, data_root: Path, args) -> None:
    """Ghi lại hồ sơ máy cố định trước mỗi lượt (m7 hiệu chuẩn lại và sẽ ghi đè), để mọi lượt cùng tier/số luồng. Khung lấy từ hồ sơ đo thật của prep."""
    template = work / "profile_template.json"
    live = data_root / "machine_profile.json"
    if not template.exists():
        shutil.copyfile(live, template)
    profile = json.loads(template.read_text(encoding="utf-8"))
    profile["tier"] = args.tier
    profile["tuning"] = {"asr_threads": args.asr_threads, "mt_threads": args.mt_threads, "partials_enabled": bool(args.partials),
                         "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
    live.write_text(json.dumps(profile, indent=2), encoding="utf-8")


def engine_copy(work: Path, name: str, cache_max: int | None) -> Path:
    target = work / name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(ENGINE_DIR, target / "engine", ignore=shutil.ignore_patterns(".venv", "tests", "__pycache__", ".pytest_cache"))
    if cache_max is not None:
        for rel in ("workflows/recognize_speech/configs.toml", "workflows/translate_text/configs.toml"):
            path = target / "engine" / rel
            path.write_text(re.sub(r"(?m)^model_cache_max = \d+", f"model_cache_max = {cache_max}", path.read_text(encoding="utf-8")), encoding="utf-8")
    return target / "engine" / "main.py"


def env_info(models_dir: Path, args) -> dict:
    import importlib.metadata as md

    versions = {}
    for dist in ("sherpa-onnx", "onnxruntime", "ctranslate2", "numpy", "fastapi", "uvicorn"):
        try:
            versions[dist] = md.version(dist)
        except md.PackageNotFoundError:
            versions[dist] = None
    cpu = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"], capture_output=True, text=True).stdout.strip()
    return {"python": sys.version.split()[0], "libs": versions, "cpu": cpu, "cpu_logical": os.cpu_count(), "system": win.system_memory(),
            "label": args.label, "cache_max": args.cache_max, "no_assess": args.no_assess, "note": args.note,
            "env": args.env, "pinned_profile": {"tier": args.tier, "asr_threads": args.asr_threads, "mt_threads": args.mt_threads, "partials": args.partials}}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--work-dir", required=True)
    parser.add_argument("--packs-dir", required=True)
    parser.add_argument("--models-dir", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--cache-max", type=int, default=None)
    parser.add_argument("--no-assess", action="store_true")
    parser.add_argument("--note", default="")
    parser.add_argument("--env", action="append", default=[], help="KEY=VALUE đặt cho tiến trình engine (biến môi trường của thư viện)")
    parser.add_argument("--tier", default="recommended")
    parser.add_argument("--asr-threads", type=int, default=1)
    parser.add_argument("--mt-threads", type=int, default=2)
    parser.add_argument("--partials", type=int, default=1)
    args = parser.parse_args(argv)
    work, models = Path(args.work_dir), Path(args.models_dir)
    work.mkdir(parents=True, exist_ok=True)
    decoy = work / "decoy_localappdata"
    decoy.mkdir(exist_ok=True)
    main_py = engine_copy(work, "engine_copy", args.cache_max) if args.cache_max is not None else ENGINE_DIR / "main.py"
    data_root = prepare_data_root(work, Path(args.packs_dir), ENGINE_DIR / "main.py", sys.executable, decoy)
    wavs = {
        "vi": build_wav([models / VI_WAVS / f"{n}.wav" for n in (0, 1, 2)], work / "wav" / "vi.wav"),
        "en": build_wav([models / EN_WAVS / "0.wav"], work / "wav" / "en.wav"),
    }
    info = env_info(models, args)
    for run in range(1, args.runs + 1):
        print(f"run {run}/{args.runs} ({args.label})", flush=True)
        pin_profile(work, data_root, args)
        one_run(args, run, main_py, sys.executable, data_root, decoy, wavs, info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
