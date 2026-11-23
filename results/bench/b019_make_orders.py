"""B-019: orders from B-015v3 orders (dev only) + punct pack; probe (1 clip), off-check (2 clips), 4 flag-on runs."""
import json
R = "E:/LiveTranslate/results/bench"
PUNCT = "E:/LiveTranslate_models/packs_v5/punct-horizon-small-1.0.0.zip"
def mk(k, name, ids=None, punct=True):
    o = json.load(open(f"{R}/b015_orders/v3_order_{k}.json"))
    if ids: o["clip_ids"] = o["clip_ids"][:ids]
    if punct: o["pack_archives"] = o["pack_archives"] + [PUNCT]
    o["engine_data_root"] = f"E:/LiveTranslate_work/engine_data_b019_{name}"
    o["out_dir"] = f"E:/LiveTranslate_work/out_b019_{name}"
    o["label"] = f"b019-{name}"
    json.dump(o, open(f"{R}/b019_orders/order_{name}.json", "w"), indent=1)
mk("vi", "probe_on", 1)
mk("vi", "check_off", 2, punct=False)
for k in ["vi", "en", "ru", "en-l2vi"]:
    mk(k, f"{k}_on")
