# ===WCA-CHECKPOINT-START===
# workflow: tests.g0
# clause: clause_b_engine
# component: adapters
# last_updated_by: coding-agent@2026-11-06#E014aG0
# last_updated_at: 2026-11-06T13:00:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Harness đo của E-014a-G0 (KHÔNG phải test). Router THẬT của recognize_speech và translate_text (hợp đồng 2.0.0), một phiên, hai làn (vi = 1, en = 2),
#       cổng làn thật `set_lane_gate`, âm thanh ghép từ test_wavs thật, phát thời gian thực. Dùng Env/hàm tiện ích của công cụ E-013 (đọc, không sửa).
#       Chữ nhận dạng chỉ nằm trong bộ nhớ và in ra console khi lệnh `giam` cần; không ghi đĩa (quy ước 6).
#     written_at: 2026-11-06
# ===WCA-CHECKPOINT-END===
"""Đo trên nền nhiều làn của sản phẩm: switch50 (50 lần đổi cổng), giam (câu `giảm` ở im 1500 ms), one (phiên một làn dài)."""
from __future__ import annotations

import argparse
import queue
import statistics
import threading
import time
from pathlib import Path

import g0_ct2_threads as g0  # noqa: F401  (đặt đường dẫn, thư mục làm việc và tệp kết quả)
import lane_spike as ls
import spike_env as se

MONO = time.monotonic
SLACK_MS = 600
DRAIN_S = 60.0


class Counting:
    """Bọc model_factory để đếm số lần nạp thật."""

    def __init__(self, factory):
        self.factory, self.loads = factory, []

    def __call__(self, pack, required_files, threads, config):
        self.loads.append(pack.pack_id)
        return self.factory(pack, required_files, threads, config)


class Session:
    def __init__(self, env: ls.Env, langs: list[str]):
        from workflows.recognize_speech.adapters import SherpaOfflineTransducer, SileroVad
        from workflows.recognize_speech.routers import RecognizeSpeechRouter
        from workflows.translate_text.routers import TranslateTextRouter, _default_model_factory

        self.env, self.langs = env, langs
        self.lane = {lang: i + 1 for i, lang in enumerate(langs)}
        self.asr_models, self.mt_models = Counting(SherpaOfflineTransducer.load), Counting(_default_model_factory)
        self.rec = RecognizeSpeechRouter(env.rec_config, env.log, self._on_partial, self._on_final, self._on_failure,
                                         model_factory=self.asr_models, vad_factory=SileroVad.create)
        self.mt = TranslateTextRouter(env.mt_config, env.log, env.glossary_lookup, env.settings_lookup, model_factory=self.mt_models)
        self.sid = env.new_id()
        self.finals: list[dict] = []
        self.failures: list[dict] = []
        self.translated = {lang: 0 for lang in langs}
        self.translate_errors = 0
        self.queues = {lang: queue.Queue() for lang in langs}
        self.workers: list[threading.Thread] = []

    def _on_partial(self, payload):
        return 200, None

    def _on_final(self, payload):
        record = {"t": MONO(), **payload}
        self.finals.append(record)
        if payload["text"].strip():
            lang = next(l for l, i in self.lane.items() if i == payload["lane_id"])
            self.queues[lang].put((payload["lane_id"], payload["segment_id"], payload["text"]))
        return 200, None

    def _on_failure(self, payload):
        self.failures.append(payload)
        return 200, None

    def _worker(self, lang: str) -> None:
        q = self.queues[lang]
        while True:
            item = q.get()
            if item is None:
                return
            lane_id, segment_id, text = item
            code, body = self.mt.translate_sentence({"session_id": self.sid, "lane_id": lane_id, "segment_id": segment_id, "text": text})
            if code == 200 and body and str(body[0].get("text", "")).strip():
                self.translated[lang] += 1
            else:
                self.translate_errors += 1

    def begin(self) -> None:
        tuning = dict(se.TUNING)
        for lang in self.langs:
            route = self.env.route(lang)
            code, body = self.mt.begin_translation({"session_id": self.sid, "lane_id": self.lane[lang],
                                                    "targets": [{"target_lang": se.OTHER[lang], "hops": list(route.mt_hops)}], "tuning": tuning, "log_text": False})
            assert code == 200, ("begin_translation", code, body)
            code, body = self.rec.begin_recognition({"session_id": self.sid, "lane_id": self.lane[lang], "language": lang, "vad_pack": route.vad_pack,
                                                     "asr_pack": route.asr_pack, "punct_pack": None, "tuning": tuning, "log_text": False})
            assert code == 200, ("begin_recognition", code, body)
            thread = threading.Thread(target=self._worker, args=(lang,), name=f"g0-mt-{lang}", daemon=True)
            thread.start()
            self.workers.append(thread)

    def gate(self, lang: str | None) -> float:
        """set_lane_gate; trả thời gian lệnh (ms)."""
        t0 = MONO()
        code, body = self.rec.set_lane_gate({"session_id": self.sid, "active_lane_id": None if lang is None else self.lane[lang]})
        assert code == 200, ("set_lane_gate", code, body)
        return (MONO() - t0) * 1000

    def end(self) -> None:
        for lang in self.langs:
            code, body = self.rec.end_recognition({"session_id": self.sid, "lane_id": self.lane[lang]})
            assert code == 200, ("end_recognition", code, body)
        for lang in self.langs:
            self.queues[lang].put(None)
        for thread in self.workers:
            thread.join(DRAIN_S)
        for lang in self.langs:
            code, body = self.mt.end_translation({"session_id": self.sid, "lane_id": self.lane[lang]})
            assert code == 200, ("end_translation", code, body)


