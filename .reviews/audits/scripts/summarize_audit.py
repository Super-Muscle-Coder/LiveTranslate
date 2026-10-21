"""Audit helper (Orchestrator): compare rerun outputs with the agent's JSONL rows.
usage: python summarize_audit.py OUT_DIR RESULTS_DIR
Reads OUT_DIR/*_run<k>.json (child outputs), writes OUT_DIR/summary.txt and prints it."""
import glob, json, os, re, statistics as st, sys
out_dir, res_dir = sys.argv[1], sys.argv[2]
def jl(name):
    with open(os.path.join(res_dir, name), encoding="utf-8") as f:
        return [json.loads(l) for l in f]
A, M, C = jl("s001_asr_speed.jsonl"), jl("s001_mt_speed.jsonl"), jl("s001_concurrent.jsonl")
lines = []
def say(s=""):
    print(s); lines.append(s)
def med(xs): return st.median(xs)
def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            txt = f.read().strip().splitlines()
        for l in reversed(txt):
            if l.startswith("{") or l.startswith("["):
                return json.loads(l)
    except Exception as e:
        return {"_error": repr(e)}
    return {"_error": "no json"}
say("kind | config | agent median | rerun medians (3) | max rel diff | verdict (<=15% pass)")
fails = 0
groups = {}
for p in sorted(glob.glob(os.path.join(out_dir, "*_run*.json"))):
    key = re.sub(r"_run\d+\.json$", "", os.path.basename(p))
    groups.setdefault(key, []).append(p)
for key, paths in groups.items():
    runs = [load(p) for p in paths]
    kind = key.split("_")[0]
    if kind == "asr":
        # key = asr_<model>_<set>_<threads>; model may contain underscores -> parse from the right
        parts = key.split("_"); th = int(parts[-1]); sset = parts[-2]; model = "_".join(parts[1:-2])
        ref = [r for r in A if r["model"] == model and r["affinity_set"] == sset and r["num_threads"] == th and r["kind"] == "decode" and r["audio_seconds"] == 10]
        if not ref: say(f"{key}: no reference row"); continue
        refm = ref[0]["rtf_stats"]["median"]
        vals = []
        for r in runs:
            if isinstance(r, list):
                for row in r:
                    if row.get("kind") == "decode" and row.get("audio_seconds") == 10:
                        vals.append(row["rtf_stats"]["median"])
        label = "asr 10s RTF"
    elif kind == "mt":
        parts = key.split("_"); th = int(parts[-1]); sset = parts[-2]; direction = parts[-3]; model = "_".join(parts[1:-3])
        ref = [r for r in M if r["model"] == model and r["direction"] == direction and r["affinity_set"] == sset and r["num_threads"] == th]
        if not ref: say(f"{key}: no reference row"); continue
        refm = ref[0]["per_sentence_seconds_stats"]["median"]
        vals = [r["per_sentence_seconds_stats"]["median"] for r in runs if isinstance(r, dict) and "per_sentence_seconds_stats" in r]
        label = "mt s/sentence"
        extra = [(r.get("baseline_cpu_pct"), r.get("noisy_baseline")) for r in runs if isinstance(r, dict)]
    elif kind == "conc":
        parts = key.split("_"); sset = parts[-1]; mt = int(parts[-2]); asr = int(parts[-3])
        ref = [r for r in C if r["affinity_set"] == sset and r["asr_threads"] == asr and r["mt_threads"] == mt]
        if not ref: say(f"{key}: no reference row"); continue
        refm = ref[0]["mt_sentence_seconds_stats"]["median"]
        vals = [r["mt_sentence_seconds_stats"]["median"] for r in runs if isinstance(r, dict) and "mt_sentence_seconds_stats" in r]
        label = "conc mt s/sentence"
    else:
        continue
    if len(vals) < 3:
        say(f"{label} | {key} | agent {refm:.4f} | only {len(vals)} valid reruns | INCOMPLETE"); fails += 1; continue
    rel = max(abs(v - refm) / refm for v in vals)
    ok = rel <= 0.15
    fails += (not ok)
    say(f"{label} | {key} | {refm:.4f} | " + ", ".join(f"{v:.4f}" for v in vals) + f" | {rel*100:.1f}% | {'PASS' if ok else 'FAIL - must be explained'}")
say(); say(f"cells failing or incomplete: {fails}")
with open(os.path.join(out_dir, "summary.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
