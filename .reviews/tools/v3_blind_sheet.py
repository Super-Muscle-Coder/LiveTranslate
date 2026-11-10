"""Blind grading sheet for the v3 dev set (Orchestrator tool: stdlib only, Python 3.10+; not product code).

  python v3_blind_sheet.py pick   --eval eval_sentences.jsonl --n 100 --seed 20261110 --out pick.json [--google-out google_paste.txt]
  python v3_blind_sheet.py sheet  --pick pick.json --eval eval_sentences.jsonl --out-dir DIR
                                  --sys LABEL=RUN_DIR [--sys ...] [--tsv LABEL=FILE.tsv ...] [--seed N]
                                  [--repeat-percent 10]
  python v3_blind_sheet.py decode --key DIR/key.json --grades DIR/sheet.csv --baseline LABEL [--meta score_meta.jsonl] [--out summary.md]
  python v3_blind_sheet.py compare --key DIR/key.json --grades OWNER.csv --second ORCH.csv [--out compare.md]

pick   chooses the grading sample (fixed seed, balanced over directions and topics) and optionally the text to paste
       into an online translator (--google-out STEM: STEM_vi.txt / STEM_en.txt, one source sentence per line, never references,
       plus .ids files in the same order).
join   python v3_blind_sheet.py join --ids STEM_vi.ids --lines translated_vi.txt --out google.tsv
       turns the translator's output lines (same order, one per source line) back into the TSV that `sheet --tsv` reads.
sheet  collects each system's translation of the sampled sentences (a bench text-eval / S-012 run directory, or a TSV
       "sentence_id<TAB>translation" file pasted back by the owner), shuffles sentences and candidates, hides system
       labels and references. Writes sheet.csv (to grade), reference.csv (open only AFTER grading) and key.json (do not open).
       About --repeat-percent of the candidate rows appear a second time under a new item id, at a random position (hidden
       consistency check); the optional column doan_he lets the grader write which system they think it is (E2).
decode joins the grades with the key: means per system, direction and criterion (and on the owner-source subset, i.e.
       sentences whose SOURCE the owner rewrote, when --meta is given; references are AI-written everywhere), win/tie/loss
       against a baseline, grader consistency on the hidden repeats, and the guess table. Repeats never enter the means.
compare  two graders on the same sheet (owner = gate score, Orchestrator = second opinion, v3_scope D4): agreement per
       criterion and the items where they differ by 2 or more.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

CRITERIA = ["nghia", "tu_nhien", "ngu_canh", "thuat_ngu"]
SHEET_COLUMNS = ["item_id", "source", "translation"] + CRITERIA + ["ghi_chu", "doan_he"]


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                sys.exit(f"{path.name}:{n}: not valid JSON")
    return rows


def topic_of(sentence_id: str) -> str:
    return sentence_id.split("-")[0]


def pick(args) -> int:
    rows = read_jsonl(Path(args.eval))
    rng = random.Random(args.seed)
    by_lang: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_lang[r["language"]][topic_of(r["sentence_id"])].append(r["sentence_id"])
    langs = sorted(by_lang)
    chosen: dict[str, list[str]] = {}
    for i, lang in enumerate(langs):
        quota = args.n // len(langs) + (1 if i < args.n % len(langs) else 0)
        pools = {t: sorted(ids) for t, ids in sorted(by_lang[lang].items())}
        for ids in pools.values():
            rng.shuffle(ids)
        picked: list[str] = []
        while len(picked) < quota and any(pools.values()):
            for t in list(pools):                      # round robin over topics keeps the sample balanced
                if pools[t] and len(picked) < quota:
                    picked.append(pools[t].pop())
        chosen[lang] = sorted(picked)
    out = {"seed": args.seed, "n": sum(len(v) for v in chosen.values()), "source_languages": chosen}
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"picked {out['n']} sentences: " + ", ".join(f"{k}={len(v)}" for k, v in chosen.items()))
    if args.google_out:
        # One file per source language: one source sentence per line (no ids), plus a .ids file with the ids in the same order.
        text = {r["sentence_id"]: r["text"] for r in rows}
        stem = Path(args.google_out)
        for lang, ids in chosen.items():
            (stem.parent / f"{stem.stem}_{lang}.txt").write_text("\n".join(text[i] for i in ids) + "\n", encoding="utf-8", newline="\n")
            (stem.parent / f"{stem.stem}_{lang}.ids").write_text("\n".join(ids) + "\n", encoding="utf-8", newline="\n")
            print(f"wrote {stem.stem}_{lang}.txt ({len(ids)} lines, sources only) and {stem.stem}_{lang}.ids")
    return 0


def join_lines(args) -> int:
    ids = Path(args.ids).read_text(encoding="utf-8").split()
    lines = [l.strip() for l in Path(args.lines).read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    if len(ids) != len(lines):
        sys.exit(f"{len(ids)} ids but {len(lines)} non-empty lines: one translated line per source line is required")
    with Path(args.out).open("a", encoding="utf-8", newline="\n") as f:
        f.writelines(f"{i}\t{l}\n" for i, l in zip(ids, lines))
    print(f"appended {len(ids)} rows to {args.out}")
    return 0


def load_run(run_dir: Path) -> dict[str, str]:
    manifest = json.loads((run_dir / "text_eval_manifest.json").read_text(encoding="utf-8-sig"))
    result = json.loads(Path(manifest["result_path"]).read_text(encoding="utf-8-sig"))
    ids = manifest["sentence_ids"]
    items = result["items"]
    if len(items) != len(ids):
        sys.exit(f"{run_dir}: result has {len(items)} items, manifest {len(ids)} ids")
    return {ids[it["index"]]: it["translation"] for it in items}


def load_tsv(path: Path) -> dict[str, str]:
    out = {}
    for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        if "\t" not in line:
            sys.exit(f"{path.name}:{n}: expected 'sentence_id<TAB>translation'")
        key, value = line.split("\t", 1)
        out[key.strip()] = value.strip()
    return out


def sheet(args) -> int:
    picked = json.loads(Path(args.pick).read_text(encoding="utf-8"))["source_languages"]
    ev = {r["sentence_id"]: r for r in read_jsonl(Path(args.eval))}
    systems: dict[str, dict[str, str]] = {}
    for spec in args.sys or []:
        label, _, path = spec.partition("=")
        systems.setdefault(label, {}).update(load_run(Path(path)))   # one run dir per direction: repeat --sys with the same label
    for spec in args.tsv or []:
        label, _, path = spec.partition("=")
        systems.setdefault(label, {}).update(load_tsv(Path(path)))
    if len(systems) < 2:
        sys.exit("need at least two systems to compare")
    rng = random.Random(args.seed)
    ids = [i for lang in sorted(picked) for i in picked[lang]]
    rng.shuffle(ids)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    key, sheet_rows, ref_rows, skipped = {}, [], [], 0
    for n, sid in enumerate(ids, 1):
        cands = [(label, tr[sid]) for label, tr in sorted(systems.items()) if sid in tr]
        if len(cands) < 2:
            skipped += 1
            continue
        rng.shuffle(cands)
        for k, (label, translation) in enumerate(cands):
            item = f"S{n:03d}-{chr(ord('A') + k)}"
            key[item] = {"sentence_id": sid, "system": label, "source_language": ev[sid]["language"]}
            sheet_rows.append({"item_id": item, "source": ev[sid]["text"], "translation": translation})
        ref_rows.append({"sentence_id": sid, "reference": ev[sid].get("reference_translation") or ""})
    n_rep = round(len(sheet_rows) * args.repeat_percent / 100)
    for j, src in enumerate(rng.sample(range(len(sheet_rows)), n_rep), 1):
        orig = sheet_rows[src]
        item = f"R{j:03d}"
        key[item] = {**key[orig["item_id"]], "repeat_of": orig["item_id"]}
        lo = min(len(sheet_rows), src + len(sheet_rows) // 3)       # place the repeat well after the original
        sheet_rows.insert(rng.randint(lo, len(sheet_rows)), {**orig, "item_id": item})
    with (out_dir / "sheet.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SHEET_COLUMNS)
        w.writeheader()
        for r in sheet_rows:
            w.writerow({**{c: "" for c in SHEET_COLUMNS}, **r})
    with (out_dir / "reference.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["sentence_id", "reference"])
        w.writeheader()
        w.writerows(ref_rows)
    (out_dir / "key.json").write_text(json.dumps(key, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"sheet.csv: {len(sheet_rows)} rows ({n_rep} hidden repeats) for {len(ref_rows)} sentences; skipped {skipped} (fewer than two systems)")
    print("Grade sheet.csv blind (1-5; leave thuat_ngu empty when the sentence has no terminology). Do not open key.json or reference.csv until done.")
    return 0


def read_grades(path: Path, key: dict) -> tuple[dict, dict]:
    grades: dict[str, dict[str, int | None]] = {}
    guesses: dict[str, str] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for n, row in enumerate(csv.DictReader(f), 2):
            item = row["item_id"]
            if item not in key:
                sys.exit(f"{path.name} line {n}: unknown item {item}")
            g = {}
            for c in CRITERIA:
                v = (row.get(c) or "").strip()
                if not v:
                    g[c] = None
                elif v in "12345" and len(v) == 1:
                    g[c] = int(v)
                else:
                    sys.exit(f"{path.name} line {n}: {c} must be 1-5 or empty, got '{v}'")
            grades[item] = g
            if (row.get("doan_he") or "").strip():
                guesses[item] = row["doan_he"].strip().lower()
    return grades, guesses


def consistency_lines(grades: dict, key: dict) -> list[str]:
    pairs = [(i, k["repeat_of"]) for i, k in key.items() if "repeat_of" in k and i in grades and k["repeat_of"] in grades]
    if not pairs:
        return []
    out = ["", "## Consistency on hidden repeats", "", "| criterion | pairs | same | differ by 1 | differ by >=2 |", "|---|---|---|---|---|"]
    for c in CRITERIA:
        d = [abs(grades[a][c] - grades[b][c]) for a, b in pairs if grades[a][c] is not None and grades[b][c] is not None]
        if d:
            out.append(f"| {c} | {len(d)} | {sum(x == 0 for x in d)} | {sum(x == 1 for x in d)} | {sum(x >= 2 for x in d)} |")
    return out


def compare(args) -> int:
    key = json.loads(Path(args.key).read_text(encoding="utf-8"))
    a, _ = read_grades(Path(args.grades), key)
    b, _ = read_grades(Path(args.second), key)
    lines = ["# Two graders (first = gate score, second = opinion)", "", "| criterion | items | same | differ by 1 | differ by >=2 |",
             "|---|---|---|---|---|"]
    far = []
    for c in CRITERIA:
        d = []
        for item in a:
            if item in b and "repeat_of" not in key[item] and a[item][c] is not None and b[item][c] is not None:
                x = abs(a[item][c] - b[item][c]); d.append(x)
                if x >= 2:
                    far.append(f"- {item} {c}: {a[item][c]} vs {b[item][c]} ({key[item]['sentence_id']})")
        if d:
            lines.append(f"| {c} | {len(d)} | {sum(x == 0 for x in d)} | {sum(x == 1 for x in d)} | {sum(x >= 2 for x in d)} |")
    lines += ["", "## Items differing by 2 or more (discuss, record both scores and reasons)", ""] + (far or ["(none)"])
    text = "\n".join(lines) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


def decode(args) -> int:
    key = json.loads(Path(args.key).read_text(encoding="utf-8"))
    owner: set[str] | None = None
    if args.meta:
        owner = {r["sentence_id"] for r in read_jsonl(Path(args.meta)) if r.get("owner_reference")}
    grades, guesses = read_grades(Path(args.grades), key)
    missing = [i for i, g in grades.items() if all(v is None for v in g.values())]
    if missing:
        print(f"warning: {len(missing)} items have no grade at all (first: {missing[0]})", file=sys.stderr)
    cells: dict[tuple, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for item, g in grades.items():
        k = key[item]
        if "repeat_of" in k:
            continue
        for subset in ("all",) + (("owner-source",) if owner is not None and k["sentence_id"] in owner else ()):
            for c, v in g.items():
                if v is not None:
                    cells[(k["system"], k["source_language"], subset)][c].append(v)
    lines = ["# Blind grading summary", "", "| system | source lang | subset | n | " + " | ".join(CRITERIA) + " |",
             "|---|---|---|---|" + "---|" * len(CRITERIA)]
    for (system, lang, subset), by_c in sorted(cells.items()):
        n = max(len(v) for v in by_c.values())
        means = [f"{sum(by_c[c]) / len(by_c[c]):.2f} (n={len(by_c[c])})" if by_c.get(c) else "-" for c in CRITERIA]
        lines.append(f"| {system} | {lang} | {subset} | {n} | " + " | ".join(means) + " |")
    if args.baseline:
        per: dict[str, dict[str, float]] = defaultdict(dict)
        for item, g in grades.items():
            if "repeat_of" in key[item]:
                continue
            vals = [v for v in g.values() if v is not None]
            if vals:
                per[key[item]["sentence_id"]][key[item]["system"]] = sum(vals) / len(vals)
        lines += ["", f"## Win / tie / loss against `{args.baseline}` (mean of the graded criteria per candidate)", "",
                  "| system | win | tie | loss |", "|---|---|---|---|"]
        others = sorted({s for d in per.values() for s in d} - {args.baseline})
        for other in others:
            w = t = l = 0
            for d in per.values():
                if args.baseline in d and other in d:
                    diff = d[other] - d[args.baseline]
                    w, t, l = w + (diff > 0.25), t + (abs(diff) <= 0.25), l + (diff < -0.25)
            lines.append(f"| {other} | {w} | {t} | {l} |")
        lines.append("")
        lines.append("A difference of at most 0.25 counts as a tie.")
    lines += consistency_lines(grades, key)
    if guesses:
        table: dict[tuple, int] = defaultdict(int)
        for item, gs in guesses.items():
            table[(key[item]["system"], gs)] += 1
        lines += ["", "## Guessed system (doan_he) against the true system", "", "| true system | guess | count |", "|---|---|---|"]
        lines += [f"| {t} | {g} | {n} |" for (t, g), n in sorted(table.items())]
    text = "\n".join(lines) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("pick")
    a.add_argument("--eval", required=True); a.add_argument("--n", type=int, default=100)
    a.add_argument("--seed", type=int, default=20261110); a.add_argument("--out", required=True)
    a.add_argument("--google-out")
    b = sub.add_parser("sheet")
    b.add_argument("--pick", required=True); b.add_argument("--eval", required=True); b.add_argument("--out-dir", required=True)
    b.add_argument("--sys", action="append"); b.add_argument("--tsv", action="append")
    b.add_argument("--seed", type=int, default=7); b.add_argument("--repeat-percent", type=float, default=10)
    j = sub.add_parser("join")
    j.add_argument("--ids", required=True); j.add_argument("--lines", required=True); j.add_argument("--out", required=True)
    c = sub.add_parser("decode")
    c.add_argument("--key", required=True); c.add_argument("--grades", required=True)
    c.add_argument("--baseline"); c.add_argument("--meta"); c.add_argument("--out")
    m = sub.add_parser("compare")
    m.add_argument("--key", required=True); m.add_argument("--grades", required=True); m.add_argument("--second", required=True)
    m.add_argument("--out")
    args = p.parse_args()
    return {"pick": pick, "join": join_lines, "sheet": sheet, "decode": decode, "compare": compare}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