def play(session: Session, wav: Path, turns: list[se.Turn], *, switching: bool, first_lang: str, mem: list | None = None) -> dict:
    """Phát WAV thời gian thực qua accept_audio (một lệnh cho cả phiên); đổi cổng đúng lúc câu dứt (end_ms của lượt)."""
    chunk_ms = session.env.chunk_ms
    pcm = se.read_pcm(wav)
    size = chunk_ms * se.SAMPLE_RATE // 1000 * 2
    pending = list(range(len(turns) - 1)) if switching else []
    gate_ms: list[float] = []
    cmd_at: list[tuple[float, str]] = []   # (lúc ra lệnh, ngôn ngữ làn cũ)
    session.gate(first_lang)
    t0 = MONO()
    count = (len(pcm) + size - 1) // size
    for index in range(count):
        stream_ms = index * chunk_ms
        wait = t0 + stream_ms / 1000 - MONO()
        if wait > 0:
            time.sleep(wait)
        while pending and stream_ms >= turns[pending[0]].end_ms:
            k = pending.pop(0)
            cmd_at.append((MONO(), turns[k].lang))
            gate_ms.append(session.gate(turns[k + 1].lang))
            if mem is not None:
                mem.append(se.memory_mb())
        piece = pcm[index * size:(index + 1) * size].ljust(size, bytes(1))
        code, body = session.rec.accept_audio({"session_id": session.sid, "seq": index, "stream_ms": stream_ms, "pcm": piece})
        assert code == 200, ("accept_audio", code, body)
    return {"gate_ms": gate_ms, "cmd_at": cmd_at, "wall_s": round(MONO() - t0, 1)}


def alone_refs(env: ls.Env, keys: list[str]) -> dict[str, list[str]]:
    """Mỗi tệp nhận dạng MỘT mình (cổng cố định, một phiên một làn): câu kỳ vọng. Chỉ trong bộ nhớ."""
    refs = {}
    for key in keys:
        lang = "vi" if key in se.AUDIO_POOL["vi"] else "en"
        wav, turns = se.build_conversation("g0_ref", [(lang, key)], 0)
        session = Session(env, [lang])
        session.begin()
        play(session, wav, turns, switching=False, first_lang=lang)
        session.end()
        refs[key] = [f["text"] for f in session.finals if f["text"].strip()]
        wav.unlink(missing_ok=True)
    return refs


