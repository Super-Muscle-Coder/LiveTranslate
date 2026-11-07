# ===WCA-CHECKPOINT-START===
# workflow: tests.g1
# clause: clause_b_engine
# component: adapters
# last_updated_by: coding-agent@2026-11-06#E014bG1
# last_updated_at: 2026-11-06T16:00:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Harness do cua Cong G1 (KHONG phai test; ten khong bat dau bang test_). Dieu khien dung duong san pham: tien trinh engine rieng
#       `main.py --mode web --no-browser` (cong ngau nhien, token phien), nguon `file` realtime_factor 1, phien hai lan (vi=1, en=2) qua
#       POST /session/start, POST /session/lane, POST /session/stop, GET /session/current, WS /ws/subtitles, GET /subtitles/transcript.
#       Bo nho lay mau theo PID cua tien trinh engine (khong phai harness). Chu nhan dang/ban dich chi nam trong bo nho harness
#       (cau ky vong de doi chieu), khong ghi dia (quy uoc 6); jsonl chi co dem, thoi gian, bam. Dung lai ham thuan cua engine/tests/spikes
#       (spike_env) va engine/tests/web/ws_support, chi doc. Thu muc lam viec: engine/tests/g1/_g1_work (xoa khi xong, nhung giu data_root de nhap goi 1 lan).
#       Lenh doi lan co lich theo dong ho tuong so voi session_ready (uoc luong goc audio; sai so ghi trong bao cao).
#     written_at: 2026-11-06
# ===WCA-CHECKPOINT-END===
"""Cong G1: hai lan qua HTTP/WebSocket, goi that. Dung: engine\\.venv\\Scripts\\python engine\\tests\\g1\\g1_lanes_http.py run --config full|sim4"""
from __future__ import annotations

import argparse
import ctypes
import difflib
import http.client
import json
import os
import re
import signal
import statistics
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

G1_DIR = Path(__file__).resolve().parent
ENGINE_DIR = G1_DIR.parents[1]
REPO_DIR = ENGINE_DIR.parent
sys.path.insert(0, str(ENGINE_DIR))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "spikes"))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "web"))
sys.path.insert(0, str(ENGINE_DIR / "tests" / "publish_subtitles"))

import spike_env as se  # noqa: E402  (chi dung ham thuan; khong goi ham ghi vao thu muc spikes)
from ws_support import IDLE, WsClient  # noqa: E402

WORK = G1_DIR / "_g1_work"
DATA_ROOT = WORK / "data_root"
AUDIO_DIR = WORK / "audio"
DECOY = WORK / "decoy"
OUT_JSONL = REPO_DIR / "results" / "engine" / "g1.jsonl"
MAIN_PY = ENGINE_DIR / "main.py"
LISTENING = re.compile(r"^listening: http://127\.0\.0\.1:(\d+)/#api=http%3A%2F%2F127\.0\.0\.1%3A\1&token=([A-Za-z0-9_-]+)$")
IS_WINDOWS = sys.platform == "win32"
MONO = time.monotonic

LANES = [{"source_lang": "vi", "target_langs": ["en"]}, {"source_lang": "en", "target_langs": ["vi"]}]
LANE_OF = {"vi": 1, "en": 2}
LEAD_MS, TAIL_MS, GAP_MS = 10000, 4000, 1000     # lang dau 10 s: lan 2 nap xong truoc lenh doi dau tien
SWITCHES = 66                                     # 22 moi nhom (>= 20), tong >= 50
# (truoc, sau) = im lang tu cuoi cau truoc toi lenh, tu lenh toi dau cau sau (tong = GAP_MS). nhom = min(truoc, sau)
PATTERNS = [("A", 500, 500), ("B", 200, 800), ("B", 800, 200), ("C", 50, 950), ("C", 950, 50), ("A", 500, 500)]
GROUP_NAME = {"A": ">=300", "B": "100-300", "C": "0-100"}
SLACK_MS = 600
RATIO_OK, RATIO_FOUND = 0.9, 0.5
MEM_INTERVAL_S = 5.0
SESSION_TIMEOUT_S = 1200
STOP_REPEATS = 5
ENGINE_STOP_FLUSH_MS = 60000                      # gia tri hop dong/Config (ui gia dinh); khong doi


