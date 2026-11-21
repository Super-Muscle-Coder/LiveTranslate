"""B-015: chấm các lần chạy v5dev-* đã xong bằng `bench longform-score` (chỉ bộ dev). Dùng: python b015_score_all.py"""
import glob, json, os, subprocess, sys
R = "E:/LiveTranslate/results/bench"
PY = "E:/LiveTranslate/bench/.venv/Scripts/python.exe"
for k in ["vi", "en", "ru", "en-l2vi"]:
    runs = sorted(d.replace("\\", "/") for d in glob.glob(f"E:/LiveTranslate_work/out_b015_{k}/*") if os.path.isfile(os.path.join(d, "run_manifest.json")))
    if not runs:
        print(k, "no finished runs"); continue
    ds = f"E:/LiveTranslateData/datasets/v5dev-{k}-longform"
    order = {"run_dirs": runs, "dataset_dir": ds, "answer_key_path": ds + "/answer_key.json", "boundary_tolerance_ms": 500,
             "long_segment_seconds": 15, "long_segment_words": 30, "short_segment_ms": 1500, "output_dir": f"{R}/b015_scores/{k}"}
    op = f"{R}/b015_orders/score_{k}.json"
    json.dump(order, open(op, "w"), indent=1)
    out = subprocess.run([PY, "E:/LiveTranslate/bench/main.py", "longform-score", "--input", op], capture_output=True, text=True, encoding="utf-8")
    open(f"{R}/b015_scores_{k}.json", "w", encoding="utf-8").write(out.stdout)
    print(k, len(runs), "runs, exit", out.returncode, out.stdout[:120].replace("\n", " "))