def evaluate(session: Session, turns: list[se.Turn], refs: dict[str, list[str]], *, show: bool) -> dict:
    per_turn = [[] for _ in turns]
    stray = 0
    for f in session.finals:
        if not f["text"].strip():
            continue
        mid = (f["start_stream_ms"] + f["end_stream_ms"]) / 2
        best, best_d = None, None
        for i, turn in enumerate(turns):
            d = 0 if turn.start_ms <= mid <= turn.end_ms else min(abs(mid - turn.start_ms), abs(mid - turn.end_ms))
            if best_d is None or d < best_d:
                best, best_d = i, d
        if best is None or best_d > SLACK_MS:
            stray += 1
        else:
            per_turn[best].append(f)
    lost = degraded = ok = wrong_lang = 0
    rows = []
    for i, turn in enumerate(turns):
        lane = session.lane.get(turn.lang)
        pool = [f for f in per_turn[i] if f["lane_id"] == lane]
        wrong_lang += len(per_turn[i]) - len(pool)
        used: set[int] = set()
        for s_index, ref in enumerate(refs[turn.file_key]):
            best_i, best_r = None, 0.0
            for j, f in enumerate(pool):
                if j in used:
                    continue
                r = ls.similarity(ref, f["text"])
                if r > best_r:
                    best_i, best_r = j, r
            if best_i is not None and best_r >= ls.RATIO_FOUND:
                used.add(best_i)
            status = "ok" if best_r >= ls.RATIO_OK else ("degraded" if best_r >= ls.RATIO_FOUND else "lost")
            ok, degraded, lost = ok + (status == "ok"), degraded + (status == "degraded"), lost + (status == "lost")
            if status != "ok":
                rows.append({"turn": i, "lang": turn.lang, "file": turn.file_key.split("/")[-1], "sentence": s_index, "status": status, "ratio": round(best_r, 3)})
                if show:
                    print(f"[giam] turn {i} {turn.lang} {status} ratio={best_r:.3f}\n   REF: {ref}\n   GOT: {[f['text'] for f in pool]}", flush=True)
    return {"ok": ok, "degraded": degraded, "lost": lost, "wrong_lang": wrong_lang, "stray": stray, "bad_rows": rows}


def final_emitted_count(env: ls.Env, sid: str) -> int:
    return sum(1 for e in env.log.events if e["event"] == "final_emitted" and e.get("session_id") == sid)


def machine_note(env: ls.Env) -> dict:
    return env.machine


