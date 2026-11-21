"""S-024 step 4: re-measure horizon_small inference time and look for the reason S-022 (p95 106.9 ms, 64 words) and E-025
(p95 204-241 ms, 64 words) disagree. Machine must be quiet: background CPU is sampled before every configuration and recorded.

  <venv>\\python scripts\\punct_survey\\s024_timing.py --tag <survey|e025> [--quick]
Writes results/survey/s024_timing_<tag>_<UTC stamp>.json (never overwrites). Numbers only; nothing here is a verdict.

Per configuration: 200 calls, the first 20 dropped, p50/p95 of the other 180. Factors:
  W in {32, 64}; intra_op_num_threads in {1, 2};
  protocol "repeat" = S-022 style: 30 fixed windows (10 per language, ASR words, seed 20261121) cycled;
  protocol "fresh"  = E-025 style: a new window at every call, rotating vi/en/ru, from the reference text with punctuation stripped.
Session options: both S-022 and E-025 built the session through models.HorizonRunner -> make_session (intra=threads, inter=1,
ORT_SEQUENTIAL, log level 3); the script prints the options actually in force. Extra diagnostics (not asked, only to explain the gap):
per-call split into tokenization / session.run / rest, token counts per window, one window repeated, enable_mem_pattern off.
3 lanes: three Python threads calling back-to-back (W=64, fresh windows), on ONE shared session and on THREE separate sessions."""
import argparse
import ctypes
import datetime
import json
import os
import random
import re
import statistics
import sys
import threading
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT_DIR = HERE.parents[1] / "results" / "survey"
DATA = Path(r"E:\LiveTranslateData\datasets")
SEED = 20261121
CALLS = 200
DROP = 20
QUIET_PCT = 15.0
QUIET_WAIT_S = 90
BG_SAMPLES = 5


class _FT(ctypes.Structure):
    _fields_ = [("lo", ctypes.c_uint32), ("hi", ctypes.c_uint32)]


def _sys_times():
    idle, kern, user = _FT(), _FT(), _FT()
    ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
    v = lambda f: (f.hi << 32) | f.lo
    return v(idle), v(kern) + v(user)


def bg_cpu(n=BG_SAMPLES):
    out = []
    for _ in range(n):
        i0, t0 = _sys_times()
        time.sleep(1.0)
        i1, t1 = _sys_times()
        out.append(round(100.0 * (1 - (i1 - i0) / max(t1 - t0, 1)), 1))
    return out


def wait_quiet():
    t0 = time.monotonic()
    while True:
        s = bg_cpu()
        if statistics.mean(s) < QUIET_PCT or time.monotonic() - t0 > QUIET_WAIT_S:
            return s, statistics.mean(s) < QUIET_PCT


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


def summ(xs):
    return {"n": len(xs), "p50": round(statistics.median(xs), 1), "p95": round(pct(xs, 0.95), 1), "mean": round(statistics.mean(xs), 1),
            "max": round(max(xs), 1)}


def ref_words(lang):
    k = json.loads((DATA / f"v5dev-{lang}-longform-v3" / "answer_key.json").read_text(encoding="utf-8"))
    out = []
    for c in k["clips"]:
        for u in c["utterances"]:
            out += re.sub(r"[^\w\s]", "", u["reference_text"].lower()).split()
    return out


def asr_words(lang):
    from data_prep import build_clips
    return [w for c in build_clips(lang) for w in c["asr_words"]]


def repeat_windows(n_words, per_lang=10):
    rng = random.Random(SEED)
    out = []
    for lang in ("vi", "en", "ru"):
        words = asr_words(lang)
        starts = sorted(rng.sample(range(0, len(words) - n_words), per_lang))
        out += [words[s:s + n_words] for s in starts]
    return out


def fresh_windows(n_words, count, corpus):
    rng = random.Random(SEED + n_words)
    ws = []
    for i in range(count):
        c = corpus[("vi", "en", "ru")[i % 3]]
        s = rng.randrange(0, len(c) - n_words)
        ws.append(c[s:s + n_words])
    return ws


