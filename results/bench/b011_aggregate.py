"""Pool engine-log metrics over all 5 dev sets per config (reads logs/resource samples only, no text)."""
import json, glob, math, statistics as st
W = "E:/LiveTranslate_work/out_b011/"
def p(v, q):
    v = sorted(v); return v[math.ceil(q * len(v)) - 1] if v else None
out = {}
for ms in (350, 450, 600):
    fin, dec, cpu, rss, finals, runs = [], [], [], 0, 0, 0
    for d in sorted(glob.glob(f"{W}b011-sil{ms}-r*")):
        runs += 1
        for l in open(d + "/log_events.jsonl", encoding="utf-8"):
            if '"final_emitted"' not in l: continue
            e = json.loads(l)
            if e["event"] != "final_emitted": continue
            finals += 1; fin.append(e["value_ms"])
            dec.append(float(e["detail"].split("decode_ms=")[1].split(";")[0]))
        for l in open(d + "/resource_samples.jsonl"):
            s = json.loads(l); cpu.append(s["cpu_percent"]); rss = max(rss, s["rss_mb"])
    out[ms] = dict(runs=runs, final_emitted=finals, per_run=round(finals / runs, 1),
                   fin_med=round(st.median(fin)), fin_p95=round(p(fin, .95)), fin_p99=round(p(fin, .99)),
                   dec_med=round(st.median(dec)), dec_p95=round(p(dec, .95)),
                   wait_vad=round(st.median(fin) - st.median(dec)), cpu_p95=round(p(cpu, .95), 1), rss_peak=rss)
json.dump(out, open("E:/LiveTranslate/results/bench/b011_aggregate.json", "w"), indent=1)
print(json.dumps(out, indent=1))
