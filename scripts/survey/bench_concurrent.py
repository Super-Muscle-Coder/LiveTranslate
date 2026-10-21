"""S-001 Viec 6: ASR (Zipformer-vi) and MT (envit5) running at the same time in one process.

  python bench_concurrent.py all
  python bench_concurrent.py child ASR_THREADS MT_THREADS SET

ASR thread re-decodes growing windows (1,2,4,6,8 s) of a looped 30 s clip continuously;
MT thread translates the 30+30 agent-written sentences one by one, alternating en->vi / vi->en.
Total threads above the number of cores in a 4-core set is deliberate (overload simulation).
"""
import json
import sys
import threading
import time
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).parent))
import bench_asr as BA  # noqa: E402
import bench_mt as BM  # noqa: E402
import survey_common as C  # noqa: E402
from sentences import EN, TEXT_SOURCE, VI  # noqa: E402

OUT = C.RESULTS / "s001_concurrent.jsonl"
CONFIGS = [(2, 1), (3, 1), (3, 2), (4, 2)]
SETS = ["E4", "P4", "full"]
DURATION_S = 60
WINDOWS = [1, 2, 4, 6, 8]


def child(asr_th, mt_th, set_name):
    cpus = C.apply_affinity(set_name)
    baseline, noisy = C.baseline_cpu()
    base = C.common_fields(set_name, cpus, asr_th + mt_th, baseline, noisy)
    base.update(asr_model="zipformer_vi", mt_model="envit5", asr_threads=asr_th, mt_threads=mt_th,
                total_threads=asr_th + mt_th, audio_source="vendor_test_wavs", text_source=TEXT_SOURCE,
                duration_seconds=DURATION_S, cooldown_seconds=C.COOLDOWN_S)
    spec = BA.MODELS["zipformer_vi"]
    t0 = time.perf_counter()
    asr = BA.build(spec, asr_th)
    mt_fwd = BM.Engine("envit5", "en-vi", mt_th)
    mt_bwd = mt_fwd  # envit5 is one model; direction only changes the "en: "/"vi: " prefix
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
        mt_fwd.translate(EN[0])  # warmup
        go.wait()
        i = 0
        while not stop.is_set():
            if i % 2 == 0:
                eng, text = mt_fwd, EN[(i // 2) % 30]
            else:
                eng, text = mt_bwd, VI[(i // 2) % 30]
            eng.direction = "en-vi" if i % 2 == 0 else "vi-en"
            t = time.perf_counter()
            eng.translate(text)
            mt_sec.append(time.perf_counter() - t)
            i += 1

    ta, tm = threading.Thread(target=asr_loop), threading.Thread(target=mt_loop)
    ta.start()
    tm.start()
    go.wait()
    proc = psutil.Process()
    proc.cpu_percent(None)
    cpu_samples = []
    t_start = time.perf_counter()
    while time.perf_counter() - t_start < DURATION_S:
        time.sleep(1)
        cpu_samples.append(proc.cpu_percent(None))
    stop.set()
    ta.join()
    tm.join()
    return {**base, "status": "ok", "model_load_seconds": round(load_s, 3), "audio_loop_count": loops,
            "asr_decodes": len(asr_rtf), "asr_rtf_stats": C.stats(asr_rtf),
            "asr_decode_seconds_stats": C.stats(asr_sec), "mt_sentences": len(mt_sec),
            "mt_sentence_seconds_stats": C.stats(mt_sec),
            "process_cpu_pct_of_one_core_stats": C.stats(cpu_samples),
            "process_cpu_pct_of_affinity_set_stats": C.stats([x / len(cpus) for x in cpu_samples]),
            "rss_peak_mb": C.peak_rss_mb(), "asr_rtf_series": [round(x, 4) for x in asr_rtf],
            "mt_seconds_series": [round(x, 4) for x in mt_sec],
            "av_present": bool(C.av_processes()), "av_processes": C.av_processes()}


def done_keys():
    keys = set()
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("status") == "ok":
                keys.add((r["affinity_set"], r["asr_threads"], r["mt_threads"]))
    return keys


def parent():
    done = done_keys()  # resume: configs already recorded with status ok are skipped
    first = True
    for set_name in SETS:
        for a, m in CONFIGS:
            if (set_name, a, m) in done:
                print("skip (already recorded)", set_name, a, m, flush=True)
                continue
            if not first:
                time.sleep(C.COOLDOWN_S)
            first = False
            row = C.run_child([__file__, "child", str(a), str(m), set_name])
            C.append_jsonl(OUT, [row])
            print(set_name, a, m, row["status"], row["asr_rtf_stats"].get("median"), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "child":
        print(json.dumps(child(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]), ensure_ascii=False))
    else:
        parent()
