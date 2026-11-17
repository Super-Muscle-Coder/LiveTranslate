import json, math, sys, psutil
label = sys.argv[1]
s = [psutil.cpu_percent(interval=1) for _ in range(60)]
o = sorted(s)
r = {"label": label, "mean": round(sum(s)/60, 1), "p95": o[math.ceil(.95*60)-1], "max": o[-1]}
print(json.dumps(r))
open(r"E:\LiveTranslate\results\bench\b013_cpu_baseline.jsonl", "a").write(json.dumps(r) + "\n")