def time_calls(runner, windows):
    ts = []
    for w in windows:
        a = time.perf_counter()
        runner.predict_marks(w)
        ts.append((time.perf_counter() - a) * 1000)
    return ts


def decomposed(runner, windows):
    """per call: tokenization ms, session.run ms, total ms (the rest is post-processing)."""
    tok, run, tot, ntok = [], [], [], []
    for words in windows:
        a = time.perf_counter()
        text = " ".join(words)
        enc = runner.tok.encode(text, add_special_tokens=False)
        ids = [runner.cls_id] + enc.ids + [runner.sep_id]
        feeds = {"input_ids": np.array([ids], dtype=np.int64)}
        if "attention_mask" in runner.input_names:
            feeds["attention_mask"] = np.ones((1, len(ids)), dtype=np.int64)
        b = time.perf_counter()
        runner.sess.run(None, feeds)
        c = time.perf_counter()
        tok.append((b - a) * 1000)
        run.append((c - b) * 1000)
        ntok.append(len(ids))
    return tok, run, ntok


def options_in_force(runner):
    so = runner.sess.get_session_options()
    return {"intra_op_num_threads": so.intra_op_num_threads, "inter_op_num_threads": so.inter_op_num_threads,
            "execution_mode": str(so.execution_mode), "enable_mem_pattern": so.enable_mem_pattern,
            "enable_cpu_mem_arena": so.enable_cpu_mem_arena, "graph_optimization_level": str(so.graph_optimization_level),
            "log_severity_level": so.log_severity_level, "providers": runner.sess.get_providers()}