def log(msg: str) -> None:
    print(f"[g1 {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def pct(values: list[float], q: float) -> float | None:
    """Percentile noi suy tuyen tinh (numpy 'linear')."""
    if not values:
        return None
    ordered = sorted(values)
    pos = (len(ordered) - 1) * q / 100
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def stats(values: list[float]) -> dict:
    r = lambda v: None if v is None else round(v, 2)  # noqa: E731
    return {"n": len(values), "min": r(min(values)) if values else None, "p50": r(pct(values, 50)), "p95": r(pct(values, 95)), "max": r(max(values)) if values else None}


# ------------------------------------------------------------------ bo nho theo PID

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.OpenProcess.restype = wintypes.HANDLE
_k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_k32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
_k32.CloseHandle.argtypes = [wintypes.HANDLE]


def process_memory_mb(pid: int) -> dict | None:
    handle = _k32.OpenProcess(0x0400 | 0x0010, False, pid)
    if not handle:
        return None
    try:
        c = se._Counters()
        c.cb = ctypes.sizeof(c)
        if not se._psapi.GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb):
            return None
        mb = 1024 * 1024
        return {"private": round(c.PrivateUsage / mb, 1), "working_set": round(c.WorkingSetSize / mb, 1), "commit": round(c.PagefileUsage / mb, 1),
                "peak_working_set": round(c.PeakWorkingSetSize / mb, 1), "peak_commit": round(c.PeakPagefileUsage / mb, 1)}
    finally:
        _k32.CloseHandle(handle)


def pin_to_four_logical(pid: int) -> None:
    handle = _k32.OpenProcess(0x0200 | 0x0400, False, pid)
    if not handle or not _k32.SetProcessAffinityMask(handle, (1 << se.SIMULATED_LOGICAL) - 1):
        raise RuntimeError(f"SetProcessAffinityMask failed ({ctypes.get_last_error()})")
    _k32.CloseHandle(handle)


# ------------------------------------------------------------------ tien trinh engine

class Engine:
    def __init__(self, simulate_4: bool) -> None:
        DECOY.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ, LOCALAPPDATA=str(DECOY), PYTHONUTF8="1")
        env.pop("PYTHONPATH", None)
        self.proc = subprocess.Popen(
            [sys.executable, str(MAIN_PY), "--mode", "web", "--no-browser", "--data-root", str(DATA_ROOT)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if IS_WINDOWS else 0,
        )
        self.launcher_pid = self.proc.pid
        self.pid = self._real_pid(self.launcher_pid)
        if simulate_4:
            pin_to_four_logical(self.pid)
        self.stderr_lines: list[str] = []
        match = None
        while match is None:
            line = self.proc.stderr.readline()
            if not line:
                raise RuntimeError(f"engine exited early: {self.stderr_lines[-5:]!r}")
            self.stderr_lines.append(line.rstrip("\n"))
            match = LISTENING.match(line.strip())
        self.port, self.token = int(match.group(1)), match.group(2)
        threading.Thread(target=self._drain, daemon=True).start()
        self.phase = "start"
        self.mem_samples: list[dict] = []
        self._mem_stop = threading.Event()
        self._mem_thread = threading.Thread(target=self._mem_loop, daemon=True)
        self._mem_thread.start()

    @staticmethod
    def _real_pid(launcher: int) -> int:
        """python.exe cua venv la bo khoi chay: tien trinh engine that la con cua no (neu co)."""
        for _ in range(40):
            out = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-CimInstance Win32_Process -Filter 'ParentProcessId={launcher}' | Select-Object -First 1).ProcessId"],
                                 capture_output=True, text=True, timeout=30).stdout.strip()
            if out.isdigit():
                return int(out)
            time.sleep(0.25)
        return launcher

    def _drain(self) -> None:
        for line in self.proc.stderr:
            self.stderr_lines.append(line.rstrip("\n"))

    def _mem_loop(self) -> None:
        while not self._mem_stop.is_set():
            m = process_memory_mb(self.pid)
            if m is not None:
                self.mem_samples.append({"t": round(MONO(), 2), "phase": self.phase, **m})
            self._mem_stop.wait(MEM_INTERVAL_S)

    def request(self, method: str, path: str, body=None, timeout: float = 60.0) -> tuple[int, dict | None, float]:
        """(status, json|None, thoi gian client ms, dong ho don dieu)."""
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            t0 = MONO()
            conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            conn.putheader("Host", f"127.0.0.1:{self.port}")
            conn.putheader("X-LT-Token", self.token)
            data = None
            if body is not None:
                data = json.dumps(body).encode("utf-8")
                conn.putheader("Content-Type", "application/json")
                conn.putheader("Content-Length", str(len(data)))
            conn.endheaders(data)
            response = conn.getresponse()
            raw = response.read()
            elapsed = (MONO() - t0) * 1000
            return response.status, (json.loads(raw) if raw else None), elapsed
        finally:
            conn.close()

    def last_memory(self) -> dict | None:
        return process_memory_mb(self.pid)

    def stop(self) -> int:
        self._mem_stop.set()
        if self.proc.poll() is None:
            self.proc.send_signal(signal.CTRL_BREAK_EVENT if IS_WINDOWS else signal.SIGINT)
            try:
                self.proc.wait(timeout=90)
            except subprocess.TimeoutExpired:
                self.proc.kill()      # chi tien trinh do chinh harness khoi dong (khong taskkill /IM)
                self.proc.wait(timeout=30)
        return self.proc.returncode


