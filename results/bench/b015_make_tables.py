"""B-015: dựng bảng cho báo cáo từ b015_scores_*.json và log của các lần chạy dev (chỉ dev)."""
import glob, json
SETS = ["vi", "en", "ru", "en-l2vi"]
def load(k): return json.load(open(f"E:/LiveTranslate/results/bench/b015_scores_{k}.json", encoding="utf8"))
out = []
f = lambda x, n=3: f"{x:.{n}f}"
out.append("| bộ | lần | câu chốt | giây trung vị/p90/p99/max | từ trung vị/p90/p99/max | >15 s | >30 từ | cắt vụn | F1 ranh giới (P/R) | chốt câu p50/p95 (ms) |\n|---|---|---|---|---|---|---|---|---|---|")
for k in SETS:
    for i, d in enumerate(load(k)):
        s = d["segment_length"]; b = d["boundary"]["overall"]; fin = d["finalize_ms"]
        sec = "/".join(f(s["seconds"][x], 1) for x in ("median", "p90", "p99", "max")); w = "/".join(f(s["words"][x], 0) for x in ("median", "p90", "p99", "max"))
        out.append(f"| v5dev-{k} | r{i} | {d['segments_scored']} | {sec} | {w} | {f(s['over_long_seconds_ratio'])} | {f(s['over_long_words_ratio'])} | {f(d['fragmented_ratio'])} | {f(b['f1'])} ({f(b['precision'],2)}/{f(b['recall'],2)}) | {fin['median']:.0f}/{fin['p95']:.0f} |")
out.append("\nF1 ranh giới theo mức khoảng lặng (lần r0; trong ngoặc: tp/fp/fn)\n\n| bộ | " + " | ".join(f"{g} ms" for g in (150, 250, 350, 600, 900)) + " |\n|---|---|---|---|---|---|")
for k in SETS:
    d = load(k)[0]; row = {g["gap_ms"]: g["score"] for g in d["boundary"]["by_gap_ms"]}
    out.append(f"| v5dev-{k} | " + " | ".join(f"{f(row[g]['f1'],2)} ({row[g]['true_positive']}/{row[g]['false_positive']}/{row[g]['false_negative']})" for g in (150, 250, 350, 600, 900)) + " |")
out.append("\nF1 dấu câu (lần r0; precision/recall trong ngoặc)\n\n| bộ | `.` | `,` | `?` | `!` |\n|---|---|---|---|---|")
for k in SETS:
    d = load(k)[0]
    if d["punctuation"] is None: out.append(f"| v5dev-{k} | không có dấu | | | |"); continue
    out.append(f"| v5dev-{k} | " + " | ".join(f"{f(p['score']['f1'],2)} ({f(p['score']['precision'],2)}/{f(p['score']['recall'],2)})" for p in d["punctuation"]) + " |")
rows = []
for k in SETS:
    run = sorted(d for d in glob.glob(f"E:/LiveTranslate_work/out_b015_{k}/*") if glob.glob(d + "/run_manifest.json"))[0]
    for l in open(run + "/log_events.jsonl", encoding="utf8"):
        e = json.loads(l)
        if e["event"] == "final_emitted" and (e["text"] or "").strip(): rows.append((len(e["text"].split()), k, e["text"]))
rows.sort(reverse=True)
out.append("\n5 câu chốt dài nhất theo số từ (dev, lần r0 mỗi bộ, cắt tại 30 từ)\n")
for n, k, t in rows[:5]:
    w = t.split(); out.append(f"- v5dev-{k}, {n} từ: " + " ".join(w[:30]) + (" …" if n > 30 else ""))
print("\n".join(out))
