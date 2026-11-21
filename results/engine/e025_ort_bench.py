import json, random, statistics as st, sys, threading, time, ctypes, os, re
sys.path.insert(0, r"E:\LiveTranslate\scripts\punct_survey")
from models import HorizonRunner   # read-only reuse of the S-022 runner (imports onnxruntime + tokenizers)

def rss_mb():
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong), ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t), ("c", ctypes.c_size_t),
                    ("d", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    pmc = PMC(); pmc.cb = ctypes.sizeof(PMC)
    k32 = ctypes.WinDLL('kernel32', use_last_error=True); ps = ctypes.WinDLL('psapi', use_last_error=True)
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    ps.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb)
    return pmc.WorkingSetSize / 2**20, pmc.PeakWorkingSetSize / 2**20

def words_of(lang):
    k = json.load(open(rf"E:\LiveTranslateData\datasets\v5dev-{lang}-longform-v3\answer_key.json", encoding="utf-8"))
    out = []
    for c in k["clips"]:
        for u in c["utterances"]:
            out += re.sub(r"[^\w\s]", "", u["reference_text"].lower()).split()
    return out

base_rss = rss_mb()[0]
t0 = time.perf_counter(); r = HorizonRunner("horizon_small", threads=1); load_s = time.perf_counter() - t0
corpus = {l: words_of(l) for l in ("vi", "en", "ru")}
rng = random.Random(20261121)
def windows(n_words, count):
    ws = []
    for i in range(count):
        l = ("vi", "en", "ru")[i % 3]; c = corpus[l]; s = rng.randrange(0, len(c) - n_words); ws.append(c[s:s + n_words])
    return ws
def time_calls(ws):
    ts = []
    for w in ws:
        a = time.perf_counter(); r.predict_marks(w); ts.append((time.perf_counter() - a) * 1000)
    return ts
def pct(x, p): x = sorted(x); return x[min(len(x) - 1, int(round(p * (len(x) - 1))))]
for w in windows(32, 3): r.predict_marks(w)      # warm-up
res = {"load_s": round(load_s, 2), "rss_after_load_mb": round(rss_mb()[0], 0), "rss_base_mb": round(base_rss, 0), "single": {}, "three_lanes_concurrent": {}}
for n in (16, 32, 48, 64, 96):
    ts = time_calls(windows(n, 60))[3:]
    res["single"][n] = {"p50": round(st.median(ts), 1), "p95": round(pct(ts, .95), 1)}
# 3 lanes calling back-to-back at the same time (worst case; real use: one lane active at a time)
for n in (32, 64):
    allts = [[] for _ in range(3)]
    def lane(i):
        for w in windows(n, 40): 
            a = time.perf_counter(); r.predict_marks(w); allts[i].append((time.perf_counter() - a) * 1000)
    th = [threading.Thread(target=lane, args=(i,)) for i in range(3)]
    c0 = time.process_time(); w0 = time.perf_counter()
    [t.start() for t in th]; [t.join() for t in th]
    wall = time.perf_counter() - w0; cpu = time.process_time() - c0
    flat = [x for l in allts for x in l[3:]]
    res["three_lanes_concurrent"][n] = {"p50": round(st.median(flat), 1), "p95": round(pct(flat, .95), 1), "cpu_cores_used": round(cpu / wall, 2), "calls": len(flat)}
res["rss_end_mb"], res["rss_peak_mb"] = [round(x, 0) for x in rss_mb()]
res["cpu_count"] = os.cpu_count()
print(json.dumps(res, indent=1))
json.dump(res, open(r"E:\LiveTranslate_work\e025_ort_bench_%s.json" % time.strftime("%Y%m%dT%H%M%S"), "w"), indent=1)