def import_packs_once() -> None:
    mark = DATA_ROOT / ".g1_packs_imported"
    if mark.is_file():
        return
    packs, _ = se.models_dirs()
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONUTF8="1")
    env.pop("PYTHONPATH", None)
    for pack in se.PACKS:
        archive = packs / f"{pack}-1.0.0.zip"
        result = subprocess.run([sys.executable, str(MAIN_PY), "--mode", "cli", "--data-root", str(DATA_ROOT), "import-pack", "--archive_path", str(archive)],
                                capture_output=True, text=True, encoding="utf-8", env=env, timeout=900)
        if result.returncode != 0:
            raise RuntimeError(f"import-pack {pack} failed: {result.stdout[-300:]} {result.stderr[-300:]}")
        log(f"imported {pack}")
    mark.write_text("ok", encoding="utf-8")


# ------------------------------------------------------------------ am thanh

class Turn:
    def __init__(self, lang: str, key: str, start_ms: int, end_ms: int) -> None:
        self.lang, self.key, self.start_ms, self.end_ms = lang, key, start_ms, end_ms


def build_audio(name: str, turn_files: list[tuple[str, str]], gap_ms: int) -> tuple[Path, list[Turn]]:
    _, models = se.models_dirs()
    cache: dict[str, bytes] = {}
    pcm = bytearray(se.silence_pcm(LEAD_MS))
    turns: list[Turn] = []
    for index, (lang, key) in enumerate(turn_files):
        data = cache.get(key) or cache.setdefault(key, se.read_pcm(models / key))
        start = se.pcm_ms(bytes(pcm))
        pcm += data
        turns.append(Turn(lang, key, start, se.pcm_ms(bytes(pcm))))
        if index + 1 < len(turn_files):
            pcm += se.silence_pcm(gap_ms)
    pcm += se.silence_pcm(TAIL_MS)
    return se.write_wav(AUDIO_DIR / f"{name}.wav", bytes(pcm)), turns


# ------------------------------------------------------------------ mot phien

class Collector:
    """Luong WS /ws/subtitles: giu moi stream_message kem gio nhan (dong ho tuong, ms)."""

    def __init__(self, engine: Engine, client_id: str) -> None:
        self.messages: list[dict] = []
        self.closed: tuple | None = None
        self._stop = threading.Event()
        self.ws = WsClient(engine.port, f"/ws/subtitles?client_id={client_id}&last_seq=0&token={engine.token}", timeout=10.0)
        assert self.ws.accepted, f"ws rejected {self.ws.rejected}"
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            event = self.ws.recv(0.5)
            if event is IDLE:
                continue
            if event[0] == "text":
                message = json.loads(event[1])
                message["_rx_ms"] = time.time() * 1000
                self.messages.append(message)
            else:
                self.closed = event
                return

    def notices(self, code: str) -> list[dict]:
        return [m for m in self.messages if m["channel"] == "notice" and m["notice"]["code"] == code]

    def wait_notice(self, code: str, timeout: float, detail: str | None = None) -> dict | None:
        deadline = MONO() + timeout
        while MONO() < deadline:
            for m in self.notices(code):
                if detail is None or m["notice"]["detail"] == detail:
                    return m
            time.sleep(0.05)
        return None

    def close(self) -> None:
        self._stop.set()
        self.thread.join(3)
        self.ws.close()


def read_session_log(path: str) -> list[dict]:
    events = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    return events


def start_body(wav: Path, lanes: list[dict]) -> dict:
    return {"source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": 1.0}, "lanes": lanes, "log_text": False}


