"""S-015 item 7: re-time one configuration per model on a quiet machine, vi->en only, 3 repeats.

  survey python -I scripts/survey_review/retime.py --model madlad3b|nllb13b|envit5 --out <json>

madlad3b / nllb13b: core_baseline.CoreTranslator (the S-013 translate path), beam 1, 2 threads.
envit5: run_envit5.Envit5Translator (engine-equivalent path), greedy, 2 threads.
Each repeat = a full pass over the 170 vi sentences, one sentence at a time, after one discarded warm-up sentence per
pass-set (cold start). Two clocks recorded for every sentence: time.monotonic_ns (what S-013 uses; ~15.6 ms resolution on
Windows) and time.perf_counter_ns. Reports p50/p95 per repeat for both clocks, first sentence excluded (as text-score does).
A machine snapshot (CPU % over 3 s and the busiest processes) is taken before the model is loaded and after the last pass.
"""
import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "core_survey"))
sys.path.insert(0, str(HERE))
import core_baseline as cb  # noqa: E402
import run_envit5 as re5  # noqa: E402


def snapshot():
    import psutil
    procs = list(psutil.process_iter(["pid", "name"]))
    for p in procs:
        try:
            p.cpu_percent(None)
        except psutil.Error:
            pass
    total = psutil.cpu_percent(interval=3.0)
    top = []
    for p in procs:
        try:
            top.append((p.cpu_percent(None), p.info["name"], p.memory_info().rss // 2**20))
        except psutil.Error:
            pass
    top.sort(reverse=True)
    vm = psutil.virtual_memory()
    return {"system_cpu_percent_3s": total, "ram_used_mb": int(vm.used / 2**20), "ram_available_mb": int(vm.available / 2**20),
            "top_processes_cpu_percent_rss_mb": [list(t) for t in top[:8]]}


def pct(values, q):
    s = sorted(values)
    k = (len(s) - 1) * q
    lo = int(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=3)
    a = ap.parse_args()
    rows = cb.load_sentences(str(Path(cb.CFG["work_dir"]) / "eval_sentences.jsonl"))
    sents = [r["text"] for r in cb.select_sentences(rows, "vi", "en")]
    rec = {"model": a.model, "direction": "vi:en", "threads": 2, "n_sentences": len(sents),
           "clock_info": {"monotonic_resolution_s": time.get_clock_info("monotonic").resolution,
                          "perf_counter_resolution_s": time.get_clock_info("perf_counter").resolution},
           "snapshot_before": snapshot()}
    t0 = time.monotonic_ns()
    if a.model == "envit5":
        beam, tr = 1, re5.Envit5Translator(re5.MODEL_DIR, 2, 1)
        rec["config"] = "envit5 greedy t2"
    else:
        m = cb.CFG["models"][a.model]
        beam = 1
        tr = cb.CoreTranslator(str(Path(cb.CFG["models_root"]) / m["ct2_name"]), str(Path(cb.CFG["models_root"]) / m["model_name"]),
                               cb.family_from_config(m["family"]), 2, beam)
        tr.verify_prefix_tokens()
        rec["config"] = f"{a.model} beam1 t2"
    rec["load_ms"] = int((time.monotonic_ns() - t0) / 1e6)
    tr.translate(cb.CFG["warmup_text"], "vi", "en")  # cold start
    rec["repeats"] = []
    outputs = []
    for r in range(a.repeats):
        mono, perf, hyp = [], [], []
        for text in sents:
            m0, p0 = time.monotonic_ns(), time.perf_counter_ns()
            h = tr.translate(text, "vi", "en")
            p1, m1 = time.perf_counter_ns(), time.monotonic_ns()
            mono.append((m1 - m0) / 1e6)
            perf.append((p1 - p0) / 1e6)
            hyp.append(h)
        outputs.append(hyp)
        rec["repeats"].append({
            "repeat": r + 1,
            "monotonic_ms_p50": round(statistics.median(mono[1:]), 1), "monotonic_ms_p95": round(pct(mono[1:], 0.95), 1),
            "perf_ms_p50": round(statistics.median(perf[1:]), 1), "perf_ms_p95": round(pct(perf[1:], 0.95), 1),
            "perf_ms_mean": round(statistics.fmean(perf[1:]), 1), "perf_ms_max": round(max(perf[1:]), 1)})
        print(json.dumps(rec["repeats"][-1]), flush=True)
    rec["outputs_identical_across_repeats"] = all(o == outputs[0] for o in outputs)
    rec["peak_working_set_mb"] = cb.peak_working_set_mb()
    rec["snapshot_after"] = snapshot()
    Path(a.out).write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
