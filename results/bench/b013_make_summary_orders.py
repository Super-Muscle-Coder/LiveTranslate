"""B-013: write summary_order files (v4 = run_dirs, v3 = baseline_run_dirs). Paths/labels only."""
import glob, json
from pathlib import Path
O = "E:/LiveTranslate_work/out_b013/"; D = "E:/LiveTranslateData/datasets/"
S = Path(__file__).parent / "b013_summary_orders"; S.mkdir(exist_ok=True)
parts = [("T-read", "v4test-l2vi-read", "b013-t-read"), ("T-suit", "v4test-l2vi-suitcase", "b013-t-suit")] + \
        [(f"D-vi-t{i}", f"v3dev-t{i}", f"b013-d-vi-v3dev-t{i}") for i in range(1, 5)]
for name, ds, pre in parts:
    o = {"run_dirs": sorted(glob.glob(f"{O}{pre}-v4-r*")), "dataset_dir": D + ds,
         "baseline_run_dirs": sorted(glob.glob(f"{O}{pre}-v3-r*")), "bootstrap_rounds": 2000,
         "output_dir": f"E:/LiveTranslate/results/bench/b013_summary/{name}"}
    (S / f"order_{name}.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    print(name, len(o["run_dirs"]), len(o["baseline_run_dirs"]))