def run_session(engine: Engine, name: str, wav: Path, lanes: list[dict], commands: list[dict], *, stop_plan: dict | None = None) -> dict:
    """commands: [{"at_ms": audio ms, "lane_id": n}]. stop_plan: {"at_ms": audio ms} -> POST /session/stop tai do (dang noi)."""
    collector = Collector(engine, f"g1-{name}")
    idle_before = se.system_idle_pct(1.0)
    t_post = MONO()
    status, started, start_ms = engine.request("POST", "/session/start", start_body(wav, lanes), timeout=300)
    if status != 200:
        collector.close()
        raise RuntimeError(f"POST /session/start -> {status} {started}")
    sid = started["session_id"]
    ready = collector.wait_notice("session_ready", 120)
    if ready is None:
        collector.close()
        raise RuntimeError("no session_ready")
    t0_wall, t0_mono = ready["_rx_ms"], MONO()      # goc audio uoc luong = luc nhan session_ready
    rows: list[dict] = []
    stop_row: dict | None = None
    plan = sorted(commands, key=lambda c: c["at_ms"])
    for command in plan:
        wait = t0_mono + command["at_ms"] / 1000 - MONO()
        if wait > 0:
            time.sleep(wait)
        sent_wall = time.time() * 1000
        status, body, elapsed = engine.request("POST", "/session/lane", {"session_id": sid, "lane_id": command["lane_id"]})
        rows.append({**command, "sent_wall_ms": sent_wall, "status": status, "client_ms": round(elapsed, 2), "body": body})
    if stop_plan is not None:
        wait = t0_mono + stop_plan["at_ms"] / 1000 - MONO()
        if wait > 0:
            time.sleep(wait)
        sent_wall = time.time() * 1000
        status, summary, elapsed = engine.request("POST", "/session/stop", {"session_id": sid}, timeout=180)
        stop_row = {"sent_wall_ms": sent_wall, "status": status, "client_ms": round(elapsed, 1), "summary": summary}
    else:
        deadline = MONO() + SESSION_TIMEOUT_S
        while True:
            status, current, _ = engine.request("GET", "/session/current")
            if status == 200 and not current["active"]:
                break
            if MONO() > deadline:
                raise RuntimeError("session did not end")
            time.sleep(0.5)
        status, summary, elapsed = engine.request("POST", "/session/stop", {"session_id": sid})
        stop_row = {"sent_wall_ms": time.time() * 1000, "status": status, "client_ms": round(elapsed, 1), "summary": summary}
    time.sleep(1.5)                                   # dong WS: nhan not cac ban tin cuoi
    t_status, transcript, _ = engine.request("GET", "/subtitles/transcript")
    collector.close()
    events = read_session_log(started["log_path"])
    return {"sid": sid, "started": started, "start_ms": start_ms, "t0_wall_ms": t0_wall, "idle_before": idle_before, "commands": rows, "stop": stop_row,
            "messages": collector.messages, "transcript": transcript if t_status == 200 else None, "events": events, "ws_closed": collector.closed,
            "elapsed_s": round(MONO() - t_post, 1)}


# ------------------------------------------------------------------ danh gia

def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, words(a), words(b)).ratio()


def subtitles(result: dict, kind: str) -> list[dict]:
    out = []
    for m in result["messages"]:
        if m["channel"] == "subtitle" and m["subtitle"]["kind"] == kind:
            out.append({**m["subtitle"], "seq": m["seq"], "rx_ms": m["_rx_ms"]})
    return out


def final_emitted(result: dict) -> list[dict]:
    out = []
    for e in result["events"]:
        if e["event"] == "final_emitted":
            lane = int(re.search(r"lane=(\d+)", e.get("detail") or "").group(1))
            out.append({**e, "lane": lane})
    return out


def assign_to_turns(items: list[dict], turns: list[Turn]) -> tuple[list[list[dict]], int]:
    per_turn: list[list[dict]] = [[] for _ in turns]
    stray = 0
    for item in items:
        mid = item["stream_ms"]
        best, best_d = None, None
        for i, turn in enumerate(turns):
            d = 0 if turn.start_ms <= mid <= turn.end_ms + 300 else min(abs(mid - turn.start_ms), abs(mid - turn.end_ms))
            if best_d is None or d < best_d:
                best, best_d = i, d
        if best is None or best_d > SLACK_MS:
            stray += 1
        else:
            per_turn[best].append(item)
    return per_turn, stray


def reference(result: dict, turns: list[Turn], lang: str) -> dict[str, list[str]]:
    """Cau ky vong theo tep (chi trong bo nho): phien mot lan, khong doi lan."""
    finals = [s for s in subtitles(result, "source_final") if s["text"].strip()]
    per_turn, _ = assign_to_turns(finals, turns)
    refs: dict[str, list[str]] = {}
    for turn, items in zip(turns, per_turn):
        refs.setdefault(turn.key, [i["text"] for i in sorted(items, key=lambda i: i["stream_ms"])])
    return refs


