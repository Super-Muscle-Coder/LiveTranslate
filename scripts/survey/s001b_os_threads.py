"""S-001b Viec 4a: OS thread count of the sherpa-onnx process vs num_threads (numbers only, no conclusion).

  python s001b_os_threads.py            # parent: 2 models x num_threads 1..4, one child process each
  python s001b_os_threads.py child MODEL THREADS

Records psutil.Process().num_threads() before build, after build, after one decode, plus cpu_over_wall of that decode.
No core-set simulation (full machine); not a timing benchmark.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s001b_common as B  # noqa: E402
import bench_asr as A  # noqa: E402

C = B.C
OUT = B.RESULTS / "s001b_os_threads.json"
MODELS = ["zipformer_vi", "parakeet_tdt_0.6b_v2"]
THREADS = [1, 2, 3, 4]
DURATION_S = 10


def child(model, threads):
    import psutil
    spec = A.MODELS[model]
    p = psutil.Process()
    before = p.num_threads()
    rec = A.build(spec, threads)
    after_build = p.num_threads()
    wavs = C.load_wavs([q for q in sorted((spec["dir"] / "test_wavs").glob("*.wav")) if "8k" not in q.name])
    clip, _ = C.build_clip(wavs, DURATION_S)
    f = A.decode_fn(spec, rec)
    s0 = B.cpu_times_snapshot()
    dt, nchar, _ = f(clip)
    s1 = B.cpu_times_snapshot()
    return {"model": model, "num_threads": threads, "os_threads_before_build": before,
            "os_threads_after_build": after_build, "os_threads_after_decode": p.num_threads(),
            "decode_seconds": round(dt, 4), "rtf": round(dt / DURATION_S, 4), "text_chars": nchar,
            **B.cpu_stats(s0, s1), "audio_source": "vendor_test_wavs", "affinity_set": "none (all logical CPUs)",
            "core_limit_simulated": False, "logical_cpus_in_machine": psutil.cpu_count(),
            "torch_imported": "torch" in sys.modules}


def parent():
    rows = []
    for m in MODELS:
        for t in THREADS:
            B.log(f"os_threads {m} t={t}")
            rows.append(B.run_child_env([__file__, "child", m, str(t)]))
    doc = {"session": "S-001b-2", "recorded_at": C.datetime.datetime.now().astimezone().isoformat(),
           "sherpa_onnx": C._v("sherpa-onnx"), "note": "numbers only; one decode of a 10 s clip per config, no warm-up",
           "rows": rows}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        print(r["model"], r["num_threads"], r["os_threads_before_build"], r["os_threads_after_build"],
              r["os_threads_after_decode"], r["cpu_over_wall"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        print(json.dumps(child(sys.argv[2], int(sys.argv[3])), ensure_ascii=False))
    else:
        parent()
