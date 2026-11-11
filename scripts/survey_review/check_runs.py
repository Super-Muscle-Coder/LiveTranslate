"""S-015 checks 1, 3, 5, 6 over existing run directories (read only). Prints JSON lines.

  survey python -I scripts/survey_review/check_runs.py
"""
import hashlib
import json
import re
from pathlib import Path

RUNS = Path(r"E:\LiveTranslate_models\s013_runs")
M1 = Path(r"E:\LiveTranslate_work\out")
SENT = Path(r"E:\LiveTranslate_work\script\eval_sentences.jsonl")
META = Path(r"E:\LiveTranslate_work\script\score_meta.jsonl")
TAGS = re.compile(r"<2[a-z]{2}>|__[a-z]{3}_[A-Za-z]{4}__|\b(vie|eng)_Latn\b|</s>|<pad>|<unk>|^\s*(vi|en):\s", re.M)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def dirs():
    out = []
    for d in sorted(RUNS.glob("*-r0-*")):
        out.append(("s013", d))
    for d in sorted(M1.glob("*-r0-*")):
        if d.name.startswith(("v2-", "nllb600-")):
            out.append(("m1", d))
    return out


def main():
    print(json.dumps({"eval_sentences_sha": sha(SENT), "score_meta_sha": sha(META)}))
    rows = [json.loads(x) for x in SENT.read_text(encoding="utf-8-sig").splitlines() if x.strip()]
    expect = {l: [r["sentence_id"] for r in rows if r["language"] == l] for l in ("vi", "en")}
    print(json.dumps({"expected_counts": {k: len(v) for k, v in expect.items()}}))
    for src, d in dirs():
        man = json.loads((d / "text_eval_manifest.json").read_text(encoding="utf-8"))
        res = json.loads((d / "text_translation_result.json").read_text(encoding="utf-8"))
        s = man["direction"]["source_lang"]
        rec = {"src": src, "run": d.name, "sentences_copy_sha": sha(d / "sentences.jsonl"),
               "ids_match_order": man["sentence_ids"] == expect[s],
               "items_match_ids": [i["source"] for i in res["items"]] == [next(r["text"] for r in rows if r["sentence_id"] == x) for x in man["sentence_ids"]],
               "n": len(res["items"])}
        sc = d / "text_score.json"
        if sc.exists():
            j = json.loads(sc.read_text(encoding="utf-8"))
            rec["comet_model"] = j.get("comet_model")
            rec["chrf_settings"] = {k: v for k, v in j.items() if "chrf" in k.lower() and not isinstance(v, (dict, list))}
            rec["score_keys"] = [k for k in j if k not in ("sentences", "items")][:12]
        env = d / "environment.json"
        if env.exists():
            e = json.loads(env.read_text(encoding="utf-8"))
            rec.update({k: e.get(k) for k in ("compute_type", "beam_size", "threads", "max_decoding_length", "device")})
            rec["libs"] = e.get("libraries")
        rec["engine_version"] = res["engine_version"]
        rec["tag_leaks"] = [i["index"] for i in res["items"] if TAGS.search(i["translation"])]
        rec["empty"] = [i["index"] for i in res["items"] if not i["translation"].strip()]
        rec["identical_to_source"] = sum(1 for i in res["items"] if i["translation"].strip() == i["source"].strip())
        print(json.dumps(rec, ensure_ascii=False))


if __name__ == "__main__":
    main()