def evaluate(result: dict, turns: list[Turn], refs: dict[str, list[str]]) -> dict:
    finals = [s for s in subtitles(result, "source_final") if s["text"].strip()]
    translations = subtitles(result, "translation")
    per_turn, stray = assign_to_turns(finals, turns)
    trans_by_seg = {}
    for t in translations:
        trans_by_seg.setdefault((t["lane_id"], t["segment_id"]), []).append(t)
    sentences, wrong_lane, wrong_lang = [], 0, 0
    lane_language = {1: "vi", 2: "en"}
    other = {"vi": "en", "en": "vi"}
    for i, turn in enumerate(turns):
        lane = LANE_OF[turn.lang]
        pool = [f for f in per_turn[i] if f["lane_id"] == lane]
        wrong_lane += len(per_turn[i]) - len(pool)
        wrong_lang += sum(1 for f in per_turn[i] if f["language"] != lane_language[f["lane_id"]])
        used: set[int] = set()
        for s_index, ref in enumerate(refs[turn.key]):
            best_i, best_r = None, 0.0
            for j, f in enumerate(pool):
                if j in used:
                    continue
                r = similarity(ref, f["text"])
                if r > best_r:
                    best_i, best_r = j, r
            status = "ok" if best_r >= RATIO_OK else ("degraded" if best_r >= RATIO_FOUND else "lost")
            has_translation = False
            if best_i is not None and best_r >= RATIO_FOUND:
                used.add(best_i)
                f = pool[best_i]
                tr = trans_by_seg.get((f["lane_id"], f["segment_id"]), [])
                has_translation = bool(tr) and all(t["language"] == other[turn.lang] and t["text"].strip() for t in tr)
                if not has_translation:
                    status = "lost_translation"
            sentences.append({"turn": i, "lang": turn.lang, "sentence": s_index, "status": status, "ratio": round(best_r, 3)})
        wrong_lang += sum(1 for f in pool if f["language"] != turn.lang)
    counts = {s: sum(1 for x in sentences if x["status"] == s) for s in ("ok", "degraded", "lost", "lost_translation")}
    return {"sentences": sentences, "counts": counts, "wrong_lane": wrong_lane, "wrong_lang": wrong_lang, "stray_finals": stray}


def e2e_counts(result: dict) -> dict:
    finals = [s for s in subtitles(result, "source_final")]
    translations = subtitles(result, "translation")
    emitted = final_emitted(result)
    transcript = result["transcript"] or {"messages": []}
    t_finals = [m for m in transcript["messages"] if m["subtitle"] and m["subtitle"]["kind"] == "source_final"]
    t_trans = [m for m in transcript["messages"] if m["subtitle"] and m["subtitle"]["kind"] == "translation"]
    per_lane = {}
    for lane in (1, 2):
        nonempty = [f for f in finals if f["lane_id"] == lane and f["text"].strip()]
        per_lane[str(lane)] = {
            "source_final_ws": len(nonempty), "final_emitted_log": sum(1 for e in emitted if e["lane"] == lane),
            "translation_ws": sum(1 for t in translations if t["lane_id"] == lane),
        }
    seg_ids = [f["segment_id"] for f in finals]
    final_seg_lane = {f["segment_id"]: f["lane_id"] for f in finals}
    bad_translation_lane = sum(1 for t in translations if final_seg_lane.get(t["segment_id"]) != t["lane_id"])
    order_inversions = 0
    for lane in (1, 2):
        seq = sorted((f for f in finals if f["lane_id"] == lane), key=lambda f: f["seq"])
        order_inversions += sum(1 for a, b in zip(seq, seq[1:]) if b["stream_ms"] < a["stream_ms"] or b["segment_id"] <= a["segment_id"])
    seqs = [m["seq"] for m in result["messages"]]
    summary = (result["stop"] or {}).get("summary") or {}
    return {
        "per_lane": per_lane, "segment_ids_unique": len(seg_ids) == len(set(seg_ids)), "translation_on_wrong_lane": bad_translation_lane,
        "timeline_order_inversions": order_inversions, "ws_seq_contiguous": seqs == list(range(seqs[0], seqs[0] + len(seqs))) if seqs else True,
        "transcript_finals": len(t_finals), "transcript_translations": len(t_trans),
        "summary_final_segment_count": summary.get("final_segment_count"), "summary_translated_segment_count": summary.get("translated_segment_count"),
        "summary_ended_reason": summary.get("ended_reason"), "summary_error_code": summary.get("error_code"), "summary_chunks_dropped": summary.get("chunks_dropped"),
        "empty_finals": sum(1 for f in finals if not f["text"].strip()),
        "error_notices": [m["notice"]["code"] for m in result["messages"] if m["channel"] == "notice" and m["notice"]["level"] in ("warn", "error")],
    }


def pack_loads(result: dict) -> dict:
    loads: dict[str, int] = {}
    for e in result["events"]:
        if e["event"] == "pack_loaded":
            pack = (e.get("detail") or "").split("@")[0]
            loads[pack] = loads.get(pack, 0) + 1
    return loads


# ------------------------------------------------------------------ cac phep do

def reference_turns(lang: str) -> list[tuple[str, str]]:
    return [(lang, key) for key in se.AUDIO_POOL[lang]]


