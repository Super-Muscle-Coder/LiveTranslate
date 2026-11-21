"""B-015 v3: compare old (-v1 sets, run r0) vs new (-v3 sets); dev only."""
import glob, json
R = "E:/LiveTranslate/results/bench"
SETS = ["vi", "en", "ru", "en-l2vi"]
ld = lambda p: json.load(open(p, encoding="utf8"))
f = lambda x, n=3: "n/a" if x is None else f"{x:.{n}f}"
def metrics(d):
    s = d["segment_length"]; b = d["boundary"]["overall"]; fin = d["finalize_ms"]
    m = {"segments": d["segments_scored"], "sec med/p90/p99/max": "/".join(f(s["seconds"][x], 1) for x in ("median", "p90", "p99", "max")),
         "words med/p90/p99/max": "/".join(f(s["words"][x], 0) for x in ("median", "p90", "p99", "max")),
         ">15 s": f(s["over_long_seconds_ratio"]), ">30 words": f(s["over_long_words_ratio"]), "fragmented": f(d["fragmented_ratio"]),
         "boundary F1": f(b["f1"]), "boundary P/R": f"{f(b['precision'],2)}/{f(b['recall'],2)}", "finalize p50/p95 ms": f"{fin['median']:.0f}/{fin['p95']:.0f}"}
    for g in d["boundary"]["by_gap_ms"]:
        m[f"F1 gap {g['gap_ms']}"] = f(g["score"]["f1"], 2)
    p = d["punctuation"]
    for ch in ".,?!":
        m[f"punct F1 {ch}"] = "no marks" if p is None else next((f(x["score"]["f1"], 2) for x in p if x.get("mark", x.get("char")) == ch), "?")
    return m
out = []
for k in SETS:
    old = metrics(ld(f"{R}/b015_scores_{k}.json")[0]); new = metrics(ld(f"{R}/b015v3_scores_{k}.json")[0])
    out.append(f"\n**v5dev-{k}** (old = `v5dev-{k}-longform` run r0, new = `v5dev-{k}-longform-v3`)\n\n| metric | old | new |\n|---|---|---|")
    for key in old: out.append(f"| {key} | {old[key]} | {new[key]} |")
rows = []
for k in SETS:
    run = sorted(d for d in glob.glob(f"E:/LiveTranslate_work/out_b015v3_{k}/*") if glob.glob(d + "/run_manifest.json"))[0]
    for l in open(run + "/log_events.jsonl", encoding="utf8"):
        e = json.loads(l)
        if e["event"] == "final_emitted" and (e["text"] or "").strip(): rows.append((len(e["text"].split()), k, e["text"]))
rows.sort(reverse=True)
out.append("\n5 longest finalized segments by words (dev -v3 sets, cut at 30 words)\n")
for n, k, t in rows[:5]:
    w = t.split(); out.append(f"- v5dev-{k}-v3, {n} words: " + " ".join(w[:30]) + (" …" if n > 30 else ""))
print("\n".join(out))
