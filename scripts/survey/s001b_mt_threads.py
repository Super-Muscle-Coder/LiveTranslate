"""S-001b Viec 4: MT (envit5 vi-en, CT2 int8, greedy) speed vs intra_threads on simulated core sets, with CPU time.

  python s001b_mt_threads.py all        # parent: resumes (skips configs already status ok), then writes best_variant
  python s001b_mt_threads.py child SET THREADS ENV_VARIANT   # one config (prints JSON row)
  python s001b_mt_threads.py best       # (re)write s001b_best_variant.json from the JSONL

Env variants are applied through the child's `env` BEFORE ctranslate2 is imported. Thread counts above the core set
are deliberate (simulated overload). Sentences are agent-written (sentences.py), speed only.
"""
import gc
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s001b_common as B  # noqa: E402
import bench_mt as M  # noqa: E402
from sentences import TEXT_SOURCE, VI  # noqa: E402

C = B.C
OUT = B.RESULTS / "s001b_mt_threads.jsonl"
BEST = B.RESULTS / "s001b_best_variant.json"
SPIN = B.RESULTS / "s001b_spin_api_check.json"
SETS_ORDER = ["P2HT", "P4", "E4"]
DEFAULT_THREADS = [1, 2, 3, 4, 6]
VARIANT_THREADS = [2, 4, 6]
VARIANT_ENV = {"default": {}, "OMP_WAIT_POLICY=PASSIVE": {"OMP_WAIT_POLICY": "PASSIVE"},
               "KMP_BLOCKTIME=0": {"KMP_BLOCKTIME": "0"}}
MODEL, DIRECTION = "envit5", "vi-en"
RUNS, WARMUP = M.RUNS, M.WARMUP
KEY = ("affinity_set", "num_threads", "env_variant")


def baseline_with_wait():
    """Same rule as B.baseline_cpu (<=10%, wait up to 120 s) but also reports seconds spent waiting."""
    t0 = time.monotonic()
    mean, noisy = B.baseline_cpu()
    return mean, noisy, round(time.monotonic() - t0, 1)


def applicable_variants():
    names = json.loads(SPIN.read_text(encoding="utf-8"))["ct2_env_variants_applicable"]
    return [v for v in VARIANT_ENV if v != "default" and v.split("=")[0] in names]


def child(set_name, threads, env_variant):
    cpus = B.apply_affinity(set_name)
    baseline, noisy, waited = baseline_with_wait()
    base = B.common_fields(set_name, cpus, threads, baseline, noisy)
    env_seen = {k: os.environ.get(k) for k in ("OMP_WAIT_POLICY", "KMP_BLOCKTIME")}
    base.update(model=MODEL, direction=DIRECTION, text_source=TEXT_SOURCE, decoding="greedy beam_size=1",
                env_variant=env_variant, variant_applicable=True, env_seen_by_child=env_seen,
                baseline_wait_seconds=waited, cooldown_seconds=C.COOLDOWN_S)
    t0 = time.perf_counter()
    try:
        eng = M.Engine(MODEL, DIRECTION, threads)
        eng.translate(VI[0])
    except Exception as e:  # noqa: BLE001
        return {**base, "status": "load_failed", "error": repr(e)[:500]}
    load_s = time.perf_counter() - t0
    import psutil
    os_threads = psutil.Process().num_threads()
    per_sentence, pass_totals, out_tokens, empties, errors = [], [], [], 0, 0
    s0 = s1 = None
    for rep in range(WARMUP + RUNS):
        if rep == WARMUP:
            s0 = B.cpu_times_snapshot()
        tot0 = time.perf_counter()
        for s in VI:
            t = time.perf_counter()
            try:
                out, ntok = eng.translate(s)
            except Exception:  # noqa: BLE001
                errors += 1 if rep >= WARMUP else 0
                continue
            dt = time.perf_counter() - t
            if rep >= WARMUP:
                per_sentence.append(dt)
                out_tokens.append(ntok)
                empties += 0 if out.strip() else 1
        if rep >= WARMUP:
            pass_totals.append(time.perf_counter() - tot0)
    s1 = B.cpu_times_snapshot()
    row = {**base, "status": "ok", "sentences": len(VI), "warmup_passes": WARMUP, "passes": RUNS,
           "per_sentence_seconds_stats": C.stats(per_sentence), "pass_total_stats": C.stats(pass_totals),
           "pass_total_seconds": [round(x, 4) for x in pass_totals],
           "per_sentence_seconds": [round(x, 4) for x in per_sentence],
           "out_tokens_total": sum(out_tokens), "empty_outputs": empties, "errors": errors,
           "load_seconds": round(load_s, 3), "os_threads_after_build": os_threads, **B.cpu_stats(s0, s1),
           "cpu_over_wall_window": "timed passes only (no warm-up, no model load)",
           "rss_peak_mb": C.peak_rss_mb(), "torch_imported": "torch" in sys.modules}
    del eng
    gc.collect()
    return row