def switch_plan(turns: list[Turn]) -> list[dict]:
    """Lenh doi lan truoc moi lan doi nguoi noi; at_ms theo goc audio. nhom = min(truoc, sau)."""
    plan = []
    for k in range(len(turns) - 1):
        group, pre, post = PATTERNS[k % len(PATTERNS)]
        at = turns[k].end_ms + pre
        plan.append({"k": k, "at_ms": at, "pre_ms": pre, "post_ms": turns[k + 1].start_ms - at, "group": group, "lane_id": LANE_OF[turns[k + 1].lang], "old_lane_id": LANE_OF[turns[k].lang]})
    return plan


def measure_switches(engine: Engine, result: dict, plan: list[dict], turns: list[Turn], refs: dict, evaluation: dict) -> dict:
    rows = result["commands"]
    log_switches = [e for e in result["events"] if e["event"] == "lane_switched"]
    notices = [m for m in result["messages"] if m["channel"] == "notice" and m["notice"]["code"] == "lane_switched"]
    ok_rows = [r for r in rows if r["status"] == 200]
    a = [r["client_ms"] for r in ok_rows]
    b = [e["value_ms"] for e in log_switches]
    emitted = final_emitted(result)
    settle, settle_missing = [], 0
    for r in ok_rows:
        later = [e for e in emitted if e["lane"] == r["old_lane_id"] and e["wall_ms"] >= r["sent_wall_ms"] and e["wall_ms"] - r["sent_wall_ms"] <= 6000]
        if later:
            settle.append(min(e["wall_ms"] for e in later) - r["sent_wall_ms"])
        else:
            settle_missing += 1
    # tinh thuc te cua nhom: lenh toi cau sau, do bang dong ho engine (wall) va goc audio uoc luong
    t0 = result["t0_wall_ms"]
    achieved = []
    for plan_row, log_row in zip(plan, log_switches):
        post = t0 + turns[plan_row["k"] + 1].start_ms - log_row["wall_ms"]
        pre = log_row["wall_ms"] - (t0 + turns[plan_row["k"]].end_ms)
        achieved.append({"k": plan_row["k"], "pre_ms": round(pre, 1), "post_ms": round(post, 1), "target_group": plan_row["group"]})
    jitter = [abs(x["pre_ms"] - p["pre_ms"]) for x, p in zip(achieved, plan)]
    # mat theo nhom: gan moi cau mat cho lenh co canh gan nhat (canh dau cau: lenh truoc, canh cuoi cau: lenh sau)
    by_group = {g: {"switches": sum(1 for p in plan if p["group"] == g), "lost_sentences": 0, "degraded_sentences": 0, "lost_details": []} for g in ("A", "B", "C")}
    for s in evaluation["sentences"]:
        if s["status"] in ("ok",):
            continue
        i = s["turn"]
        cands = []
        if i - 1 >= 0:
            cands.append((plan[i - 1]["post_ms"], plan[i - 1]["group"], i - 1))
        if i < len(plan):
            cands.append((plan[i]["pre_ms"], plan[i]["group"], i))
        _, group, sw = min(cands)
        key = "degraded_sentences" if s["status"] == "degraded" else "lost_sentences"
        by_group[group][key] += 1
        if key == "lost_sentences":
            by_group[group]["lost_details"].append({"turn": i, "lang": s["lang"], "status": s["status"], "ratio": s["ratio"], "switch": sw})
    return {
        "switch_requests": len(rows), "ok_200": len(ok_rows), "non_200": [{"k": r["k"], "status": r["status"], "body": r["body"]} for r in rows if r["status"] != 200],
        "lane_switched_notices": len(notices), "lane_switched_log_events": len(log_switches),
        "client_ms_a": stats(a), "engine_value_ms_b": stats(b), "old_lane_settle_ms_info": stats(settle), "old_lane_settle_missing": settle_missing,
        "by_group": by_group, "achieved_margin_jitter_ms": stats(jitter), "raw": [{"k": r["k"], "group": r["group"], "client_ms": r["client_ms"], "status": r["status"]} for r in rows],
        "raw_b_ms": [round(x, 3) for x in b],
    }


