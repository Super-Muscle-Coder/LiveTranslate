"""B-013: write replay_order files for the S5-A final measurement (v3 vs v4 English pack).
Reads only clip_id, language, split (and expect_silence) from manifests. Never the reference text.
Refuses any v3test-* dataset. split == test is allowed ONLY for the two v4test-l2vi-* datasets.
Usage: py -3.11 results\bench\b013_make_orders.py [--out-dir results\bench\b013_orders]"""
import argparse
import json
from pathlib import Path

DATA = Path("E:/LiveTranslateData/datasets")
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True,
          "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
PACK_DIRS = {"v3": ("packs_v3", "asr-en-parakeet-1.0.0"), "v4": ("packs_v4", "asr-en-parakeet-2.0.0")}
OUT_DIR = "E:/LiveTranslate_work/out_b013"
TEST_DATASETS = ("v4test-l2vi-read", "v4test-l2vi-suitcase")
# (order name, datasets, source_lang, target_lang, split, repeat)
ORDERS = [("T-read", ["v4test-l2vi-read"], "en", "vi", "test", 2),
          ("T-suit", ["v4test-l2vi-suitcase"], "en", "vi", "test", 2),
          ("D-vi", ["v3dev-t1", "v3dev-t2", "v3dev-t3", "v3dev-t4"], "vi", "en", "selection", 1)]
RUN_SEQUENCE = [("T-read", "v3"), ("T-read", "v4"), ("T-suit", "v3"), ("T-suit", "v4"), ("D-vi", "v3"), ("D-vi", "v4")]


def check_dataset_name(name, split):
    if name.startswith("v3test-"):
        raise ValueError(f"refused held-out dataset {name}")
    if split == "test" and name not in TEST_DATASETS:
        raise ValueError(f"refused split == test for {name}")


def select_clips(clips, lang, split):
    return [c["clip_id"] for c in clips
            if c["split"] == split and c["language"] == lang and not c.get("expect_silence")]


def packs_for(cfg):
    d, asr = PACK_DIRS[cfg]
    return [f"E:/LiveTranslate_models/{d}/{n}.zip" for n in
            ("vad-silero-1.0.0", asr, "mt-envit5-1.1.0")] + \
           ([f"E:/LiveTranslate_models/{d}/asr-vi-zipformer-1.0.0.zip"])


def build_order(dataset, ids, src, tgt, cfg, name, repeat, split):
    check_dataset_name(dataset, split)
    label = (f"b013-{name}-{cfg}" if name != "D-vi" else f"b013-{name}-{dataset}-{cfg}").lower()  # run_replay needs lowercase labels
    return {"dataset_dir": str(DATA / dataset).replace("\\", "/"), "clip_ids": ids,
            "direction": {"source_lang": src, "target_lang": tgt}, "tuning": TUNING,
            "engine_data_root": f"E:/LiveTranslate_work/engine_data_b013_{label}",
            "pack_archives": packs_for(cfg), "cpu_core_limit": None, "repeat_count": repeat,
            "out_dir": OUT_DIR, "label": label}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(Path(__file__).parent / "b013_orders"))
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, dss, src, tgt, split, rep in ORDERS:
        for ds in dss:
            check_dataset_name(ds, split)
            clips = json.loads((DATA / ds / "dataset_manifest.json").read_text(encoding="utf-8-sig"))["clips"]
            ids = select_clips(clips, src, split)
            for cfg in ("v3", "v4"):
                o = build_order(ds, ids, src, tgt, cfg, name, rep, split)
                (out / f"order_{name}_{ds}_{cfg}.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
            print(f"{name} {ds}: {len(ids)} clips")
    (out / "run_sequence.json").write_text(json.dumps(RUN_SEQUENCE), encoding="utf-8")


if __name__ == "__main__":
    main()
