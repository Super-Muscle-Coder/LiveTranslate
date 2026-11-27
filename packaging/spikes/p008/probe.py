# ===WCA-CHECKPOINT-START===
# workflow: packaging
# clause: clause_b_engine
# component: spike
# last_updated_by: coding-agent@2026-11-27#P013
# last_updated_at: 2026-11-27T16:00:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE: [results/packaging/p008_report.md, results/packaging/p008_py_sherpa_first_231057.json]
#
# NOTES:
#   - content: >
#       Probe thử nghiệm (P-008, bỏ đi sau khi xong): onnxruntime pip cùng sherpa-onnx trong bản dựng PyInstaller onedir, hai thứ tự import (sherpa_first, ort_first).
#       Kết luận P-008: đạt, 6/6 lần chạy dựng trùng chạy Python. Giữ lại vì báo cáo P-008 trỏ tới; không vào bộ cài, không dùng ở bản dựng thật.
#     written_at: 2026-11-27
# ===WCA-CHECKPOINT-END===
"""P-008 spike probe (throwaway). Usage: probe.exe|probe.py <order: sherpa_first|ort_first> [--no-ort]
Env: LT_P8_VAD (silero_vad.onnx), LT_P8_PUNCT (punct_horizon_small dir), LT_P8_WAV (wav, any rate, mono 16-bit)."""
import ctypes, hashlib, json, os, sys, wave
from ctypes import wintypes

import numpy as np
import soxr

ORDER = sys.argv[1] if len(sys.argv) > 1 else "sherpa_first"
VAD = os.environ["LT_P8_VAD"]; PUNCT = os.environ.get("LT_P8_PUNCT", ""); WAV = os.environ["LT_P8_WAV"]
SENTS = ["xin chao cac ban hom nay chung ta se noi ve thoi tiet va sau do chung ta se xem",
         "so today we are going to talk about the weather and then we will see what happens",
         "сегодня мы поговорим о погоде а потом посмотрим что будет дальше"]
out = {"order": ORDER, "frozen": bool(getattr(sys, "frozen", False))}


def vad_run():
    import sherpa_onnx
    w = wave.open(WAV); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    x = soxr.resample(x, sr, 16000).astype(np.float32)
    cfg = sherpa_onnx.VadModelConfig(); cfg.silero_vad.model = VAD; cfg.silero_vad.threshold = 0.5
    cfg.silero_vad.min_silence_duration = 0.45; cfg.silero_vad.min_speech_duration = 0.25; cfg.sample_rate = 16000; cfg.num_threads = 1
    v = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=30)
    segs = []
    for i in range(0, len(x), 512):
        v.accept_waveform(x[i:i + 512])
        while not v.empty():
            s = v.front; segs.append([s.start, len(s.samples)]); v.pop()
    v.flush()
    while not v.empty():
        s = v.front; segs.append([s.start, len(s.samples)]); v.pop()
    return segs


def punct_run():
    import json as _j
    import onnxruntime as ort
    from tokenizers import Tokenizer
    d = PUNCT; cfg = _j.load(open(os.path.join(d, "config.json"), encoding="utf-8"))
    id2 = {int(k): v for k, v in cfg["id2label"].items()}
    tok = Tokenizer.from_file(os.path.join(d, "tokenizer.json"))
    so = ort.SessionOptions(); so.intra_op_num_threads = 1; so.log_severity_level = 3
    sess = ort.InferenceSession(os.path.join(d, "onnx", "model_quantized.onnx"), so, providers=["CPUExecutionProvider"])
    names = [i.name for i in sess.get_inputs()]
    res = []
    for t in SENTS:
        enc = tok.encode(t, add_special_tokens=False)
        ids = [cfg["cls_token_id"]] + enc.ids + [cfg.get("sep_token_id", cfg["eos_token_id"])]
        f = {"input_ids": np.array([ids], np.int64)}
        if "attention_mask" in names: f["attention_mask"] = np.ones((1, len(ids)), np.int64)
        pred = sess.run(None, f)[0][0, 1:-1].argmax(-1)
        res.append([id2[int(p)] for p in pred])
    return {"ort_version": ort.__version__, "labels": res}


def loaded_dlls():
    k = ctypes.WinDLL("kernel32"); ps = ctypes.WinDLL("psapi")
    k.GetCurrentProcess.restype = ctypes.c_void_p
    mods = (ctypes.c_void_p * 2048)(); need = wintypes.DWORD()
    ps.EnumProcessModules.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    ps.EnumProcessModules(k.GetCurrentProcess(), mods, ctypes.sizeof(mods), ctypes.byref(need))
    ps.GetModuleFileNameExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, wintypes.DWORD]
    r = []
    for i in range(need.value // ctypes.sizeof(ctypes.c_void_p)):
        b = ctypes.create_unicode_buffer(520); ps.GetModuleFileNameExW(k.GetCurrentProcess(), mods[i], b, 520)
        if "onnxruntime" in b.value.lower(): r.append(b.value)
    return r


NO_ORT = "--no-ort" in sys.argv
if NO_ORT:
    out["vad1"] = vad_run()
else:
    steps = [("vad1", vad_run), ("punct", punct_run), ("vad2", vad_run)] if ORDER == "sherpa_first" else [("punct", punct_run), ("vad1", vad_run), ("vad2", vad_run)]
    for n, f in steps:
        out[n] = f()
out["onnxruntime_dlls_loaded"] = loaded_dlls()
print(json.dumps(out, ensure_ascii=False))
