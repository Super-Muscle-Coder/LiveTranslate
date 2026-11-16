"""B-012: smoke-test replay_order for asr-en-parakeet 2.0.0 (dev data v3dev-t1, English selection clips, en->vi, repeat 1).
Reads only clip_id, language, split (and expect_silence). Refuses v3test-* and split == test.
Adapted from b011_make_orders.py (unchanged logic). Usage: py -3.11 results\bench\b012_make_orders.py"""
import json
from pathlib import Path

DATA = Path("E:/LiveTranslateData/datasets")
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True,
          "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
PACKS = [f"E:/LiveTranslate_models/packs_v4/{z}.zip" for z in
         ("vad-silero-1.0.0", "asr-en-parakeet-2.0.0", "mt-envit5-1.1.0")]


def main():
    ds = "v3dev-t1"
    if ds.startswith("v3test-"):
        raise ValueError("refused held-out dataset")
    clips = json.loads((DATA / ds / "dataset_manifest.json").read_text(encoding="utf-8-sig"))["clips"]
    ids = [c["clip_id"] for c in clips if c["split"] == "selection" and c["language"] == "en" and not c.get("expect_silence")]
    order = {"dataset_dir": str(DATA / ds).replace("\\", "/"), "clip_ids": ids,
             "direction": {"source_lang": "en", "target_lang": "vi"}, "tuning": TUNING,
             "engine_data_root": "E:/LiveTranslate_work/engine_data_b012_run",
             "pack_archives": PACKS, "cpu_core_limit": None, "repeat_count": 1,
             "out_dir": "E:/LiveTranslate_work/out_b012", "label": "b012-smoke"}
    out = Path(__file__).parent / "b012_order.json"
    out.write_text(json.dumps(order, indent=1), encoding="utf-8")
    print(len(ids), "clips", ids)


if __name__ == "__main__":
    main()
