"""Check and convert the v3 dev-set script (.plans/owner/v3_dev/topic*.md).

Orchestrator tool: stdlib only, Python 3.10+. Not product code.

  python v3_script_tool.py check  <dir>
  python v3_script_tool.py hash   <dir>            (freeze: writes <dir>/SHA256SUMS.txt)
  python v3_script_tool.py build  <dir> <out_dir>  (refuses if SHA256SUMS.txt missing or differs)

`build` writes, per topic, a turn-level JSONL for dataset_tools (dt.py) with keys
exactly: sentence_id, language, genre, text, reference_translation,
translation_target_lang, terms (list of {term, acceptable_translations});
one sentence-level JSONL for scoring (sentences.jsonl, with topic/turn/ref_by); and
eval_sentences.jsonl in the contract type text_eval_sentence (2.1.0) for bench text-eval, and score_meta.jsonl
(planned text_score_meta rows of contract 2.2.0, input of bench text-score).
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

GENRE = {1: "work", 2: "conversation", 3: "conversation", 4: "lecture", 5: "conversation", 6: "lecture"}  # t5/t6 = test set (owner 13/11)
TARGET = {"vi": "en", "en": "vi"}
HEAD = re.compile(r"^## (t(\d)-(\d\d)) · (vi|en) · (.+)$")
LINE = re.compile(r"^(\d+)\. (.+?) \|\|(\*?) (.+)$")


def parse_topic(path: Path):
    turns, cur = [], None
    for n, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.rstrip()
        m = HEAD.match(line)
        if m:
            cur = {"id": m[1], "topic": int(m[2]), "turn": int(m[3]), "lang": m[4],
                   "speaker": m[5], "sents": [], "terms": [], "where": f"{path.name}:{n}"}
            turns.append(cur)
            continue
        if cur is None:
            continue
        m = LINE.match(line)
        if m:
            cur["sents"].append({"idx": int(m[1]), "text": m[2], "ref": m[4],
                                 "ref_by": "owner" if m[3] else "orchestrator_draft"})
        elif line.startswith("terms:"):
            for part in line[6:].split(";"):
                if "=" in part:
                    src, acc = part.split("=", 1)
                    cur["terms"].append({"source": src.strip(),
                                         "accepted": [a.strip() for a in acc.split("/") if a.strip()]})
        elif line and re.match(r"^\d+\. ", line):
            cur["problems"] = cur.get("problems", []) + [f"{path.name}:{n}: bad sentence line"]
    return turns


def load(d: Path):
    if not d.is_dir():
        sys.exit(f"error: folder not found: {d}")
    files = sorted(d.glob("topic*.md"))
    if not files:
        sys.exit(f"error: no topic*.md files in {d}")
    return [t for f in files for t in parse_topic(f)]


def check(d: Path) -> int:
    turns = load(d)
    bad, counts, own = [], {}, {"vi": 0, "en": 0}
    for t in turns:
        bad += t.get("problems", [])
        if not t["sents"]:
            bad.append(f"{t['where']}: turn {t['id']} has no sentences")
        for s in t["sents"]:
            counts[(t["topic"], t["lang"])] = counts.get((t["topic"], t["lang"]), 0) + 1
            if s["ref_by"] == "owner":
                own[t["lang"]] += 1
            if "||" in s["text"] or "||" in s["ref"]:
                bad.append(f"{t['where']}: stray || in {t['id']}")
    if not turns:
        bad.append("no turns parsed (check the '## tN-NN · vi|en · Speaker' headings)")
    unknown = sorted({t["topic"] for t in turns} - set(GENRE))
    if unknown:
        bad.append(f"topic number(s) {unknown} have no genre in GENRE (ask the Orchestrator)")
    ids = [t["id"] for t in turns]
    if len(ids) != len(set(ids)):
        bad.append("duplicate turn ids")
    for k in sorted(counts):
        print(f"topic {k[0]} {k[1]}: {counts[k]} sentences")
    print(f"owner-rewritten (||*): vi-source {own['vi']}, en-source {own['en']}")
    for b in bad:
        print("PROBLEM:", b)
    print("OK" if not bad else f"{len(bad)} problem(s)")
    return 1 if bad else 0


HASH_FILE = "SHA256SUMS.txt"


def _digests(d: Path) -> dict[str, str]:
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.glob("topic*.md"))}


def write_hashes(d: Path) -> int:
    if check(d) != 0:
        return 1
    lines = [f"{h}  {n}" for n, h in _digests(d).items()]
    (d / HASH_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
    print(f"wrote {d / HASH_FILE}")
    return 0


def verify_hashes(d: Path) -> bool:
    hf = d / HASH_FILE
    if not hf.exists():
        print(f"error: {hf} missing; run `hash` first (script must be frozen before build)")
        return False
    want = {}
    for line in hf.read_text(encoding="utf-8").splitlines():
        if line.strip():
            h, n = line.split(None, 1)
            want[n.strip()] = h
    have = _digests(d)
    if want != have:
        for n in sorted(set(want) | set(have)):
            if want.get(n) != have.get(n):
                print(f"error: {n} differs from {HASH_FILE} (script changed after freeze)")
        return False
    print(f"hashes OK ({len(have)} files)")
    return True


def build(d: Path, out: Path) -> int:
    if not verify_hashes(d):
        return 1
    if check(d):
        return 1
    out.mkdir(parents=True, exist_ok=True)
    by_topic: dict[int, list] = {}
    for t in load(d):
        by_topic.setdefault(t["topic"], []).append(t)
    sent_rows = []
    for tp, turns in by_topic.items():
        with (out / f"topic{tp}_turns.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for t in turns:
                row = {"sentence_id": t["id"], "language": t["lang"], "genre": GENRE[tp],
                       "text": " ".join(s["text"] for s in t["sents"]),
                       "reference_translation": " ".join(s["ref"] for s in t["sents"]),
                       "translation_target_lang": TARGET[t["lang"]],
                       "terms": [{"term": x["source"], "acceptable_translations": x["accepted"]} for x in t["terms"]]}
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                for s in t["sents"]:
                    sent_rows.append({"topic": tp, "turn": t["id"], "idx": s["idx"],
                                      "speaker": t["speaker"], "language": t["lang"],
                                      "genre": GENRE[tp], "text": s["text"],
                                      "reference_translation": s["ref"],
                                      "translation_target_lang": TARGET[t["lang"]],
                                      "terms": t["terms"], "ref_by": s["ref_by"]})
    with (out / "sentences.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for r in sent_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    # text_eval_sentence (contract 2.1.0): exactly these keys, input of bench text-eval.
    with (out / "eval_sentences.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for r in sent_rows:
            f.write(json.dumps({"sentence_id": f"{r['turn']}-{r['idx']}", "language": r["language"], "text": r["text"],
                                "reference_translation": r["reference_translation"],
                                "translation_target_lang": r["translation_target_lang"]}, ensure_ascii=False) + "\n")
    # text_score_meta (planned contract 2.2.0, input of bench text-score): one row per eval sentence, same order.
    # owner_reference: true for lines marked ||* (rewritten by the owner). terms: only the turn's terms whose
    # source form occurs in this sentence's source text (NFC, casefold), so terms_total counts what the sentence needs.
    import unicodedata
    fold = lambda s: unicodedata.normalize("NFC", s).casefold()
    unmatched = 0
    with (out / "score_meta.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for r in sent_rows:
            terms = [x for x in r["terms"] if fold(x["source"]) in fold(r["text"])]
            f.write(json.dumps({"sentence_id": f"{r['turn']}-{r['idx']}", "owner_reference": r["ref_by"] == "owner",
                                "terms": [{"term": x["source"], "acceptable_translations": x["accepted"]} for x in terms]},
                               ensure_ascii=False) + "\n")
    seen = {(r["turn"], x["source"]) for r in sent_rows for x in r["terms"] if fold(x["source"]) in fold(r["text"])}
    for r in sent_rows:
        for x in r["terms"]:
            if (r["turn"], x["source"]) not in seen:
                unmatched += 1
                seen.add((r["turn"], x["source"]))
                print(f"warning: term '{x['source']}' of {r['turn']} occurs in no sentence of that turn")
    print(f"wrote {len(by_topic)} turn files + sentences.jsonl ({len(sent_rows)} sentences) + score_meta.jsonl to {out}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "check":
        sys.exit(check(Path(a[1])))
    if len(a) == 2 and a[0] == "hash":
        sys.exit(write_hashes(Path(a[1])))
    if len(a) == 3 and a[0] == "build":
        sys.exit(build(Path(a[1]), Path(a[2])))
    print(__doc__)
    sys.exit(2)
