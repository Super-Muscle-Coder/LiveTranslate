# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: cross_cutting
# last_updated_by: coding-agent@2026-11-27#P013
# last_updated_at: 2026-11-27T16:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: [results/packaging/p010_report.md, results/packaging/p012_report.md, results/packaging/p010_app_oneway_20261127_142802.json]
#
# NOTES:
#   - content: >
#       Kiểm khói app trên bản ĐÃ CÀI ở mức engine HTTP (P-010, dùng lại ở P-012): chạy engine.exe đã cài trên BẢN SAO data_root, LOCALAPPDATA trỏ thư mục mồi.
#       Pha: prepare, oneway, lanes3, brokenasr, brokenpunct. Kết quả JSON ghi results/packaging/<prefix>_app_<pha>_<stamp>.json, không ghi đè;
#       P-013 thêm --prefix (mặc định p010, giữ tên tệp cũ). Chưa chạy lại ở P-013 (phiên này không cài, không mở app).
#       Chưa kiểm bằng mắt (cửa sổ desktop) - việc của chủ dự án (V1-V6).
#     written_at: 2026-11-27
# ===WCA-CHECKPOINT-END===
r"""P-010 app smoke on the INSTALLED build: drives the installed engine.exe (--mode web --no-browser) over HTTP, on COPIES of an installed data_root.

    py -3.11 packaging\p010_app_smoke.py <phase> --app-dir <installed app dir> --work <work dir> [--prefix p010]
phases: prepare (copy data, assess)  oneway  lanes3  brokenasr  brokenpunct
Never touches the real %LOCALAPPDATA%\LiveTranslate (LOCALAPPDATA is pointed at a decoy). Reuses the Kernel helper of engine/tests/spikes/e030_measure.py
for RAM. Result JSON goes to results/packaging/<prefix>_app_<phase>_<stamp>.json (never overwritten).
--prefix (default p010, which keeps the old file names) names the session that owns the result files, e.g. --prefix p014 gives p014_app_oneway_<stamp>.json.
"""
from __future__ import annotations

import argparse
import http.client
import importlib.util
import json
import os
import re
import subprocess
import threading
import time
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RESULTS = REPO / "results" / "packaging"
DATASETS = Path(os.environ.get("LT_DATASETS_DIR", r"E:\LiveTranslateData\datasets"))
DE_WAV = Path(r"E:\LiveTranslate_models\de_s021b_nemo-fast-conformer-transducer-be-de-en-\sherpa-onnx-nemo-fast-conformer-transducer-be-de-en-es-fr-hr-it-pl-ru-uk-20k-int8\test_wavs\de-german.wav")  # model's own sample, not the v5chk check set
LISTENING = re.compile(r"^listening: http://127\.0\.0\.1:(\d+)/#api=http%3A%2F%2F127\.0\.0\.1%3A\1&token=([A-Za-z0-9_-]+)$")
LANES_3 = [{"source_lang": "vi", "target_langs": ["en"]}, {"source_lang": "en", "target_langs": ["vi"]}, {"source_lang": "de", "target_langs": ["en"]}]
LANE_VI = [{"source_lang": "vi", "target_langs": ["en"]}]
STAMP = time.strftime("%Y%m%d_%H%M%S")

_spec = importlib.util.spec_from_file_location("e030_measure", REPO / "engine" / "tests" / "spikes" / "e030_measure.py")
e030 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e030)
Kernel = e030.Kernel


def clip(lang: str, index: int = 0) -> Path:
    return sorted((DATASETS / f"v5dev-{lang}-longform-v3" / "audio").glob("*.wav"))[index]


def build_wav(out: Path, parts: list[tuple[Path, float | None]]) -> float:
    """Concatenate 16 kHz mono s16 clips; (path, seconds) takes at most that many seconds from the start."""
    frames = []
    for path, seconds in parts:
        with wave.open(str(path)) as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 16000), path
            n = w.getnframes() if seconds is None else min(w.getnframes(), int(seconds * 16000))
            frames.append(w.readframes(n))
        frames.append(bytes(16000 * 2))  # 1 s silence between clips
    data = b"".join(frames)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes(data)
    return len(data) / 2 / 16000


