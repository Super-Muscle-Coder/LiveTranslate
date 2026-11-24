"""B-020: longform-score for 6 test runs, same params as B-015v3."""
import glob, json, os, subprocess
R = "E:/LiveTranslate/results/bench"; PY = "E:/LiveTranslate/bench/.venv/Scripts/python.exe"
for k in [f"{a}_{b}" for a in ["vi","en","ru"] for b in ["off","on"]]:
    runs = sorted(d.replace("\\", "/") for d in glob.glob(f"E:/LiveTranslate_work/out_b020_{k}/*") if os.path.isfile(os.path.join(d, "run_manifest.json")))
    ds = f"E:/LiveTranslateData/datasets/v5test-{k.split('_')[0]}-longform-v3"
    order = {"run_dirs": runs, "dataset_dir": ds, "answer_key_path": ds + "/answer_key.json", "boundary_tolerance_ms": 500,
             "long_segment_seconds": 15, "long_segment_words": 30, "short_segment_ms": 1500, "output_dir": f"{R}/b020_scores/{k}"}
    op = f"{R}/b020_orders/score_{k}.json"; json.dump(order, open(op, "w"), indent=1)
    out = subprocess.run([PY, "E:/LiveTranslate/bench/main.py", "longform-score", "--input", op], capture_output=True, text=True, encoding="utf-8")
    open(f"{R}/b020_scores_{k}.json", "w", encoding="utf-8").write(out.stdout)
    print(k, len(runs), "exit", out.returncode)
