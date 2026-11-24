"""B-019b: 3-column table (B-015v3 off, B-019 on pre-E-029, B-019b on post-E-029); V2 check; log index. Dev only."""
import csv, glob, json, collections
R = "E:/LiveTranslate/results/bench"; W = "E:/LiveTranslate_work"
ld = lambda p: json.load(open(p, encoding="utf8"))
f = lambda x, n=3: "n/a" if x is None else f"{x:.{n}f}"
def pct(v, q): v = sorted(v); return v[min(len(v) - 1, int(round(q * (len(v) - 1))))] if v else None
def v2(ev):
    n = 0; last_fc = None
    for e in ev:
        if e["event"] == "forced_cut": last_fc = e["stream_ms"]
        elif e["event"] == "speech_end": last_fc = None
        elif e["event"] == "sentence_committed" and last_fc is not None and "reason=pause" in (e["detail"] or "") and 0 <= e["stream_ms"] - last_fc <= 200:
            n += 1
    return n
idx = {}; rows = []
for k in ["vi", "en", "ru", "en-l2vi"]:
    sc3 = {"off B-015v3": ld(f"{R}/b015v3_scores_{k}.json")[0], "on B-019": ld(f"{R}/b019_scores_{k}_on.json")[0], "on B-019b": ld(f"{R}/b019b_scores_{k}_on.json")[0]}
    run_on = sorted(glob.glob(f"{W}/out_b019b_{k}_on/*"))[0]; run_old = sorted(glob.glob(f"{W}/out_b019_{k}_on/*"))[0]; run_off = sorted(glob.glob(f"{W}/out_b015v3_{k}/*"))[0]
    man = ld(run_on + "/run_manifest.json")
    ev = [json.loads(l) for l in open(run_on + "/log_events.jsonl", encoding="utf8")]
    ev_old = [json.loads(l) for l in open(run_old + "/log_events.jsonl", encoding="utf8")]
    pa = [e["value_ms"] for e in ev if e["event"] == "punct_applied"]
    rs = collections.Counter(e["detail"].split(";")[0] for e in ev if e["event"] == "sentence_committed")
    mem = list(csv.DictReader(open(f"{R}/b019b_mem_{k}_on.csv")))
    ws = max(float(r["ws_mb"]) for r in mem); cm = max(float(r["commit_mb"]) for r in mem); pr = sorted({r["priority"] for r in mem})
    rss = [json.loads(l)["rss_mb"] for l in open(run_on + "/resource_samples.jsonl")]
    for tag, d in sc3.items():
        b = d["boundary"]["overall"]; fin = d["finalize_ms"]
        rows.append(f"| {k} | {tag} | {d['segments_scored']} | {f(b['f1'])} | {f(b['precision'],2)}/{f(b['recall'],2)} | {fin['median']:.0f}/{fin['p95']:.0f} | {f(d['fragmented_ratio'])} | {f(d['segment_length']['over_long_words_ratio'])} |")
    idx[k] = {"set": f"v5dev-{k}-longform-v3", "flag_on_run_dir": run_on, "flag_on_log": run_on + "/log_events.jsonl",
              "flag_on_runs_json": f"{R}/b019b_run_all.log (stdout of bench run in b019b_runs_{k}_on.json)", "flag_on_scores": f"{R}/b019b_scores_{k}_on.json",
              "b019_log": run_old + "/log_events.jsonl", "flag_off_log": run_off + "/log_events.jsonl", "mem_csv": f"{R}/b019b_mem_{k}_on.csv"}
    idx[k]["_summary"] = {"audio_min": round(man["session"]["audio_duration_ms"] / 60000, 1), "punct_applied_n": len(pa), "punct_applied_p50_ms": round(pct(pa, .5), 1), "punct_applied_p95_ms": round(pct(pa, .95), 1),
        "commit_reasons": dict(rs), "forced_cut_n": sum(e["event"] == "forced_cut" for e in ev), "v2_pause_after_forced_cut_stream_200ms": v2(ev), "v2_in_b019_for_reference": v2(ev_old),
        "ws_peak_mb": ws, "commit_peak_mb": cm, "rss_peak_mb_bench_sampler": max(rss), "priority_seen": pr,
        "ended_reason": man["session"]["ended_reason"], "error_code": man["session"]["error_code"], "chunks_dropped": man["session"].get("chunks_dropped")}
json.dump(idx, open(f"{R}/b019b_log_index_stream.json", "w"), indent=1)
hdr = "| set | column | segments | boundary F1 (time) | P/R | finalize p50/p95 ms | fragmented | >30 words |\n|---|---|---|---|---|---|---|---|"
out = hdr + "\n" + "\n".join(rows) + "\n\n```json\n" + json.dumps({k: v["_summary"] for k, v in idx.items()}, indent=1) + "\n```\n"
open(f"{R}/b019b_tables_stream.md", "w", encoding="utf8").write(out); print(out)
