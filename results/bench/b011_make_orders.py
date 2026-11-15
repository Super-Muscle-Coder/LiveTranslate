"""B-011: write replay_order files (dev data only, English clips, en->vi) for the silence-threshold sweep.
Reads only clip_id, language, split (and expect_silence) from manifests. Never the reference text.
Refuses any v3test-* dataset and any split == "test".
Usage: py -3.11 results\bench\b011_make_orders.py [--out-dir results\bench\b011_orders]"""
import argparse
import json
import random
from pathlib import Path

DATA = Path("E:/LiveTranslateData/datasets")
DATASETS = ["v3dev-t1", "v3dev-t2", "v3dev-t3", "v3dev-t4", "ds-clean"]
THRESHOLDS = [450, 350, 600]
SEED = 11011
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True,
          "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
PACKS = ["E:/LiveTranslate_models/packs_v3/vad-silero-1.0.0.zip",
         "E:/LiveTranslate_models/packs_v3/asr-en-parakeet-1.0.0.zip",
         "E:/LiveTranslate_models/packs_v3/mt-envit5-1.1.0.zip"]
OUT_DIR = "E:/LiveTranslate_work/out_b011"
REPEAT = 2


def check_dataset_name(name):
    if name.startswith("v3test-"):
        raise ValueError(f"refused held-out dataset {name}")


def select_clips(clips, lang="en", want_split="selection"):
    if want_split == "test":
        raise ValueError("refused split == test")
    return [c["clip_id"] for c in clips
            if c["split"] == want_split and c["language"] == lang and not c.get("expect_silence")]


def build_order(dataset, ids, ms):
    check_dataset_name(dataset)
    return {"dataset_dir": str(DATA / dataset).replace("\\", "/"), "clip_ids": ids,
            "direction": {"source_lang": "en", "target_lang": "vi"}, "tuning": TUNING,
            "engine_data_root": f"E:/LiveTranslate_work/engine_data_b011_sil{ms}",
            "pack_archives": PACKS, "cpu_core_limit": None, "repeat_count": REPEAT,
            "out_dir": OUT_DIR, "label": f"b011-sil{ms}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(Path(__file__).parent / "b011_orders"))
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    seq = list(THRESHOLDS)
    random.Random(SEED).shuffle(seq)
    for ms in THRESHOLDS:
        for ds in DATASETS:
            check_dataset_name(ds)
            clips = json.loads((DATA / ds / "dataset_manifest.json").read_text(encoding="utf-8-sig"))["clips"]
            ids = select_clips(clips)
            (out / f"order_sil{ms}_{ds}.json").write_text(json.dumps(build_order(ds, ids, ms), indent=1), encoding="utf-8")
            print(f"sil{ms} {ds}: {len(ids)} clips")
    (out / "run_sequence.json").write_text(json.dumps({"seed": SEED, "thresholds_in_run_order": seq}), encoding="utf-8")
    print("seed", SEED, "run order", seq)


if __name__ == "__main__":
    main()
