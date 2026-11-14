"""Write S5 replay_order files from dataset manifests (reads only clip_id, language, split; never text).
Usage (cmd, in E:\\LiveTranslate):  py -3.11 .plans\\v3\\s5_orders\\make_s5_audio_orders.py
Writes audio_<dataset>_<lang>.json next to this file and prints one bench command per order."""
import json
from pathlib import Path
HERE = Path(__file__).parent
DATA = Path("E:/LiveTranslateData/datasets")
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
# (dataset, split to use, repeat_count, role): test set = gate guard (B1-B3); D-1a 40 % = report only (B4)
SETS = [("v3test-t5", None, 4, "gate"), ("v3test-t6", None, 4, "gate")] + \
       [(d, "test", 2, "report") for d in ("ds-clean", "ds-terms", "ds-disfluent", "ds-fast", "ds-slow", "ds-quiet", "ds-loud", "ds-mispron")]
for ds, split, reps, role in SETS:
    mf = DATA / ds / "dataset_manifest.json"
    if not mf.exists():
        print(f"skip {ds}: no manifest yet ({mf})"); continue
    clips = json.loads(mf.read_text(encoding="utf-8-sig"))["clips"]
    for lang, tgt in (("vi", "en"), ("en", "vi")):
        ids = [c["clip_id"] for c in clips if c["language"] == lang and not c.get("expect_silence")
               and (split is None or c["split"] == split)]
        if not ids:
            continue
        o = {"dataset_dir": str(DATA / ds).replace("\\", "/"), "clip_ids": ids,
             "direction": {"source_lang": lang, "target_lang": tgt}, "tuning": TUNING,
             "engine_data_root": "E:/LiveTranslate_work/engine_data_v3",  # v3 = envit5 + E-020 + glossary (Khóa B)
             "pack_archives": ["E:/LiveTranslate_models/packs/vad-silero-1.0.0.zip", "E:/LiveTranslate_models/packs/asr-vi-zipformer-1.0.0.zip", "E:/LiveTranslate_models/packs/asr-en-parakeet-1.0.0.zip", "E:/LiveTranslate_models/packs/mt-envit5-1.0.0.zip"], "cpu_core_limit": None, "repeat_count": reps,
             "out_dir": "E:/LiveTranslate_work/out_s5_audio", "label": f"s5a-{ds}-{lang}"}
        f = HERE / f"audio_{ds}_{lang}.json"
        f.write_text(json.dumps(o, indent=1), encoding="utf-8")
        print(f"[{role}] {len(ids):3d} clips  bench\\.venv\\Scripts\\python bench\\main.py run --input {f}")
