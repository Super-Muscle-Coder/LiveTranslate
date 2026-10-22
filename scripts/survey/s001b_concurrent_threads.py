"""S-001b Viec 5: ASR (Zipformer-vi) and MT (envit5) at the same time in one process, thread splits on simulated core sets.

  python s001b_concurrent_threads.py all                      # parent: 24 default configs, resumes
  python s001b_concurrent_threads.py repeat                   # optional: (3,2) x2 more per set (6 runs)
  python s001b_concurrent_threads.py child ASR MT SET VARIANT RUN_TAG   # one config (prints JSON row)

Same load as S-001 bench_concurrent (ASR re-decodes growing windows of a looped 30 s clip; MT translates sentences
alternating en->vi / vi->en), 60 s per config. Thread totals above the core set are deliberate (overload simulation).
S-001 files are untouched: the core sets come from s001b_common, the loop is re-implemented here.
"""
import json
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s001b_common as B  # noqa: E402
import bench_asr as BA  # noqa: E402
import bench_mt as BM  # noqa: E402
from sentences import EN, TEXT_SOURCE, VI  # noqa: E402

C = B.C
OUT = B.RESULTS / "s001b_concurrent_threads.jsonl"
BEST = B.RESULTS / "s001b_best_variant.json"
SETS_ORDER = ["P2HT", "P4", "E4"]
PAIRS = [(1, 1), (1, 2), (1, 3), (2, 1), (3, 1), (2, 2), (3, 2), (4, 2)]
VARIANT_ENV = {"default": {}, "OMP_WAIT_POLICY=PASSIVE": {"OMP_WAIT_POLICY": "PASSIVE"},
               "KMP_BLOCKTIME=0": {"KMP_BLOCKTIME": "0"}}
DURATION_S = 60
LAST_SENTENCE_WAIT_S = 90
LOW_SAMPLE_MIN = 10
WINDOWS = [1, 2, 4, 6, 8]
KEY = ("affinity_set", "asr_threads", "mt_threads", "env_variant", "run_tag")