def run_conversation(env: ls.Env, turn_count: int, gap_ms: int, *, switching: bool, show: bool, sample_mem: bool, tag: str, refs=None) -> dict:
    turn_files = se.alternating_turns(turn_count)
    wav, turns = se.build_conversation(f"g0_{tag}", turn_files, gap_ms)
    if refs is None:
        refs = alone_refs(env, sorted({t.file_key for t in turns}))
    models_before = None
    session = Session(env, ["vi", "en"])
    idle = se.system_idle_pct(1.0)
    m0 = se.memory_mb()
    session.begin()
    m_loaded = se.memory_mb()
    mem: list = []
    result = play(session, wav, turns, switching=switching, first_lang=turns[0].lang, mem=mem if sample_mem else None)
    time.sleep(0.5)
    session.end()
    wav.unlink(missing_ok=True)
    evaluation = evaluate(session, turns, refs, show=show)
    gate = result["gate_ms"]
    # từ lệnh đổi tới câu chốt kế tiếp của làn CŨ (làn tạm dừng chốt nốt câu dở)
    settle = []
    for t_cmd, old_lang in result["cmd_at"]:
        later = [f["t"] for f in session.finals if f["lane_id"] == session.lane[old_lang] and f["t"] >= t_cmd and f["text"].strip()]
        if later:
            settle.append((min(later) - t_cmd) * 1000)
    record = {
        "kind": f"g0_{tag}", "machine": env.machine, "idle_pct_before": idle, "tuning": se.TUNING, "turns": len(turns), "switches": len(gate), "gap_ms": gap_ms,
        "wall_s": result["wall_s"], "gate_ms": se.summarize(gate), "old_lane_settle_after_cmd_ms": se.summarize(settle),
        "asr_loads": len(session.asr_models.loads), "mt_loads": len(session.mt_models.loads), "mem_before_begin": m0, "mem_after_begin": m_loaded, "mem_end": se.memory_mb(),
        "finals_total": sum(1 for f in session.finals if f["text"].strip()), "final_emitted_events": final_emitted_count(env, session.sid),
        "translated": session.translated, "translate_errors": session.translate_errors, "failures": session.failures[:3],
        "evaluation": {k: v for k, v in evaluation.items() if k != "bad_rows"}, "bad_rows": evaluation["bad_rows"][:20],
        "audio_dropped_events": sum(1 for e in env.log.events if e["event"] == "audio_dropped"),
    }
    if mem:
        for key in ("private", "working_set", "commit"):
            first, last = statistics.median(m[key] for m in mem[:10]), statistics.median(m[key] for m in mem[-10:])
            record.setdefault("mem_trend", {})[key] = {"first10_median": round(first, 1), "last10_median": round(last, 1), "delta": round(last - first, 1)}
    return record


def main_cli() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("switch50", "giam", "one"))
    parser.add_argument("--config", choices=("full", "sim4"), default="full")
    parser.add_argument("--gap", type=int, default=300)
    parser.add_argument("--turns", type=int, default=51)
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()
    env = ls.Env(args.config == "sim4")
    env.warm = False
    for repeat in range(args.repeats):
        if args.command == "switch50":
            record = run_conversation(env, 51, args.gap, switching=True, show=False, sample_mem=True, tag="switch50")
        elif args.command == "giam":
            record = run_conversation(env, args.turns, 1500, switching=True, show=True, sample_mem=False, tag="giam")
        else:  # phiên một làn dài: chỉ vi, không đổi cổng
            turn_files = [("vi", f) for f in se.AUDIO_POOL["vi"]] * args.turns
            wav, turns = se.build_conversation("g0_one", turn_files, args.gap)
            refs = alone_refs(env, sorted({t.file_key for t in turns}))
            session = Session(env, ["vi"])
            session.begin()
            result = play(session, wav, turns, switching=False, first_lang="vi")
            time.sleep(0.5)
            session.end()
            wav.unlink(missing_ok=True)
            evaluation = evaluate(session, turns, refs, show=False)
            record = {"kind": "g0_one_lane", "machine": env.machine, "wall_s": result["wall_s"], "audio_min": round(sum(t.end_ms - t.start_ms for t in turns) / 60000, 2),
                      "finals_total": sum(1 for f in session.finals if f["text"].strip()), "final_emitted_events": final_emitted_count(env, session.sid),
                      "finals_incl_empty": len(session.finals), "translated": session.translated, "translate_errors": session.translate_errors,
                      "evaluation": {k: v for k, v in evaluation.items() if k != "bad_rows"}, "failures": session.failures[:3]}
        record["config"], record["repeat"] = args.config, repeat
        se.append_jsonl(record)
        print(f"[g0 {args.command}] {args.config}#{repeat}: " + str({k: record[k] for k in record if k in ('switches', 'gate_ms', 'old_lane_settle_after_cmd_ms', 'asr_loads', 'mt_loads', 'mem_trend', 'finals_total', 'final_emitted_events', 'evaluation', 'translated', 'translate_errors', 'wall_s', 'audio_min')}), flush=True)
    env.close()


if __name__ == "__main__":
    main_cli()
