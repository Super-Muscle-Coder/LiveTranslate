# ===WCA-CHECKPOINT-START===
# workflow: tests.g0
# clause: clause_b_engine
# component: adapters
# last_updated_by: coding-agent@2026-11-06#E014aG0
# last_updated_at: 2026-11-06T11:00:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       Công cụ đo Cổng G0 (KHÔNG phải test; tên tệp không bắt đầu bằng test_). Dùng Env của công cụ E-013 (đọc, không sửa engine/tests/spikes/) nhưng
#       đổi thư mục làm việc sang engine/tests/g0/_g0_work (xóa khi xong). Hai làn của MỘT phiên dịch trên cùng một mô hình envit5 qua TranslateTextRouter
#       thật với translate_model_lock = "none". Câu nguồn: .plans/owner/d001_script.jsonl (100 vi + 100 en, câu thật của dự án), lặp vòng tới đủ N câu;
#       chỉ ghi băm bản dịch ra đĩa, không ghi chữ (quy ước 6).
#     written_at: 2026-11-06
# ===WCA-CHECKPOINT-END===
"""Cổng G0 mục 1: hai luồng dịch đồng thời trên cùng một mô hình CT2 so với chạy tuần tự."""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import sys
import threading
import time
from pathlib import Path

G0_DIR = Path(__file__).resolve().parent
SPIKES = G0_DIR.parent / "spikes"
sys.path.insert(0, str(G0_DIR.parents[1]))
sys.path.insert(0, str(SPIKES))
sys.path.insert(0, str(G0_DIR.parent / "memprobe"))

import spike_env as se  # noqa: E402

se.WORK_DIR = G0_DIR / "_g0_work"
se.DATA_ROOT = se.WORK_DIR / "data_root"
se.AUDIO_DIR = se.WORK_DIR / "audio"
se.IMPORTED_MARK = se.DATA_ROOT / ".g0_packs_imported"
se.RESULTS_JSONL = G0_DIR.parents[2] / "results" / "engine" / "e014a_g0.jsonl"

import lane_spike as ls  # noqa: E402

SCRIPT = G0_DIR.parents[2] / ".plans" / "owner" / "d001_script.jsonl"
JOIN_TIMEOUT_S = 3600.0


def corpus(n: int) -> dict[str, list[str]]:
    rows = [json.loads(line) for line in SCRIPT.read_text(encoding="utf-8").splitlines() if line.strip()]
    out = {}
    for lang in ("vi", "en"):
        base = [r["text"] for r in rows if r["language"] == lang]
        out[lang] = [base[i % len(base)] for i in range(n)]
    return out


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def cmd_threads(args) -> None:
    env = ls.Env(args.config == "sim4")
    env.mt_config = dataclasses.replace(env.mt_config, translate_model_lock="none")
    from workflows.translate_text.routers import TranslateTextRouter, _default_model_factory

    loads: list[float] = []
    inflight = [0, 0]  # [hiện tại, đỉnh] số lệnh translate_tokens đang chạy cùng lúc (đếm ở ranh giới Python)

    def factory(pack, required_files, threads, config):
        loads.append(time.monotonic())
        model = _default_model_factory(pack, required_files, threads, config)
        inner = model.translate_tokens
        probe_lock = threading.Lock()

        def counted(tokens):
            with probe_lock:
                inflight[0] += 1
                inflight[1] = max(inflight[1], inflight[0])
            try:
                return inner(tokens)
            finally:
                with probe_lock:
                    inflight[0] -= 1

        model.translate_tokens = counted
        return model

    router = TranslateTextRouter(env.mt_config, env.log, env.glossary_lookup, env.settings_lookup, model_factory=factory)
    routes = {"vi": env.route("vi"), "en": env.route("en")}
    target_of = {"vi": "en", "en": "vi"}
    sid = env.new_id()
    lanes = {"vi": 1, "en": 2}
    tuning = dict(se.TUNING)
    targets_1 = [{"target_lang": "en", "hops": list(routes["vi"].mt_hops)}]
    targets_2 = [{"target_lang": "vi", "hops": list(routes["en"].mt_hops)}]
    for lane, targets in ((1, targets_1), (2, targets_2)):
        code, body = router.begin_translation({"session_id": sid, "lane_id": lane, "targets": targets, "tuning": tuning, "log_text": False})
        if code != 200:
            raise SystemExit(f"begin_translation lane {lane}: {code} {body}")
    n = args.n
    texts = corpus(n)
    # luồng A bắt đầu bằng vi->en, luồng B bằng en->vi; mỗi luồng xen kẽ hai chiều theo chỉ số câu
    plan = {w: [("vi" if (i + (w == "B")) % 2 == 0 else "en") for i in range(n)] for w in ("A", "B")}
    base_id = {"A": 1, "B": 10_000_000}

    def run_worker(w: str, out: list, errors: list, barrier: threading.Barrier | None) -> None:
        if barrier is not None:
            barrier.wait()
        for i, lang in enumerate(plan[w]):
            code, body = router.translate_sentence({"session_id": sid, "lane_id": lanes[lang], "segment_id": base_id[w] + i, "text": texts[lang][i]})
            if code != 200:
                errors.append((w, i, code))
                out.append("")
                continue
            out.append(digest(body[0]["text"]))

    # 1) tuần tự (chuẩn)
    seq = {"A": [], "B": []}
    errors_seq: list = []
    t0 = time.monotonic()
    for w in ("A", "B"):
        run_worker(w, seq[w], errors_seq, None)
    seq_s = time.monotonic() - t0
    print(f"[g0] sequential done {seq_s:.0f}s errors={len(errors_seq)}", flush=True)
    # 2) đồng thời
    con = {"A": [], "B": []}
    errors_con: list = []
    barrier = threading.Barrier(2)
    threads = [threading.Thread(target=run_worker, args=(w, con[w], errors_con, barrier), name=f"g0-{w}", daemon=True) for w in ("A", "B")]
    mem0 = se.memory_mb()
    t0 = time.monotonic()
    for t in threads:
        t.start()
    for t in threads:
        t.join(JOIN_TIMEOUT_S)
    con_s = time.monotonic() - t0
    hung = [t.name for t in threads if t.is_alive()]
    mismatches = {w: [i for i in range(min(len(seq[w]), len(con[w]))) if seq[w][i] != con[w][i]] for w in ("A", "B")}
    complete = {w: len(con[w]) == n for w in ("A", "B")}
    ok = not hung and not errors_seq and not errors_con and all(complete.values()) and not any(mismatches.values())
    record = {
        "kind": "g0_ct2_threads", "config": args.config, "machine": env.machine, "n_per_thread": n, "distinct_sources": {"vi": 100, "en": 100},
        "model_loads": len(loads), "peak_inflight_translate_calls": inflight[1], "mt_threads": tuning["mt_threads"], "translate_model_lock": "none", "sequential_s": round(seq_s, 1),
        "concurrent_s": round(con_s, 1), "hung": hung, "errors_sequential": errors_seq[:5], "errors_concurrent": errors_con[:5],
        "complete": complete, "mismatch_count": {w: len(v) for w, v in mismatches.items()}, "mismatch_first_indices": {w: v[:10] for w, v in mismatches.items()},
        "mem_before_concurrent": mem0, "mem_end": se.memory_mb(), "pass": ok,
    }
    se.append_jsonl(record)
    print(f"[g0] {args.config}: pass={ok} loads={len(loads)} seq={seq_s:.0f}s con={con_s:.0f}s mismatches={record['mismatch_count']} hung={hung}", flush=True)
    for lane in lanes.values():
        router.end_translation({"session_id": sid, "lane_id": lane})
    env.close()


