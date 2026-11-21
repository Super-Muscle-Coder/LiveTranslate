import json, re, sys, unicodedata
from pathlib import Path
FL = Path(r"E:\LiveTranslateData\public\flores200\flores200_dataset")
DS = Path(r"E:\LiveTranslateData\datasets")
LANG = {"vi": "vie_Latn", "en": "eng_Latn", "ru": "rus_Cyrl"}
def norm(s):
    s = unicodedata.normalize("NFKC", s).casefold()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", "", s)).strip()
def load(split, code):
    return (FL / split / f"{code}.{split}").read_text(encoding="utf-8").split("\n")[:-0 or None]
out = {}
for s, code in LANG.items():
    assert "test" not in str(DS / f"v5dev-{s}-longform-v3")
    key = json.load(open(DS / f"v5dev-{s}-longform-v3" / "answer_key.json", encoding="utf-8"))
    utts = {}
    for c in key["clips"]:
        for u in c["utterances"]:
            utts[u["source_id"]] = u["reference_text"]
    flo = {sp: [l for l in load(sp, code)] for sp in ("dev", "devtest")}
    idx = {}
    for sp, lines in flo.items():
        for i, l in enumerate(lines):
            if l.strip():
                idx.setdefault(norm(l), []).append((sp, i))
    n = len(utts); text_hit = 0; id_hit = {"dev0": 0, "dev1": 0, "devtest0": 0, "devtest1": 0}
    cross = {t: 0 for t in ("vie_Latn", "eng_Latn", "rus_Cyrl", "deu_Latn")}
    unmatched = []
    for sid, ref in utts.items():
        hits = idx.get(norm(ref), [])
        if hits: text_hit += 1
        else: unmatched.append((sid, ref[:70]))
        try: k = int(sid)
        except ValueError: k = None
        if k is not None:
            for sp in ("dev", "devtest"):
                for off in (0, 1):
                    j = k - off
                    if 0 <= j < len(flo[sp]) and norm(flo[sp][j]) == norm(ref): id_hit[f"{sp}{off}"] += 1
        if hits:
            sp, i = hits[0]
            for t in cross:
                if (FL / sp / f"{t}.{sp}").exists(): cross[t] += 1
    out[s] = {"utterances_unique": n, "text_match": text_hit, "text_match_rate": round(text_hit / n, 4),
              "id_equals_flores_line": id_hit, "id_non_numeric": sum(1 for sid in utts if not str(sid).isdigit()),
              "splits_hit": {sp: sum(1 for sid, ref in utts.items() if any(h[0] == sp for h in idx.get(norm(ref), []))) for sp in ("dev", "devtest")},
              "unmatched_examples": unmatched[:3]}
    print(s, json.dumps(out[s], ensure_ascii=False))
json.dump(out, open(r"E:\LiveTranslate_work\e025_flores_check.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# --- second part: relation between FLEURS id and FLORES devtest line; cross-language agreement
res = {}
for s, code in LANG.items():
    key = json.load(open(DS / f"v5dev-{s}-longform-v3" / "answer_key.json", encoding="utf-8"))
    lines = [l for l in load("devtest", code)]
    index = {norm(l): i for i, l in enumerate(lines) if l.strip()}
    pairs = {}
    for c in key["clips"]:
        for u in c["utterances"]:
            pairs[int(u["source_id"])] = index[norm(u["reference_text"])]
    res[s] = pairs
    diffs = sorted({p - i for i, p in ((i, i) for i in [])})
for s in res:
    d = {}
    for sid, fl in res[s].items(): d.setdefault(sid - fl, 0); d[sid - fl] += 1
    print(s, "distinct (fleurs_id - flores_line):", len(d), "most common", sorted(d.items(), key=lambda x: -x[1])[:3])
# same FLORES line present in several languages' dev sets -> same FLEURS id?
agree = tot = 0
for a, b in (("vi", "en"), ("vi", "ru"), ("en", "ru")):
    inv_a = {fl: sid for sid, fl in res[a].items()}
    inv_b = {fl: sid for sid, fl in res[b].items()}
    common = set(inv_a) & set(inv_b)
    same = sum(inv_a[f] == inv_b[f] for f in common)
    print(a, b, "FLORES lines in both dev sets:", len(common), "same FLEURS id:", same)
# FLORES target coverage for translation references
for t in ("eng_Latn", "rus_Cyrl", "vie_Latn", "deu_Latn"):
    n = len(load("devtest", t)); empty = sum(1 for l in load("devtest", t) if not l.strip()); print(t, "devtest lines", n, "blank", empty)