def child(asr_th, mt_th, set_name, variant, run_tag):
    cpus = B.apply_affinity(set_name)
    baseline, noisy = B.baseline_cpu()
    base = B.common_fields(set_name, cpus, asr_th + mt_th, baseline, noisy)
    base.update(asr_model="zipformer_vi", mt_model="envit5", asr_threads=asr_th, mt_threads=mt_th,
                total_threads=asr_th + mt_th, env_variant=variant, run_tag=run_tag, variant_applicable=True,
                env_seen_by_child={k: os.environ.get(k) for k in ("OMP_WAIT_POLICY", "KMP_BLOCKTIME")},
                audio_source="vendor_test_wavs", text_source=TEXT_SOURCE,
                duration_seconds=DURATION_S, cooldown_seconds=C.COOLDOWN_S)
    spec = BA.MODELS["zipformer_vi"]
    t0 = time.perf_counter()
    asr = BA.build(spec, asr_th)
    mt = BM.Engine("envit5", "en-vi", mt_th)
    load_s = time.perf_counter() - t0
    wavs = C.load_wavs(sorted((spec["dir"] / "test_wavs").glob("*.wav")))
    clip, loops = C.build_clip(wavs, 30)
    asr_rtf, asr_sec, mt_sec = [], [], []
    stop = threading.Event()
    go = threading.Barrier(3)

    def asr_loop():
        f = BA.decode_fn(spec, asr)
        f(clip[: 2 * C.SR])  # warmup
        go.wait()
        i = 0
        while not stop.is_set():
            w = WINDOWS[i % len(WINDOWS)]
            dt, _, _ = f(clip[: w * C.SR])
            asr_rtf.append(dt / w)
            asr_sec.append(dt)
            i += 1

    def mt_loop():
        mt.translate(EN[0])  # warmup
        go.wait()
        i = 0
        while not stop.is_set():
            if i % 2 == 0:
                text, mt.direction = EN[(i // 2) % 30], "en-vi"
            else:
                text, mt.direction = VI[(i // 2) % 30], "vi-en"
            t = time.perf_counter()
            mt.translate(text)
            mt_sec.append(time.perf_counter() - t)
            i += 1

    ta, tm = threading.Thread(target=asr_loop), threading.Thread(target=mt_loop)
    ta.start()
    tm.start()
    go.wait()
    s0 = B.cpu_times_snapshot()
    t_start = time.perf_counter()
    while time.perf_counter() - t_start < DURATION_S:
        time.sleep(0.5)
    stop.set()
    s1 = B.cpu_times_snapshot()  # CPU window = the 60 s measurement window, before waiting for last sentences
    ta.join()
    tm.join(timeout=LAST_SENTENCE_WAIT_S)
    ta_wait = ta.is_alive()
    mt_unfinished = tm.is_alive()
    n_mt = len(mt_sec)
    low = n_mt < LOW_SAMPLE_MIN
    mt_stats = C.stats(mt_sec)
    if low:
        mt_stats = {"median": None, "p95": None, "min": min(mt_sec) if mt_sec else None,
                    "max": max(mt_sec) if mt_sec else None, "n": n_mt}
    return {**base, "status": "ok", "model_load_seconds": round(load_s, 3), "audio_loop_count": loops,
            "asr_decodes": len(asr_rtf), "asr_rtf_stats": C.stats(asr_rtf),
            "asr_decode_seconds_stats": C.stats(asr_sec), "mt_sentences": n_mt,
            "mt_sentence_seconds_stats": mt_stats, "low_sample": low, "mt_unfinished_after_wait": mt_unfinished,
            "asr_unfinished_after_wait": ta_wait, **B.cpu_stats(s0, s1),
            "cpu_over_wall_window": f"{DURATION_S} s measurement window (no model load, no warm-up)",
            "rss_peak_mb": C.peak_rss_mb(), "asr_rtf_series": [round(x, 4) for x in asr_rtf],
            "mt_seconds_series": [round(x, 4) for x in mt_sec],
            "av_present": bool(C.av_processes()), "av_processes": C.av_processes(),
            "torch_imported": "torch" in sys.modules}


def best_variants():
    if not BEST.exists():
        return {}
    d = json.loads(BEST.read_text(encoding="utf-8"))["sets"]
    return {s: v.get("best_variant") for s, v in d.items()}


def configs(repeat=False):
    if repeat:
        for tag in ("rep2", "rep3"):
            for s in SETS_ORDER:
                yield s, 3, 2, "default", tag
        return
    for a, m in PAIRS:  # ASR 1-thread pairs first (plan order)
        for s in SETS_ORDER:
            yield s, a, m, "default", "run1"
    # best_variant step: skip every set whose best_variant is "default" (or missing)
    bv = best_variants()
    for s in SETS_ORDER:
        v = bv.get(s)
        if v and v != "default":
            for a, m in PAIRS:
                yield s, a, m, v, "run1"


def parent(repeat=False):
    done = B.done_keys(OUT, KEY)
    todo = [c for c in configs(repeat) if c not in done]
    bv = best_variants()
    B.log(f"concurrent: {len(todo)} configs to run, {len(done)} already ok; best_variant={bv}"
          + ("" if any(v not in (None, "default") for v in bv.values()) else " (no non-default variant to measure)"))
    first = True
    for i, (s, a, m, v, tag) in enumerate(todo, 1):
        if not first:
            time.sleep(C.COOLDOWN_S)
        first = False
        row = None
        for attempt in (1, 2):
            try:
                row = B.run_child_env([__file__, "child", str(a), str(m), s, v, tag], env=VARIANT_ENV[v],
                                      timeout=900)
                break
            except Exception as e:  # noqa: BLE001
                B.log(f"  attempt {attempt} failed: {str(e)[:300]}")
        if row is None:
            row = {"session": B.SESSION, "affinity_set": s, "asr_threads": a, "mt_threads": m, "env_variant": v,
                   "run_tag": tag, "variant_applicable": True, "status": "failed", "error": "child failed twice"}
        C.append_jsonl(OUT, [row])
        B.log(f"[{i}/{len(todo)}] {s} asr={a} mt={m} {v} {tag} status={row['status']} "
              f"mt_n={row.get('mt_sentences')} mt_med={row.get('mt_sentence_seconds_stats', {}).get('median')} "
              f"asr_rtf_med={row.get('asr_rtf_stats', {}).get('median')} cpu/wall={row.get('cpu_over_wall')} "
              f"noisy={row.get('noisy_baseline')} low={row.get('low_sample')}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "child":
        print(json.dumps(child(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6]),
                         ensure_ascii=False))
    elif cmd == "repeat":
        parent(repeat=True)
    else:
        parent()