def cmd_giam(args) -> None:
    """G0 mục 2: tái hiện câu `giảm` ở khoảng im 1500 ms bằng công cụ E-013 (nguyên mẫu P2 / P1b / P1). Chữ chỉ in ra console, không ghi đĩa."""
    env = ls.Env(args.config == "sim4")
    captured: dict = {}
    original = ls.evaluate

    def spy(rig, turns, refs, decodes):
        result = original(rig, turns, refs, decodes)
        captured.update(rig=rig, turns=turns, refs=refs, result=result)
        return result

    ls.evaluate = spy
    summary = []
    for mode in args.modes.split(","):
        for repeat in range(args.repeats):
            record = ls.conversation_run(env, mode, args.gap, args.turns, None, tag="g0_giam")
            turns, refs, result, rig = captured["turns"], captured["refs"], captured["result"], captured["rig"]
            for index, info in enumerate(result["turns"]):
                for s_index, sentence in enumerate(info["sentences"]):
                    if sentence["status"] == "ok":
                        continue
                    turn = turns[index]
                    ref_text = refs[turn.file_key]["texts"][s_index]
                    got = [f["text"] for run in rig.runs.values() for f in run.finals if f["text"].strip() and abs(
                        (run.origin_ms or 0) + f["end"] - turn.end_ms) < 4000 and run.lang == turn.lang]
                    summary.append({"mode": mode, "repeat": repeat, "turn": index, "lang": turn.lang, "file": turn.file_key.split("/")[-1],
                                    "status": sentence["status"], "ratio": sentence["ratio"], "first_flush_emitted": info["first_flush_emitted"],
                                    "first_decode_ms": info["first_decode_ms"], "alone_decode_ms": info["alone_decode_ms"]})
                    print(f"[giam] {mode}#{repeat} turn {index} {turn.lang} {sentence['status']} ratio={sentence['ratio']} flush={info['first_flush_emitted']}\n"
                          f"   REF: {ref_text}\n   GOT: {got}", flush=True)
            summary.append({"mode": mode, "repeat": repeat, "totals": record["totals"]})
    se.append_jsonl({"kind": "g0_giam_repro", "config": args.config, "gap_ms": args.gap, "turns": args.turns, "machine": env.machine, "rows": summary})
    ls.evaluate = original
    env.close()


def main_cli() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("threads")
    p.add_argument("--config", choices=("full", "sim4"), default="full")
    p.add_argument("--n", type=int, default=2000)
    g = sub.add_parser("giam")
    g.add_argument("--config", choices=("full", "sim4"), default="full")
    g.add_argument("--modes", default="p1,p1b,p2")
    g.add_argument("--gap", type=int, default=1500)
    g.add_argument("--turns", type=int, default=12)
    g.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args()
    {"threads": cmd_threads, "giam": cmd_giam}[args.command](args)


if __name__ == "__main__":
    main_cli()
