"""S-001b Viec 3 (phan A): ASR speed vs num_threads on five simulated core sets, with CPU time.

  python s001b_asr_threads.py all [model ...]         # parent: resumes (skips configs already status ok)
  python s001b_asr_threads.py child MODEL SET THREADS  # one config (prints JSON row on stdout)
  python s001b_asr_threads.py smoke                    # one short in-process check of the cpu_over_wall fields

Audio = vendor test_wavs only; 10 s clips. Measured window = the 10 timed runs only (no warm-up, no model load).
Thread counts above the core set are deliberate (simulated overload).
"""
import gc
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s001b_common as B  # noqa: E402
import bench_asr as A  # noqa: E402

C = B.C
OUT = B.RESULTS / "s001b_asr_threads.jsonl"
DURATION_S = 10
RUNS, WARMUP = A.RUNS, A.WARMUP
PLAN = {
    "zipformer_vi": {"P2": [1, 2, 3, 4], "P2HT": [1, 2, 3, 4, 6], "P4": [1, 2, 3, 4, 5, 6],
                     "P4HT": [1, 2, 4, 6, 8, 10], "E4": [1, 2, 3, 4, 5, 6]},
    "parakeet_tdt_0.6b_v2": {"P4": [1, 2, 3, 4, 6], "E4": [1, 2, 3, 4, 6]},
}
BIG = {"parakeet_tdt_0.6b_v2"}
KEY = ("model", "affinity_set", "num_threads", "spin_disabled")


def measure(spec, set_name, threads, model):
    cpus = B.apply_affinity(set_name)
    baseline, noisy = B.baseline_cpu()
    base = B.common_fields(set_name, cpus, threads, baseline, noisy)
    base.update(model=model, audio_source="vendor_test_wavs", language=spec["lang"], kind="decode",
                audio_seconds=DURATION_S, warmup_runs=WARMUP, runs=RUNS,
                cooldown_seconds=C.COOLDOWN_BIG_S if model in BIG else C.COOLDOWN_S)
    t0 = time.perf_counter()
    try:
        rec = A.build(spec, threads)
    except Exception as e:  # noqa: BLE001
        return {**base, "status": "load_failed", "error": repr(e)[:500]}
    load_s = time.perf_counter() - t0
    wavs = C.load_wavs([p for p in sorted((spec["dir"] / "test_wavs").glob("*.wav")) if "8k" not in p.name])
    clip, loops = C.build_clip(wavs, DURATION_S)
    f = A.decode_fn(spec, rec)
    for _ in range(WARMUP):
        f(clip)
    secs, nchar = [], 0
    s0 = B.cpu_times_snapshot()
    for _ in range(RUNS):
        dt, nchar, _ = f(clip)
        secs.append(dt)
    s1 = B.cpu_times_snapshot()
    row = {**base, "status": "ok", "audio_loop_count": loops, "n_wavs_in_pack": len(wavs),
           "decode_seconds": [round(x, 4) for x in secs], "rtf": [round(x / DURATION_S, 4) for x in secs],
           "rtf_stats": C.stats([x / DURATION_S for x in secs]), "decode_seconds_stats": C.stats(secs),
           "text_chars_last": nchar, "load_seconds": round(load_s, 3), **B.cpu_stats(s0, s1),
           "rss_peak_mb": C.peak_rss_mb(), "torch_imported": "torch" in sys.modules,
           "cpu_over_wall_window": "10 timed runs only"}
    del f, rec
    gc.collect()
    return row


def child(model, set_name, threads):
    return measure(A.MODELS[model], set_name, threads, model)


def smoke():
    row = measure(A.MODELS["zipformer_vi"], "P2", 2, "zipformer_vi")
    keep = ("status", "affinity_set", "affinity_cpus", "num_threads", "cpu_seconds_total", "wall_seconds_total",
            "cpu_over_wall", "logical_cpus_available", "physical_cores_in_set", "torch_imported")
    return {k: row.get(k) for k in keep} | {"rtf_median": row.get("rtf_stats", {}).get("median")}


def sane(row):
    """Stop-and-report check: cpu_over_wall must be in [0.1, threads_available + 1]."""
    v = row.get("cpu_over_wall")
    return v is not None and 0.1 <= v <= row["logical_cpus_available"] + 1


def configs(only):
    for model, sets in PLAN.items():
        if only and model not in only:
            continue
        for set_name, ths in sets.items():
            for th in ths:
                yield model, set_name, th


def parent(only):
    done = B.done_keys(OUT, KEY)
    todo = [c for c in configs(only) if (c[0], c[1], c[2], False) not in done]
    B.log(f"asr_threads: {len(todo)} configs to run, {len(done)} already ok")
    first = True
    prev_big = None
    for i, (model, set_name, th) in enumerate(todo, 1):
        if prev_big is not None:
            time.sleep(C.COOLDOWN_BIG_S if prev_big else C.COOLDOWN_S)
        prev_big = model in BIG
        row = None
        for attempt in (1, 2):
            try:
                row = B.run_child_env([__file__, "child", model, set_name, str(th)])
                break
            except Exception as e:  # noqa: BLE001
                B.log(f"  attempt {attempt} failed: {str(e)[:300]}")
        if row is None:
            row = {"session": B.SESSION, "model": model, "affinity_set": set_name, "num_threads": th,
                   "spin_disabled": False, "status": "failed", "error": "child failed twice"}
        row.setdefault("spin_disabled", False)
        B.C.append_jsonl(OUT, [row])
        B.log(f"[{i}/{len(todo)}] {model} {set_name} t={th} status={row['status']} "
              f"rtf_med={row.get('rtf_stats', {}).get('median')} cpu/wall={row.get('cpu_over_wall')} "
              f"noisy={row.get('noisy_baseline')}")
        if first and row["status"] == "ok" and not sane(row):
            B.log("STOP: cpu_over_wall outside [0.1, available+1] on first config; reporting instead of continuing")
            sys.exit(3)
        first = False


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "child":
        print(json.dumps(child(sys.argv[2], sys.argv[3], int(sys.argv[4])), ensure_ascii=False))
    elif cmd == "smoke":
        print(json.dumps(smoke(), ensure_ascii=False))
    else:
        parent(set(sys.argv[2:]))
