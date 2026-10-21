"""Separate-process check: numpy log-mel vs transformers WhisperFeatureExtractor (torch may load here)."""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from transformers import WhisperFeatureExtractor

sys.path.insert(0, str(Path(__file__).parent))
from whisper_logmel import log_mel  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
wav = next(Path(r"E:\LiveTranslate_models\zipformer_vi_int8_2025_04_20").rglob("test_wavs/0.wav"))
a, sr = sf.read(wav, dtype="float32")
assert sr == 16000
fe = WhisperFeatureExtractor.from_pretrained(r"E:\LiveTranslate_models\phowhisper_small_hf")
ref = fe(a, sampling_rate=16000, return_tensors="np")["input_features"]
mine = log_mel(a)
diff = float(np.abs(ref - mine).max())
rec = {"check": "logmel_numpy_vs_transformers", "max_abs_diff": diff, "tolerance": 1e-3,
       "ok": diff <= 1e-3, "shape": list(mine.shape), "audio": str(wav)}
(ROOT / "results" / "survey" / "s001_logmel_check.json").write_text(json.dumps(rec, indent=1))
print(rec)
