"""S-015: paired COMET analysis (S2 margins), output-format artefacts, and the side-by-side spot check (items 3, 8, 9).

  survey python -I scripts/survey_review/analyze.py
Writes results/survey/s015_paired.json and results/survey/s015_spotcheck.md. Reads run directories; never modifies them.
"""
import glob
import json
import random
import re
import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[2]
RUNS = r"E:\LiveTranslate_models\s013_runs"
M1 = r"E:\LiveTranslate_work\out"
SENT = r"E:\LiveTranslate_work\script\eval_sentences.jsonl"
SEED = 20261111

SYSTEMS = {  # label -> glob per direction (beam 1 / greedy, 2 threads)
    "envit5 greedy (M1 engine)": {"vi": rf"{M1}\v2-vi-1-r0-*", "en": rf"{M1}\v2-en-1-r0-*"},
    "NLLB-600M b1": {"vi": rf"{M1}\nllb600-b1-vi-r0-*", "en": rf"{M1}\nllb600-b1-en-r0-*"},
    "NLLB-1.3B b1": {"vi": rf"{RUNS}\nllb13b-b1-t2-vi-r0-*", "en": rf"{RUNS}\nllb13b-b1-t2-en-r0-*"},
    "MADLAD-3B b1": {"vi": rf"{RUNS}\madlad3b-b1-t2-vi-r0-*", "en": rf"{RUNS}\madlad3b-b1-t2-en-r0-*"},
}
CANDIDATES = {  # label -> glob per direction
    "MADLAD-3B b1 t2": {"vi": rf"{RUNS}\madlad3b-b1-t2-vi-r0-*", "en": rf"{RUNS}\madlad3b-b1-t2-en-r0-*"},
    "MADLAD-3B b4 t2": {"vi": rf"{RUNS}\madlad3b-b4-t2-vi-r0-*", "en": rf"{RUNS}\madlad3b-b4-t2-en-r0-*"},
    "NLLB-1.3B b1 t2": {"vi": rf"{RUNS}\nllb13b-b1-t2-vi-r0-*", "en": rf"{RUNS}\nllb13b-b1-t2-en-r0-*"},
    "NLLB-1.3B b4 t2": {"vi": rf"{RUNS}\nllb13b-b4-t2-vi-r0-*", "en": rf"{RUNS}\nllb13b-b4-t2-en-r0-*"},
}
BASE = {"vi": rf"{M1}\v2-vi-1-r0-*", "en": rf"{M1}\v2-en-1-r0-*"}


def jl(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def d(pattern):
    return glob.glob(pattern)[0]


def comets(run_dir):
    return {s["sentence_id"]: s["comet"] for s in jl(Path(run_dir) / "text_score.json")["sentence_scores"]}


def paired(base_dir, cand_dir, rng):
    b, c = comets(base_dir), comets(cand_dir)
    ids = list(b)
    assert ids == list(c)
    diff = [c[i] - b[i] for i in ids]
    n = len(diff)
    boots = sorted(statistics.fmean(rng.choices(diff, k=n)) for _ in range(4000))
    return {"n": n, "mean_diff": round(statistics.fmean(diff), 4), "se": round(statistics.stdev(diff) / n ** 0.5, 4),
            "ci95_bootstrap": [round(boots[100], 4), round(boots[3899], 4)],
            "wins": sum(x > 0 for x in diff), "losses": sum(x < 0 for x in diff), "ties": sum(x == 0 for x in diff)}


def main():
    rng = random.Random(SEED)
    out = {"seed": SEED, "s2_margin": 0.010, "paired_vs_envit5_greedy": {}}
    for label, g in CANDIDATES.items():
        out["paired_vs_envit5_greedy"][label] = {s: paired(d(BASE[s]), d(g[s]), rng) for s in ("vi", "en")}
    # detokenisation artefacts per run (counts of sentences)
    art = {}
    pats = {"space_before_punct": re.compile(r"\s[,.;:!?](\s|$)"), "double_space": re.compile(r"  "),
            "leading_or_trailing_ws": re.compile(r"^\s|\s$"), "replacement_char": re.compile("\ufffd"), "angle_tag": re.compile(r"<[^>]+>")}
    for label, g in {**SYSTEMS, **CANDIDATES}.items():
        for s in ("vi", "en"):
            res = jl(Path(d(g[s])) / "text_translation_result.json")
            art[f"{label}|{s}"] = {k: sum(1 for i in res["items"] if p.search(i["translation"])) for k, p in pats.items()}
    refs = {}
    for line in Path(SENT).read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            r = json.loads(line)
            refs[r["sentence_id"]] = r
    for s in ("vi", "en"):
        art[f"reference|{s}"] = {k: sum(1 for r in refs.values() if r["language"] == s and r["reference_translation"] and p.search(r["reference_translation"])) for k, p in pats.items()}
    out["detok_artefacts_sentence_counts"] = art
    (ROOT / "results" / "survey" / "s015_paired.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    # spot check
    lines = ["# S-015 spot check (no judgement)", "",
             f"15 random sentences per direction, `random.Random({SEED})`, beam 1 / greedy, 2 threads. Source and reference from `eval_sentences.jsonl`.", ""]
    for s, name in (("vi", "vi→en"), ("en", "en→vi")):
        ids = [i for i, r in refs.items() if r["language"] == s]
        pick = random.Random(SEED + (1 if s == "en" else 0)).sample(ids, 15)
        pick.sort(key=ids.index)
        tr = {lab: {i["source"]: i["translation"] for i in jl(Path(d(g[s])) / "text_translation_result.json")["items"]} for lab, g in SYSTEMS.items()}
        lines += [f"## {name}", ""]
        for sid in pick:
            r = refs[sid]
            lines += [f"### {sid}", f"- source: {r['text']}", f"- reference: {r['reference_translation']}"]
            lines += [f"- {lab}: {tr[lab][r['text']]}" for lab in SYSTEMS]
            lines.append("")
    (ROOT / "results" / "survey" / "s015_spotcheck.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
