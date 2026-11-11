"""S-015 item 4: compare the envit5 S-013-logic runs with the M1 engine runs (text-score outputs, per-sentence text)."""
import glob
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
M1 = {"vi": r"E:\LiveTranslate_work\out\v2-vi-1-r0-*", "en": r"E:\LiveTranslate_work\out\v2-en-1-r0-*"}
S15 = {"vi": r"E:\LiveTranslate_models\s015_runs\envit5-g-t2-vi-r0-*", "en": r"E:\LiveTranslate_models\s015_runs\envit5-g-t2-en-r0-*"}


def load(d, name):
    return json.loads(open(f"{d}\\{name}", encoding="utf-8").read())


out = {}
for s in ("vi", "en"):
    a, b = glob.glob(M1[s])[0], glob.glob(S15[s])[0]
    ra, rb = load(a, "text_translation_result.json"), load(b, "text_translation_result.json")
    sa, sb = load(a, "text_score.json"), load(b, "text_score.json")
    same = sum(1 for x, y in zip(ra["items"], rb["items"]) if x["translation"] == y["translation"])
    diffs = [(i, x["translation"], y["translation"]) for i, (x, y) in enumerate(zip(ra["items"], rb["items"])) if x["translation"] != y["translation"]]
    oa, ob = sa["overall"], sb["overall"]
    out[s] = {"n": len(ra["items"]), "identical_translations": same, "match_rate": round(same / len(ra["items"]), 4),
              "engine": {k: oa[k] for k in ("chrf_plus_plus_mean", "comet_mean", "terms_correct", "terms_total")},
              "s013_logic": {k: ob[k] for k in ("chrf_plus_plus_mean", "comet_mean", "terms_correct", "terms_total")},
              "comet_diff": round(ob["comet_mean"] - oa["comet_mean"], 6),
              "chrf_diff": round(ob["chrf_plus_plus_mean"] - oa["chrf_plus_plus_mean"], 6),
              "first_diffs": diffs[:5]}
print(json.dumps(out, ensure_ascii=False, indent=1))
