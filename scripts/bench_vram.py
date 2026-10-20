"""Do VRAM va thoi gian nap/giai ma cua cac cau hinh Whisper tren GPU.
Moi cau hinh chay trong mot tien trinh rieng de VRAM duoc giai phong sach.
Cach chay:  py -3.11 scripts\\bench_vram.py            (chay toan bo)
Ket qua:    results\\vram.jsonl"""
import json, os, subprocess, sys, threading, time

CONFIGS = [
    ("large-v3", "float16"), ("large-v3", "int8_float16"),
    ("large-v3-turbo", "float16"), ("large-v3-turbo", "int8_float16"),
    ("distil-large-v3", "float16"), ("distil-large-v3", "int8_float16"),
]

def gpu_used_mib():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                         capture_output=True, text=True).stdout.strip().splitlines()[0]
    return int(out)

def child(model, ctype):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import cuda_dlls; cuda_dlls.setup()
    import numpy as np
    from faster_whisper import WhisperModel
    base = gpu_used_mib()
    t = time.perf_counter()
    m = WhisperModel(model, device="cuda", compute_type=ctype)
    load_s = time.perf_counter() - t
    after_load = gpu_used_mib()
    peak = [after_load]; stop = threading.Event()
    def poll():
        while not stop.is_set():
            peak[0] = max(peak[0], gpu_used_mib()); time.sleep(0.1)
    th = threading.Thread(target=poll); th.start()
    audio = (np.random.default_rng(0).standard_normal(16000 * 30) * 0.01).astype("float32")
    t = time.perf_counter()
    segs, _ = m.transcribe(audio, language="en", beam_size=5, vad_filter=False)
    list(segs)
    dec_s = time.perf_counter() - t
    stop.set(); th.join()
    print(json.dumps({"model": model, "compute_type": ctype, "gpu_base_mib": base,
                      "after_load_mib": after_load, "peak_mib": peak[0],
                      "model_delta_mib": after_load - base, "peak_delta_mib": peak[0] - base,
                      "load_s": round(load_s, 2), "decode_30s_noise_s": round(dec_s, 2)}))

if __name__ == "__main__":
    if len(sys.argv) == 3:
        child(sys.argv[1], sys.argv[2]); sys.exit()
    os.makedirs("results", exist_ok=True)
    for model, ctype in CONFIGS:
        print("chay", model, ctype, flush=True)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), model, ctype], capture_output=True, text=True)
        line = next((l for l in r.stdout.splitlines() if l.startswith("{")), None)
        rec = json.loads(line) if line else {"model": model, "compute_type": ctype, "error": r.stderr[-600:]}
        print(rec, flush=True)
        with open("results/vram.jsonl", "a", encoding="utf8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