def diag_bad_turns(result: dict, turns: list[Turn], plan: list[dict], evaluation: dict) -> list[dict]:
    """E-016: cho moi cau khong ok, cac su kien VAD/final quanh cuoi luot (chi so, khong chu): stream_ms tuong doi voi cuoi luot, wall tuong doi voi lenh doi lan."""
    out = []
    t0 = result["t0_wall_ms"]
    for s in evaluation["sentences"]:
        if s["status"] == "ok":
            continue
        i = s["turn"]
        end = turns[i].end_ms
        cmd = plan[i] if i < len(plan) else None
        cmd_wall = None
        rows = [r for r in result["commands"] if cmd and r.get("k") == cmd["k"]]
        if rows:
            cmd_wall = rows[0]["sent_wall_ms"]
        near = []
        for e in result["events"]:
            sm = e.get("stream_ms")
            if e["event"] in ("speech_start", "speech_end", "final_emitted", "forced_cut", "partial_emitted", "lane_switched") and (
                    (sm is not None and turns[i].start_ms - 500 <= sm <= end + 2500) or (cmd_wall and abs(e["wall_ms"] - cmd_wall) < 2500)):
                near.append({"event": e["event"], "stream_rel_end_ms": None if sm is None else sm - end,
                             "wall_rel_cmd_ms": None if cmd_wall is None else round(e["wall_ms"] - cmd_wall, 1), "value_ms": e.get("value_ms"), "detail": (e.get("detail") or "")[:40]})
        out.append({"turn": i, "lang": s["lang"], "status": s["status"], "cmd_pre_ms": cmd and cmd["pre_ms"], "turn_len_ms": end - turns[i].start_ms,
                    "cmd_audio_rel_end_ms": cmd and cmd["at_ms"] - end, "events": near})
    return out


def mem_report(engine: Engine, phase: str) -> dict:
    samples = [s for s in engine.mem_samples if s["phase"] == phase]
    if not samples:
        return {}
    out = {"samples": len(samples)}
    for key in ("private", "working_set", "commit"):
        values = [s[key] for s in samples]
        first = statistics.median(values[:10])
        last = statistics.median(values[-10:])
        out[key] = {"max": max(values), "first10_median": round(first, 1), "last10_median": round(last, 1), "delta": round(last - first, 1)}
    out["peak_commit_process_lifetime"] = samples[-1]["peak_commit"]
    return out


def ensure_profile(engine: Engine, force: bool) -> dict:
    status, profile, elapsed = engine.request("POST", "/machine/assess", {"force_recalibration": force}, timeout=600)
    if status != 200:
        raise RuntimeError(f"assess -> {status} {profile}")
    log(f"assess {elapsed / 1000:.0f}s tier={profile.get('tier')} source={profile.get('tier_source')}")
    return profile


def append_jsonl(record: dict) -> None:
    OUT_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSONL, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")


