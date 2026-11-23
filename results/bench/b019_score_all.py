"""B-019: longform-score for the 4 flag-on runs (dev only), same params as B-015v3."""
import glob, json, os, subprocess
R = "E:/LiveTranslate/results/bench"; PY = "E:/LiveTranslate/bench/.venv/Scripts/python.exe"
for k in ["vi", "en", "ru", "en-l2vi"]:
    runs = sorted(d.replace("\\", "/") for d in glob.glob(f"E:/LiveTranslate_work/out_b019_{k}_on/*") if os.path.isfile(os.path.join(d, "run_manifest.json")))
    ds = f"E:/LiveTranslateData/datasets/v5dev-{k}-longform-v3"
    order = {"run_dirs": runs, "dataset_dir": ds, "answer_key_path": ds + "/answer_key.json", "boundary_tolerance_ms": 500,
             "long_segment_seconds": 15, "long_segment_words": 30, "short_segment_ms": 1500, "output_dir": f"{R}/b019_scores/{k}_on"}
    op = f"{R}/b019_orders/score_{k}_on.json"; json.dump(order, open(op, "w"), indent=1)
    out = subprocess.run([PY, "E:/LiveTranslate/bench/main.py", "longform-score", "--input", op], capture_output=True, text=True, encoding="utf-8")
    open(f"{R}/b019_scores_{k}_on.json", "w", encoding="utf-8").write(out.stdout)
    json.dump({"set": f"v5dev-{k}-longform-v3", "flag_on_run_dirs": runs, "flag_on_log": [r + "/log_events.jsonl" for r in runs],
               "flag_off_runs_file": f"{R}/b015v3_runs_{k}.json", "flag_off_log_dir": f"E:/LiveTranslate_work/out_b015v3_{k}"},
              open(f"{R}/b019_runs_{k}_on.json", "w"), indent=1) if False else None
    print(k, len(runs), "exit", out.returncode)
