import sys, os, time, glob
order = sys.argv[1]
vad_path = sys.argv[2]
sys.path.insert(0, r"E:\LiveTranslate\scripts\punct_survey")
import numpy as np
def use_sherpa():
    import sherpa_onnx
    cfg = sherpa_onnx.VadModelConfig()
    cfg.silero_vad.model = vad_path; cfg.sample_rate = 16000; cfg.num_threads = 1
    v = sherpa_onnx.VoiceActivityDetector(cfg, buffer_size_in_seconds=10)
    v.accept_waveform(np.zeros(16000, dtype=np.float32)); return "sherpa VAD ok"
def use_ort():
    import onnxruntime as ort
    from models import HorizonRunner
    r = HorizonRunner("horizon_small"); m = r.predict_marks("so today we are going to talk about the weather and then we will see".split())
    return f"ort {ort.__version__} ok marks={m[:6]}"
steps = [use_sherpa, use_ort] if order == "sherpa_first" else [use_ort, use_sherpa]
for s in steps: print(order, s.__name__, "->", s())
# which onnxruntime.dll modules are mapped into the process
import ctypes
from ctypes import wintypes
k = ctypes.WinDLL("kernel32"); ps = ctypes.WinDLL("psapi")
h = k.GetCurrentProcess; h.restype = ctypes.c_void_p
mods = (ctypes.c_void_p * 1024)(); need = wintypes.DWORD()
ps.EnumProcessModules.argtypes = [ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
ps.EnumProcessModules(h(), mods, ctypes.sizeof(mods), ctypes.byref(need))
ps.GetModuleFileNameExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, wintypes.DWORD]
for i in range(need.value // ctypes.sizeof(ctypes.c_void_p)):
    buf = ctypes.create_unicode_buffer(520); ps.GetModuleFileNameExW(h(), mods[i], buf, 520)
    if "onnxruntime" in buf.value.lower(): print("  loaded:", buf.value)