def run_config(config: str, with_main: bool, stop_repeats: int, switches: int) -> None:
    simulated = config == "sim4"
    limit = {"cores": se.SIMULATED_LOGICAL if simulated else os.cpu_count(), "simulated": simulated}
    machine = se.machine_info(limit)
    log(f"config={config} machine={machine}")
    import_packs_once()
    engine = Engine(simulated)
    record_base = {"config": config, "machine": machine, "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "engine_pid": engine.pid, "launcher_pid": engine.launcher_pid}
    try:
        engine.phase = "assess"
        profile = ensure_profile(engine, force=simulated)
        record_base["profile"] = {k: profile.get(k) for k in ("tier", "tier_source")}
        # --- cau ky vong: mot lan, mot ngon ngu, khong doi lan (chi trong bo nho)
        refs: dict[str, list[str]] = {}
        all_loads: dict[str, int] = {}
        for lang in ("vi", "en"):
            engine.phase = f"ref_{lang}"
            lane = LANE_OF[lang]
            wav, turns = build_audio(f"ref_{lang}", reference_turns(lang), GAP_MS)
            lanes_alone = [{"source_lang": lang, "target_langs": [se.OTHER[lang]]}]
            result = run_session(engine, f"ref-{lang}", wav, lanes_alone, [])
            wav.unlink(missing_ok=True)
            for k, v in pack_loads(result).items():
                all_loads[k] = all_loads.get(k, 0) + v
            refs.update(reference(result, turns, lang))
            log(f"ref {lang}: {[len(v) for v in reference(result, turns, lang).values()]} sentences/file; loads={pack_loads(result)}")
        if with_main:
            engine.phase = "main"
            idle = se.system_idle_pct(1.0)
            turn_files = se.alternating_turns(switches + 1)
            wav, turns = build_audio("main", turn_files, GAP_MS)
            plan = switch_plan(turns)
            result = run_session(engine, "main", wav, LANES, [{"at_ms": p["at_ms"], "lane_id": p["lane_id"], "k": p["k"], "group": p["group"], "old_lane_id": p["old_lane_id"]} for p in plan])
            wav.unlink(missing_ok=True)
            evaluation = evaluate(result, turns, refs)
            sw = measure_switches(engine, result, plan, turns, refs, evaluation)
            counts = e2e_counts(result)
            mem = mem_report(engine, "main")
            audio_min = round((turns[-1].end_ms - LEAD_MS) / 60000, 2)
            record = {**record_base, "kind": "g1_main", "idle_pct_before": idle, "turns": len(turns), "wall_s": result["elapsed_s"], "audio_min": audio_min,
                      "start_session_ms": round(result["start_ms"], 1), "evaluation": {k: v for k, v in evaluation.items() if k != "sentences"},
                      "bad_sentences": [s for s in evaluation["sentences"] if s["status"] != "ok"][:30], "switch": sw, "e2e": counts, "pack_loads_main": pack_loads(result), "pack_loads_refs": dict(all_loads),
                      "mem_main": mem, "lane_ready_notices": [m["notice"]["detail"] for m in result["messages"] if m["channel"] == "notice" and m["notice"]["code"] == "lane_ready"],
                      "tuning_started": {k: result["started"].get(k) for k in ("tier", "partials_enabled")}, "ws_closed": result["ws_closed"]}
            record["diag_bad_turns"] = diag_bad_turns(result, turns, plan, evaluation)
            append_jsonl(record)
            log(f"main: switches={sw['switch_requests']} 200={sw['ok_200']} a={sw['client_ms_a']} b={sw['engine_value_ms_b']} lost={evaluation['counts']} e2e={counts['per_lane']} mem={mem.get('commit')}")
        # --- dung phien khi dang noi
        stops = []
        for rep in range(stop_repeats):
            engine.phase = f"stop{rep}"
            files = se.alternating_turns(12)
            wav, turns = build_audio(f"stop{rep}", files, 200)
            j = 3 + rep                           # doi lan sat dau luot j+1, dung giua luot do
            at_switch = turns[j + 1].start_ms - 100
            stop_at = turns[j + 1].start_ms + 1500
            result = run_session(engine, f"stop{rep}", wav, LANES, [{"at_ms": at_switch, "lane_id": LANE_OF[turns[j + 1].lang], "k": j, "group": "S", "old_lane_id": LANE_OF[turns[j].lang]}],
                                 stop_plan={"at_ms": stop_at})
            wav.unlink(missing_ok=True)
            summary = (result["stop"] or {}).get("summary") or {}
            row = {"rep": rep, "stop_status": result["stop"]["status"], "stop_ms": result["stop"]["client_ms"], "ended_reason": summary.get("ended_reason"),
                   "error_code": summary.get("error_code"), "finals": summary.get("final_segment_count"), "translated": summary.get("translated_segment_count"),
                   "session_stopped_notice": len(subtitles_notice(result, "session_stopped")), "switch_status": result["commands"][0]["status"] if result["commands"] else None}
            stops.append(row)
            log(f"stop{rep}: {row}")
        if stops:
            times = [s["stop_ms"] for s in stops]
            append_jsonl({**record_base, "kind": "g1_stop", "stop_ms": stats(times), "rows": stops, "engine_stop_flush_ms": ENGINE_STOP_FLUSH_MS, "ui_limit_ms": 75000})
        final_mem = engine.last_memory()
        append_jsonl({**record_base, "kind": "g1_mem_series", "final_mem": final_mem, "mem_by_phase": {p: mem_report(engine, p) for p in sorted({s["phase"] for s in engine.mem_samples})},
                      "series": [{k: s[k] for k in ("t", "phase", "private", "working_set", "commit")} for s in engine.mem_samples]})
    finally:
        code = engine.stop()
        log(f"engine exit code {code}")
        append_jsonl({**record_base, "kind": "g1_engine_exit", "exit_code": code, "stderr_tail": [l for l in engine.stderr_lines[-8:] if "token" not in l.lower()]})


def subtitles_notice(result: dict, code: str) -> list[dict]:
    return [m for m in result["messages"] if m["channel"] == "notice" and m["notice"]["code"] == code]


def main_cli() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("run", "smoke"))
    parser.add_argument("--config", choices=("full", "sim4"), default="full")
    parser.add_argument("--switches", type=int, default=SWITCHES)
    parser.add_argument("--stops", type=int, default=STOP_REPEATS)
    parser.add_argument("--out", type=Path, default=None, help="tep jsonl dau ra (mac dinh results/engine/g1.jsonl; E-016 dung e016_g1_rerun.jsonl)")
    args = parser.parse_args()
    global OUT_JSONL
    if args.out is not None:
        OUT_JSONL = args.out
    WORK.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    if args.command == "smoke":      # ngan: 6 lan doi, 1 lan dung (chi de kiem harness, KHONG phai so G1)
        OUT_JSONL = WORK / "smoke.jsonl"
        run_config(args.config, True, 1, 6)
    else:
        run_config(args.config, True, args.stops, args.switches)


if __name__ == "__main__":
    main_cli()
