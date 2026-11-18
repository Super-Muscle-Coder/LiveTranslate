"""D-1 probe (not a test): one real calibration with per-pass raw numbers and system CPU sampled alongside.

Run: engine\\.venv\\Scripts\\python results\\engine\\d1_probe.py <label> [--engine-clips]
Needs LT_PACKS_DIR / LT_MODELS_DIR. Writes results/engine/d1_probe_<label>.json. Touches nothing outside a temp data root.
Does not modify engine code: it wraps TranslateLiveService._measure_clip from outside to record each pass.
--engine-clips uses engine/calibration/*.wav (what the product uses) instead of the test-spliced clips.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ENGINE = REPO / "engine"
sys.path.insert(0, str(ENGINE))
sys.path.insert(0, str(ENGINE / "tests" / "e2e"))

import main as engine_main  # noqa: E402
from machine_support import context_with_calibration_dir, make_calibration_dir  # noqa: E402
from test_replay_e2e import PACKS  # noqa: E402
from workflows.translate_live.services import TranslateLiveService  # noqa: E402


class _FT(ctypes.Structure):
    _fields_ = [("lo", ctypes.c_uint32), ("hi", ctypes.c_uint32)]


def _times():
    idle, kern, user = _FT(), _FT(), _FT()
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
    f = lambda t: (t.hi << 32) | t.lo
    return f(idle), f(kern) + f(user)  # kernel time includes idle


def main() -> None:
    label = sys.argv[1]
    use_engine_clips = "--engine-clips" in sys.argv
    packs_dir, models = os.environ["LT_PACKS_DIR"], os.environ["LT_MODELS_DIR"]
    root = Path(tempfile.mkdtemp(prefix="d1_probe_")) / "data_root"
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(root))
    Path(config.log_dir).mkdir(parents=True)
    event_log = engine_main.build_event_log(config)
    context = engine_main.EngineContext(config=config, event_log=event_log)
    if not use_engine_clips:
        context = context_with_calibration_dir(context, make_calibration_dir(models, root.parent / "calibration"))
    routers = engine_main.build_web_routers(context)
    for pack in PACKS:
        label_code, body = routers["manage_packs"].import_pack_http({"archive_path": str(Path(packs_dir) / f"{pack}-1.0.0.zip")})
        assert label_code == 200, body

    passes, stamps = [], []
    original = TranslateLiveService._measure_clip

    def wrapped(self, plan, tuning, *, warm_up=True):
        began, cpu0 = time.perf_counter(), time.process_time()
        result = original(self, plan, tuning, warm_up=warm_up)
        passes.append({"language": plan[0].language, "warm_up": warm_up, "wall_s": round(time.perf_counter() - began, 2),
                       "own_cpu_s_time_process": round(time.process_time() - cpu0, 2), **result})
        return result

    TranslateLiveService._measure_clip = wrapped
    sentences = []
    original_final = TranslateLiveService._clip_final

    def wrapped_final(self, run, segment):
        sentences.append({"pass_clip_index": len(passes), "end_stream_ms": segment["end_stream_ms"],
                          "arrived_ms": round((time.monotonic() - run.started) * 1000), "chars": len(segment["text"].strip())})
        return original_final(self, run, segment)

    TranslateLiveService._clip_final = wrapped_final
    samples, stop = [], threading.Event()

    def sampler():
        i0, t0 = _times()
        while not stop.wait(2.0):
            i1, t1 = _times()
            samples.append(round(100 * (1 - (i1 - i0) / max(1, t1 - t0)), 1))
            i0, t0 = i1, t1

    threading.Thread(target=sampler, daemon=True).start()
    began = time.perf_counter()
    code, result = routers["translate_live"].run_calibration({"tuning": {
        "asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}})
    wall = time.perf_counter() - began
    stop.set()
    out = {"label": label, "clips": "engine" if use_engine_clips else "test_spliced", "code": code, "wall_s": round(wall, 1),
           "result": result, "passes": passes, "sentences": sentences, "system_cpu_pct_every_2s": samples,
           "system_cpu_mean": round(sum(samples) / max(1, len(samples)), 1), "threads_at_end": threading.active_count()}
    (REPO / "results" / "engine" / f"d1_probe_{label}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("label", "clips", "code", "wall_s", "system_cpu_mean")}))
    for p in passes:
        print(p)
    event_log.close()


if __name__ == "__main__":
    main()