def lanes_test(make_runner, shared, windows_per_lane):
    r0 = make_runner()
    runners = [r0, r0, r0] if shared else [r0, make_runner(), make_runner()]
    allts = [[] for _ in range(3)]

    def lane(i):
        for w in windows_per_lane[i]:
            a = time.perf_counter()
            runners[i].predict_marks(w)
            allts[i].append((time.perf_counter() - a) * 1000)
    th = [threading.Thread(target=lane, args=(i,)) for i in range(3)]
    c0, w0 = time.process_time(), time.perf_counter()
    [t.start() for t in th]
    [t.join() for t in th]
    wall = time.perf_counter() - w0
    cpu = time.process_time() - c0
    flat = [x for l in allts for x in l[DROP:]]
    return {**summ(flat), "cpu_cores_used": round(cpu / wall, 2), "wall_s": round(wall, 1),
            "by_lane_p95": [round(pct(l[DROP:], 0.95), 1) for l in allts]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--quick", action="store_true", help="smoke test only (few calls); output file name gets _quick")
    a = ap.parse_args()
    import onnxruntime as ort
    import tokenizers
    from models import HorizonRunner
    calls, drop = (30, 5) if a.quick else (CALLS, DROP)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    corpus = {l: ref_words(l) for l in ("vi", "en", "ru")}
    res = {"tag": a.tag, "python": sys.version.split()[0], "numpy": np.__version__, "onnxruntime": ort.__version__,
           "tokenizers": tokenizers.__version__, "cpu": "i5-12450HX", "logical_cpus": os.cpu_count(),
           "calls": calls, "drop_first": drop, "configs": [], "lanes": [], "diagnostics": {}}
    runners = {}

    def get_runner(threads):
        if threads not in runners:
            runners[threads] = HorizonRunner("horizon_small", threads=threads)
            for w in fresh_windows(32, 5, corpus):
                runners[threads].predict_marks(w)             # warm-up outside every measurement
        return runners[threads]

    res["options_in_force_threads1"] = options_in_force(get_runner(1))
    for n_words in (32, 64):
        for threads in (1, 2):
            for proto in ("repeat", "fresh"):
                r = get_runner(threads)
                bg0, quiet = wait_quiet()
                if proto == "repeat":
                    pool = repeat_windows(n_words)
                    ws = [pool[i % len(pool)] for i in range(calls)]
                else:
                    ws = fresh_windows(n_words, calls, corpus)
                ts = time_calls(r, ws)
                bg1 = bg_cpu(3)
                s = summ(ts[drop:])
                res["configs"].append({"W": n_words, "threads": threads, "protocol": proto, **s, "bg_cpu_before": bg0,
                                       "quiet_before": quiet, "bg_cpu_after": bg1})
                print(res["configs"][-1], flush=True)
    # ---- diagnostics (W=64, threads=1) ----
    r = get_runner(1)
    bg0, quiet = wait_quiet()
    d = {"bg_cpu_before": bg0, "quiet_before": quiet}
    ws = fresh_windows(64, calls, corpus)
    tok, run, ntok = decomposed(r, ws)
    d["fresh_split_ms"] = {"tokenize": summ(tok[drop:]), "session_run": summ(run[drop:])}
    d["fresh_tokens_per_window"] = {"mean": round(statistics.mean(ntok), 1), "p50": statistics.median(ntok), "max": max(ntok)}
    d["by_language_fresh_64"] = {}
    for lang in ("vi", "en", "ru"):
        wl = []
        rng = random.Random(SEED + 7)
        for _ in range(calls):
            s = rng.randrange(0, len(corpus[lang]) - 64)
            wl.append(corpus[lang][s:s + 64])
        tk, rn, nt = decomposed(r, wl)
        d["by_language_fresh_64"][lang] = {"session_run": summ(rn[drop:]), "tokens_mean": round(statistics.mean(nt), 1)}
    pool = repeat_windows(64)
    tk, rn, nt = decomposed(r, [pool[i % len(pool)] for i in range(calls)])
    d["repeat_split_ms"] = {"tokenize": summ(tk[drop:]), "session_run": summ(rn[drop:])}
    d["repeat_tokens_per_window"] = {"mean": round(statistics.mean(nt), 1)}
    same = [pool[0]] * calls
    d["one_window_repeated"] = summ(time_calls(r, same)[drop:])
    # fresh windows drawn from ASR words (S-022 text source) instead of reference text, new window each call
    asr = {l: asr_words(l) for l in ("vi", "en", "ru")}
    rng = random.Random(SEED + 11)
    wa = []
    for i in range(calls):
        c = asr[("vi", "en", "ru")[i % 3]]
        s = rng.randrange(0, len(c) - 64)
        wa.append(c[s:s + 64])
    d["fresh_from_asr_words"] = summ(time_calls(r, wa)[drop:])
    res["diagnostics"]["w64_t1"] = d
    # mem pattern off (sensitivity only)
    import onnxruntime
    base = HorizonRunner("horizon_small", threads=1)
    so = onnxruntime.SessionOptions()
    so.intra_op_num_threads, so.inter_op_num_threads = 1, 1
    so.execution_mode = onnxruntime.ExecutionMode.ORT_SEQUENTIAL
    so.log_severity_level = 3
    so.enable_mem_pattern = False
    base.sess = onnxruntime.InferenceSession(str(base.dir / "onnx" / "model_quantized.onnx"), so, providers=["CPUExecutionProvider"])
    for w in fresh_windows(32, 5, corpus):
        base.predict_marks(w)
    bg0, quiet = wait_quiet()
    res["diagnostics"]["mem_pattern_off_fresh_64"] = {**summ(time_calls(base, fresh_windows(64, calls, corpus))[drop:]), "bg_cpu_before": bg0}
    # ---- 3 lanes ----
    for shared in (True, False):
        bg0, quiet = wait_quiet()
        per = [fresh_windows(64, calls, corpus) for _ in range(3)]
        rng = random.Random(SEED + 3)
        for i in range(3):
            rng.shuffle(per[i])
        out = lanes_test(lambda: HorizonRunner("horizon_small", threads=1), shared, per)
        res["lanes"].append({"sessions": "1 shared" if shared else "3 separate", "W": 64, "intra_op_threads_each": 1,
                             **out, "bg_cpu_before": bg0, "quiet_before": quiet})
        print(res["lanes"][-1], flush=True)
    path = OUT_DIR / f"s024_timing_{a.tag}{'_quick' if a.quick else ''}_{stamp}.json"
    assert not path.exists()
    path.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