class Engine:
    def __init__(self, exe: Path, data_root: Path, decoy: Path):
        env = dict(os.environ, LOCALAPPDATA=str(decoy))
        env.pop("PYTHONPATH", None)
        self.proc = subprocess.Popen([str(exe), "--mode", "web", "--no-browser", "--data-root", str(data_root)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, encoding="utf-8", env=env)
        self.stderr: list[str] = []
        match = None
        while match is None:
            line = self.proc.stderr.readline()
            assert line, f"engine exited early: {self.stderr!r}"
            self.stderr.append(line.rstrip())
            match = LISTENING.match(line.strip())
        self.port, self.token = int(match.group(1)), match.group(2)
        threading.Thread(target=lambda: [self.stderr.append(x.rstrip()) for x in self.proc.stderr], daemon=True).start()
        threading.Thread(target=lambda: [None for _ in self.proc.stdout], daemon=True).start()

    def call(self, method: str, path: str, body=None, timeout: float = 60):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            conn.putheader("Host", f"127.0.0.1:{self.port}")
            conn.putheader("X-LT-Token", self.token)
            data = json.dumps(body).encode() if body is not None else None
            if data is not None:
                conn.putheader("Content-Type", "application/json")
                conn.putheader("Content-Length", str(len(data)))
            conn.endheaders(data)
            response = conn.getresponse()
            return response.status, json.loads(response.read() or b"null")
        finally:
            conn.close()

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=20)


def events_of(log_path: str) -> list[dict]:
    return [json.loads(line) for line in Path(log_path).read_text(encoding="utf-8").splitlines() if line.strip()]


def session(engine: Engine, wav: Path, lanes: list, sample_ram: bool, switches: list | None = None) -> dict:
    request = {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0}, "lanes": lanes, "log_text": True}
    began = time.monotonic()
    status, started = engine.call("POST", "/session/start", request, timeout=300)
    out: dict = {"start_status": status, "started": started, "samples": [], "switches": []}
    if status != 200:
        return out
    began = time.monotonic()  # audio starts when /session/start returns
    pending = sorted(switches or [])
    while True:
        if pending and time.monotonic() - began >= pending[0][0]:
            at, lane_id = pending.pop(0)
            code, body = engine.call("POST", "/session/lane", {"session_id": started["session_id"], "lane_id": lane_id})
            out["switches"].append({"at_s": round(time.monotonic() - began, 1), "lane_id": lane_id, "status": code, "body": body})
        status, current = engine.call("GET", "/session/current")
        if not current["active"]:
            break
        if sample_ram:
            ws = pv = 0
            pids = Kernel.tree(engine.proc.pid)
            for pid in pids:
                mem = Kernel.memory(pid)
                if mem:
                    ws, pv = ws + mem[0], pv + mem[1]
            out["samples"].append({"t_s": round(time.monotonic() - began, 1), "working_set_mb": round(ws / 2**20, 1), "commit_mb": round(pv / 2**20, 1), "processes": len(pids)})
        time.sleep(1.0)
    out["stop_status"], out["summary"] = engine.call("POST", "/session/stop", {"session_id": started["session_id"]})
    return out


def digest(result: dict) -> dict:
    log_path = (result.get("started") or {}).get("log_path")
    if not log_path or not Path(log_path).is_file():
        return {}
    events = events_of(log_path)
    kinds: dict[str, int] = {}
    for e in events:
        kinds[e["event"]] = kinds.get(e["event"], 0) + 1
    ws = [s["working_set_mb"] for s in result["samples"]]
    pv = [s["commit_mb"] for s in result["samples"]]
    return {"event_counts": kinds, "pack_loaded": [e.get("detail") for e in events if e["event"] == "pack_loaded"],
            "pack_load_failed": [e for e in events if e["event"] == "pack_load_failed"],
            "working_set_peak_mb": max(ws) if ws else None, "commit_peak_mb": max(pv) if pv else None,
            "sentence_committed_samples": [e for e in events if e["event"] == "sentence_committed"][:3],
            "lane_switched": [e for e in events if e["event"] == "lane_switched"], "final_texts": [(e.get("segment_id"), e.get("detail"), (e.get("text") or "")[:140]) for e in events if e["event"] in ("final_emitted", "translate_done")]}


