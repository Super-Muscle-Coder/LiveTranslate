"""Audit helper (Orchestrator) for S-001b: compare rerun outputs with the agent's JSONL rows.
usage: python summarize_audit_s001b.py OUT_DIR RESULTS_DIR
Reads OUT_DIR/*_run<k>.json (child outputs, one JSON object each), writes OUT_DIR/summary.txt and prints it.
Pass rule: max relative difference of the rerun medians vs the agent's value <= 15% (<= 40% for cells flagged
unstable: >= 3 ASR threads on a 4-CPU set). Degenerate concurrent cells (agent low_sample) pass if every rerun is
also degenerate (low_sample, or median > 1.0 s)."""
import glob, json, os, re, statistics as st, sys
out_dir, res_dir = sys.argv[1], sys.argv[2]
def jl(name):
    with open(os.path.join(res_dir, name), encoding="utf-8") as f:
        return [json.loads(l) for l in f]
A, M, C = jl("s001b_asr_threads.jsonl"), jl("s001b_mt_threads.jsonl"), jl("s001b_concurrent_threads.jsonl")
lines = []
def say(s=""):
    print(s); lines.append(s)
def load(path):
    try:
        txt = open(path, encoding="utf-8").read().strip().splitlines()
        for l in reversed(txt):
            if l.startswith("{"):
                return json.loads(l)
    except Exception as e:
        return {"_error": repr(e)}
    return {"_error": "no json"}
say("kind | config | agent | reruns | max rel diff | threshold | verdict")
fails = 0
groups = {}
for p in sorted(glob.glob(os.path.join(out_dir, "*_run*.json"))):
    groups.setdefault(re.sub(r"_run\d+\.json$", "", os.path.basename(p)), []).append(p)
for key, paths in groups.items():
    runs = [load(p) for p in paths]
    kind = key.split("_")[0]
    thr = 0.15
    degenerate_ref = False
    if kind == "asr":
        parts = key.split("_"); th = int(parts[-1]); sset = parts[-2]; model = "_".join(parts[1:-2])
        ref = [r for r in A if r["model"] == model and r["affinity_set"] == sset and r["num_threads"] == th]
        refm = ref[0]["rtf_stats"]["median"] if ref else None
        vals = [r["rtf_stats"]["median"] for r in runs if "rtf_stats" in r]
        if th >= 3: thr = 0.40
    elif kind == "mt":
        parts = key.split("_"); sset, th, var = parts[1], int(parts[2]), parts[3]
        want = "default" if var == "default" else "OMP_WAIT_POLICY=PASSIVE"
        ref = [r for r in M if r["affinity_set"] == sset and r["num_threads"] == th and r["env_variant"] == want]
        refm = ref[0]["per_sentence_seconds_stats"]["median"] if ref else None
        vals = [r["per_sentence_seconds_stats"]["median"] for r in runs if "per_sentence_seconds_stats" in r]
    elif kind == "conc":
        parts = key.split("_"); a, m, sset = int(parts[1]), int(parts[2]), parts[3]
        ref = [r for r in C if r["affinity_set"] == sset and r["asr_threads"] == a and r["mt_threads"] == m and r["run_tag"] == "run1"]
        if not ref: say(f"{key}: no reference row"); fails += 1; continue
        degenerate_ref = ref[0]["low_sample"]
        refm = ref[0]["mt_sentence_seconds_stats"]["median"]
        if degenerate_ref:
            ok = all(r.get("low_sample") or (r.get("mt_sentence_seconds_stats", {}).get("median") or 0) > 1.0 for r in runs)
            say(f"conc | {key} | degenerate ({ref[0]['mt_sentences']} sentences) | rerun sentences: " +
                ", ".join(str(r.get("mt_sentences")) for r in runs) + f" | - | - | {'PASS (still degenerate)' if ok else 'FAIL - must be explained'}")
            fails += (not ok); continue
        vals = [r["mt_sentence_seconds_stats"]["median"] for r in runs if r.get("mt_sentence_seconds_stats", {}).get("median") is not None]
    else:
        continue
    if refm is None:
        say(f"{key}: no reference row"); fails += 1; continue
    if len(vals) < 3:
        say(f"{kind} | {key} | {refm:.4f} | only {len(vals)} valid reruns | INCOMPLETE"); fails += 1; continue
    rel = max(abs(v - refm) / refm for v in vals)
    spread = (max(vals) - min(vals)) / st.median(vals)
    ok = rel <= thr
    fails += (not ok)
    say(f"{kind} | {key} | {refm:.4f} | " + ", ".join(f"{v:.4f}" for v in vals) + f" | {rel*100:.1f}% (spread {spread*100:.0f}%) | {thr*100:.0f}% | {'PASS' if ok else 'FAIL - must be explained'}")
say(); say(f"cells failing or incomplete: {fails}")
with open(os.path.join(out_dir, "summary.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
