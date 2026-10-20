import os, sys, site, glob, time
print("python", sys.version)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cuda_dlls
cuda_dlls.setup(verbose=True)
import numpy, ctranslate2, onnxruntime, sounddevice, soundfile, jiwer, sacrebleu, fastapi, uvicorn, websockets, av
from importlib.metadata import version
for p in ["faster-whisper","ctranslate2","onnxruntime","numpy","sounddevice","ten-vad","fastapi","uvicorn","websockets","jiwer","sacrebleu"]:
    print(p, version(p))
import torch, transformers
print("torch", torch.__version__, "numpy", numpy.__version__, "transformers", transformers.__version__)
print("torch.from_numpy", torch.from_numpy(numpy.zeros(3)))
import comet; print("comet import OK")
print("cuda devices", ctranslate2.get_cuda_device_count())
print("compute types", sorted(ctranslate2.get_supported_compute_types("cuda")))
from ten_vad import TenVad
import numpy as np
TenVad(256).process(np.zeros(256, dtype=np.int16)); print("ten_vad OK")
from faster_whisper import WhisperModel
t=time.time(); m=WhisperModel("tiny", device="cuda", compute_type="float16")
segs,_=m.transcribe(np.zeros(16000*3, dtype=np.float32), language="en")
list(segs); print("whisper tiny cuda float16 OK", round(time.time()-t,1), "s")
print("input devices:", [d["name"] for d in sounddevice.query_devices() if d["max_input_channels"]>0][:6])