DEFAULT_PREFIX = "p010"
PREFIX_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")


def prefix_arg(value: str) -> str:
    if not PREFIX_RE.match(value):
        raise argparse.ArgumentTypeError(f"invalid prefix {value!r}: letters, digits, _ and - only")
    return value


def result_path(prefix: str, name: str, stamp: str = STAMP) -> Path:
    return RESULTS / f"{prefix}_app_{name}_{stamp}.json"


def save(name: str, payload: dict, prefix: str = DEFAULT_PREFIX) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = result_path(prefix, name)
    assert not path.exists()
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    return path


def robocopy(src: Path, dst: Path) -> None:
    assert not dst.exists(), dst
    subprocess.run(["robocopy", str(src), str(dst), "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP"], check=False)  # exit < 8 is success
    assert dst.is_dir()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phase", choices=["prepare", "oneway", "lanes3", "brokenasr", "brokenpunct"])
    ap.add_argument("--app-dir", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--source-data", type=Path)
    ap.add_argument("--prefix", type=prefix_arg, default=DEFAULT_PREFIX, help="result file prefix (default p010)")
    args = ap.parse_args()
    exe, work = args.app_dir / "engine.exe", args.work
    decoy = work / "decoy_localappdata"
    decoy.mkdir(parents=True, exist_ok=True)
    result: dict = {"phase": args.phase, "engine_exe": str(exe)}
    if args.phase == "prepare":
        robocopy(args.source_data, work / "data_a")
        engine = Engine(exe, work / "data_a", decoy)
        try:
            began = time.monotonic()
            status, profile = engine.call("POST", "/machine/assess", {"force_recalibration": False}, timeout=900)
            result |= {"assess_status": status, "assess_seconds": round(time.monotonic() - began, 1), "profile": profile}
        finally:
            engine.stop()
        robocopy(work / "data_a", work / "data_b_asr")
        robocopy(work / "data_a", work / "data_c_punct")
        # break copies only (never data_a): same-size garbage over the model file so a size check alone would not notice
        for root, pack, name in ((work / "data_b_asr", "asr-vi-zipformer", "encoder.onnx"), (work / "data_c_punct", "punct-horizon-small", "model.onnx")):
            target = root / "packs" / pack / name
            if not target.is_file():
                names = sorted(p.name for p in (root / "packs" / pack).iterdir())
                result.setdefault("break_notes", []).append(f"{pack}/{name} missing; files: {names}")
                continue
            size = target.stat().st_size
            target.write_bytes(os.urandom(size))
            result.setdefault("broken", []).append({"file": str(target), "bytes": size})
        print(json.dumps(result, ensure_ascii=False)[:2000])
        print(save("prepare", result, args.prefix))
        return 0
    if args.phase in ("oneway", "brokenpunct"):
        wav, lanes, root = work / "vi.wav", LANE_VI, work / ("data_a" if args.phase == "oneway" else "data_c_punct")
        build_wav(wav, [(clip("vi"), 45)])
    elif args.phase == "lanes3":
        wav, lanes, root = work / "mix3.wav", LANES_3, work / "data_a"
        build_wav(wav, [(clip("vi"), 60), (clip("en"), 60), (DE_WAV, None), (DE_WAV, None), (DE_WAV, None)])
    else:  # brokenasr: ask for the vi lane, whose ASR pack is the broken one
        wav, lanes, root = work / "vi.wav", LANE_VI, work / "data_b_asr"
        build_wav(wav, [(clip("vi"), 45)])
    engine = Engine(exe, root, decoy)
    try:
        status, profile = engine.call("POST", "/machine/assess", {"force_recalibration": False}, timeout=900)
        result |= {"assess_status": status, "tier": profile.get("tier") if isinstance(profile, dict) else profile}
        result |= session(engine, wav, lanes, sample_ram=args.phase == "lanes3", switches=[(61.5, 2), (122.5, 3)] if args.phase == "lanes3" else None)
    finally:
        engine.stop()
    result["digest"] = digest(result)
    result["engine_stderr_tail"] = engine.stderr[-15:]
    print(json.dumps({k: v for k, v in result.items() if k not in ("samples",)}, ensure_ascii=False)[:3500])
    print(save(args.phase, result, args.prefix))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
