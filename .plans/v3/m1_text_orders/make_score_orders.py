"""Write one text_score_order per text-eval run directory found under OUT (label v2-*, nllb600-*, v3c-*), into the orders folder.
Usage: py -3.11 .plans\\v3\\m1_text_orders\\make_score_orders.py E:\\LiveTranslate_work\\out E:\\LiveTranslate_work\\script\\score_meta.jsonl .plans\\v3\\m1_text_orders
Prints one score command per run. Read-only on OUT; writes only score_<run>.json into the orders folder."""
import json, sys
from pathlib import Path
out, meta, dest = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
runs = sorted(p for p in out.iterdir() if p.is_dir() and p.name.startswith(("v2-", "nllb600-", "v3c-", "s5v2-", "s5v3-", "nllb600s5-")) and (p / "text_translation_result.json").exists())
for r in runs:
    f = dest / f"score_{r.name}.json"
    f.write_text(json.dumps({"run_dir": str(r).replace("\\", "/"), "meta_path": str(meta).replace("\\", "/")}, indent=1), encoding="utf-8")
    print(f"bench\\.venv\\Scripts\\python bench\\main.py text-score --input {f}")
print(f"{len(runs)} runs")
