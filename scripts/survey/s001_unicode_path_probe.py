# Renamed from test_unicode_path.py (C-005): it runs at import and overwrites results/survey/s001_unicode_path.json, so pytest must not collect it.
"""Plan trap check: sherpa-onnx >= 1.13.7 must load a model from a path with non-ASCII characters.

Copies the Zipformer-vi files into a temp dir named with Vietnamese diacritics (inside
E:\LiveTranslate_models), loads and decodes one vendor wav, records the result, removes the dir.
"""
import datetime
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import survey_common as C  # noqa: E402
import bench_asr as B  # noqa: E402

src = B.ZV
dst = C.MODELS / "_test_Nghĩa_đường_dẫn" / "zipformer"
rec_out = C.RESULTS / "s001_unicode_path.json"
try:
    shutil.copytree(src, dst)
    spec = dict(B.MODELS["zipformer_vi"], dir=dst)
    r = B.build(spec, 1)
    wav = C.load_wavs([dst / "test_wavs" / "0.wav"])[0]
    s = r.create_stream()
    s.accept_waveform(C.SR, wav)
    r.decode_stream(s)
    res = {"ok": True, "text_chars": len(s.result.text)}
except Exception as e:  # noqa: BLE001
    res = {"ok": False, "error": repr(e)[:400]}
finally:
    shutil.rmtree(dst.parent, ignore_errors=True)
res.update(path_tested=str(dst), sherpa_onnx=C._v("sherpa-onnx"), torch_imported="torch" in sys.modules,
           recorded_at=datetime.datetime.now().astimezone().isoformat())
rec_out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(res)
