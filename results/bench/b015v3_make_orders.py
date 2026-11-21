"""B-015 v3 re-run: build orders for the 4 v5dev-*-v3 sets (dev only), 1 run each."""
import json
R = "E:/LiveTranslate/results/bench"
for k in ["vi", "en", "ru", "en-l2vi"]:
    o = json.load(open(f"{R}/b015_orders/order_{k}.json"))
    ds = f"E:/LiveTranslateData/datasets/v5dev-{k}-longform-v3"
    ak = json.load(open(ds + "/answer_key.json", encoding="utf8"))
    ids = [c["clip_id"] for c in ak["clips"]] if isinstance(ak, dict) and "clips" in ak else None
    print(k, "answer_key keys", list(ak)[:6] if isinstance(ak, dict) else type(ak), "ids", len(ids) if ids else None, "same as old:", ids == o["clip_ids"] if ids else "?")
    assert ids is None or ids == o["clip_ids"]
    o["dataset_dir"] = ds
    o["repeat_count"] = 1
    o["engine_data_root"] = f"E:/LiveTranslate_work/engine_data_b015v3_{k}"
    o["out_dir"] = f"E:/LiveTranslate_work/out_b015v3_{k}"
    o["label"] = f"b015v3-{k}"
    json.dump(o, open(f"{R}/b015_orders/v3_order_{k}.json", "w"), indent=1)