def sane(row):
    v = row.get("cpu_over_wall")
    return v is not None and 0.1 <= v <= row["logical_cpus_available"] + 1


def configs(variants):
    for s in SETS_ORDER:
        for t in DEFAULT_THREADS:
            yield s, t, "default"
    for v in variants:
        for s in SETS_ORDER:
            for t in VARIANT_THREADS:
                yield s, t, v


def parent():
    variants = applicable_variants()
    if not variants and not any(json.loads(l).get("status") == "variant_not_applicable"
                                for l in (OUT.read_text(encoding="utf-8").splitlines() if OUT.exists() else [])):
        C.append_jsonl(OUT, [{"session": B.SESSION, "status": "variant_not_applicable", "variant_applicable": False,
                              "reason": "ct2_env_variants_applicable is empty in s001b_spin_api_check.json"}])
    done = B.done_keys(OUT, KEY)
    todo = [c for c in configs(variants) if c not in done]
    B.log(f"mt_threads: {len(todo)} configs to run, {len(done)} already ok; variants={variants}")
    first = True
    for i, (s, t, v) in enumerate(todo, 1):
        if not first:
            time.sleep(C.COOLDOWN_S)
        row = None
        for attempt in (1, 2):
            try:
                row = B.run_child_env([__file__, "child", s, str(t), v], env=VARIANT_ENV[v])
                break
            except Exception as e:  # noqa: BLE001
                B.log(f"  attempt {attempt} failed: {str(e)[:300]}")
        if row is None:
            row = {"session": B.SESSION, "affinity_set": s, "num_threads": t, "env_variant": v,
                   "variant_applicable": True, "status": "failed", "error": "child failed twice"}
        C.append_jsonl(OUT, [row])
        B.log(f"[{i}/{len(todo)}] {s} t={t} {v} status={row['status']} "
              f"p95={row.get('per_sentence_seconds_stats', {}).get('p95')} "
              f"med={row.get('per_sentence_seconds_stats', {}).get('median')} cpu/wall={row.get('cpu_over_wall')} "
              f"noisy={row.get('noisy_baseline')} waited={row.get('baseline_wait_seconds')}")
        if first and row["status"] == "ok" and not sane(row):
            B.log("STOP: cpu_over_wall outside [0.1, available+1] on first config; reporting instead of continuing")
            sys.exit(3)
        first = False
    best()


def best():
    rows = [(n, json.loads(l)) for n, l in enumerate(OUT.read_text(encoding="utf-8").splitlines(), 1)]
    out = {"session": B.SESSION, "recorded_at": C.datetime.datetime.now().astimezone().isoformat(),
           "rule": "best_variant = variant (incl. default) with lowest per-sentence p95 at num_threads=2, per core set",
           "source_file": "results/survey/s001b_mt_threads.jsonl", "sets": {}}
    for s in SETS_ORDER:
        cand = [(n, r) for n, r in rows if r.get("status") == "ok" and r.get("affinity_set") == s
                and r.get("num_threads") == 2]
        cmp_ = [{"env_variant": r["env_variant"], "jsonl_line": n,
                 "p95": r["per_sentence_seconds_stats"]["p95"], "median": r["per_sentence_seconds_stats"]["median"],
                 "max": r["per_sentence_seconds_stats"]["max"], "cpu_over_wall": r["cpu_over_wall"],
                 "noisy_baseline": r["noisy_baseline"]} for n, r in cand]
        if not cmp_:
            out["sets"][s] = {"best_variant": None, "comparison": [], "note": "no ok row at num_threads=2"}
            continue
        win = min(cmp_, key=lambda x: x["p95"])
        out["sets"][s] = {"best_variant": win["env_variant"], "best_jsonl_line": win["jsonl_line"],
                          "comparison": cmp_}
    BEST.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    B.log("wrote " + str(BEST))
    print(json.dumps({k: v.get("best_variant") for k, v in out["sets"].items()}))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "child":
        print(json.dumps(child(sys.argv[2], int(sys.argv[3]), sys.argv[4]), ensure_ascii=False))
    elif cmd == "best":
        best()
    else:
        parent()
