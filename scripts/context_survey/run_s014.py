"""S-014 driver: run X0/X1/X2 in both directions, score each run with `bench text-score`, write the summary and the report.

  python run_s014.py run [--only <label-substring>]   X0 first (must reproduce the engine for >= 95%), then X1, X2; appends results/survey/s014_runs.jsonl
  python run_s014.py summary                          writes results/survey/s014_summary.csv
  python run_s014.py report                           writes results/survey/s014_report.md (facts and sentence pairs; no judgement, no screen)

Each run is its own process (clean peak working set). Run directories live outside the repo (E:\\LiveTranslate_models\\s014_runs).
The driver never applies the context screen: the Orchestrator does.
"""
import csv
import datetime
import glob
import json
import subprocess
import sys
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = tomllib.loads((HERE / "context_config.toml").read_text(encoding="utf-8"))
RUNS_ROOT = Path(CFG["runs_dir"])
RUNS_LOG = ROOT / "results" / "survey" / "s014_runs.jsonl"
SUMMARY = ROOT / "results" / "survey" / "s014_summary.csv"
REPORT = ROOT / "results" / "survey" / "s014_report.md"
SENTENCES = Path(CFG["work_dir"]) / "eval_sentences.jsonl"
META = Path(CFG["work_dir"]) / "score_meta.jsonl"
SURVEY_PY = ROOT / "scripts" / "survey" / ".venv" / "Scripts" / "python.exe"
BENCH_PY = ROOT / "bench" / ".venv" / "Scripts" / "python.exe"
DIRECTIONS = {"vi": "vi:en", "en": "en:vi"}
VARIANTS = ["x0", "x1", "x2"]
QUIET_CPU_PCT = 15  # machine counted as quiet below this overall CPU load
QUIET_TRIES, QUIET_WAIT_S = 10, 30
COLUMNS = ["variant", "direction", "chrf_plus_plus", "comet", "terms_correct", "terms_total", "translate_ms_p50",
           "translate_ms_p95", "x0_vs_engine_match", "empty_outputs", "differs_from_x0", "cpu_busy_pct_before", "label"]


def now() -> str:
    return datetime.datetime.now().astimezone().isoformat()


def log(rec: dict) -> None:
    RUNS_LOG.parent.mkdir(parents=True, exist_ok=True)
    with RUNS_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def label_for(variant: str, source: str) -> str:
    return f"envit5-{variant}-b{CFG['beam_size']}-t{CFG['threads']}-{source}"


def measure_quiet() -> float:
    """Overall CPU load (%) over 3 s; waits for a quiet machine up to QUIET_TRIES * QUIET_WAIT_S, then returns the last value."""
    import psutil
    load = psutil.cpu_percent(interval=3)
    for _ in range(QUIET_TRIES):
        if load < QUIET_CPU_PCT:
            break
        time.sleep(QUIET_WAIT_S)
        load = psutil.cpu_percent(interval=3)
    return load


def items_of(run_dir: str) -> list[dict]:
    return json.loads((Path(run_dir) / "text_translation_result.json").read_text(encoding="utf-8"))["items"]


def engine_reference(source: str) -> list[dict]:
    dirs = sorted(glob.glob(str(Path(CFG["engine_runs_dir"]) / f"{CFG['engine_run_prefix']}{source}-{CFG['engine_run_index']}-r0-*")))
    if len(dirs) != 1:
        raise SystemExit(f"engine reference run for {source}: expected 1 directory, found {len(dirs)}")
    return items_of(dirs[0])


def match_rate(x0_items: list[dict], engine_items: list[dict]) -> tuple[float, int, int]:
    """Exact string match, same index; sources must be identical (else the comparison is meaningless)."""
    if [i["source"] for i in x0_items] != [i["source"] for i in engine_items]:
        raise SystemExit("X0 and engine reference have different sources")
    same = sum(1 for a, b in zip(x0_items, engine_items) if a["translation"] == b["translation"])
    return same / len(x0_items), same, len(x0_items)


def run_one(variant: str, source: str, x0_result: str | None) -> dict | None:
    label = label_for(variant, source)
    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    busy = measure_quiet()
    cmd = [str(SURVEY_PY), "-I", str(HERE / "context_runner.py"), "--variant", variant, "--sentences", str(SENTENCES),
           "--direction", DIRECTIONS[source], "--label", label, "--out-dir", str(RUNS_ROOT),
           "--threads", str(CFG["threads"]), "--beam-size", str(CFG["beam_size"])]
    if x0_result:
        cmd += ["--x0-result", x0_result]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    rec = {"label": label, "variant": variant, "source": source, "at": now(), "returncode": r.returncode,
           "cpu_busy_pct_before": busy, "quiet": busy < QUIET_CPU_PCT}
    if r.returncode != 0:
        rec["status"] = {2: "input_error", 3: "too_slow", 4: "peak_ram_over_limit"}.get(r.returncode, "failed")
        rec["stderr_tail"] = r.stderr[-600:]
        log(rec)
        print(label, rec["status"], rec["stderr_tail"][-200:])
        return None
    manifest = json.loads(r.stdout.strip().splitlines()[-1])
    run_dir = str(Path(manifest["result_path"]).parent)
    order = RUNS_ROOT / f"{label}_order.json"
    order.write_text(json.dumps({"run_dir": run_dir, "meta_path": str(META)}), encoding="utf-8")
    s = subprocess.run([str(BENCH_PY), str(ROOT / "bench" / "main.py"), "text-score", "--input", str(order)],
                       capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))
    rec.update({"run_dir": run_dir, "score_returncode": s.returncode})
    if s.returncode != 0:
        rec["status"] = "score_rejected"
        rec["stderr_tail"] = s.stderr[-600:]
        log(rec)
        print(label, "score_rejected", s.returncode, s.stderr[-300:])
        return None
    score = json.loads((Path(run_dir) / "text_score.json").read_text(encoding="utf-8"))
    rec["status"] = "ok"
    rec["overall"] = score["overall"]
    ov = score["overall"]
    print(label, "ok", round(ov["chrf_plus_plus_mean"], 2), round(ov["comet_mean"], 4), ov["translate_ms_without_first"],
          f"cpu_before={busy:.1f}%")
    log(rec)
    return rec


def cmd_run(only: str | None) -> int:
    for source in ("vi", "en"):
        x0_rec = None
        for variant in VARIANTS:
            label = label_for(variant, source)
            if only and only not in label:
                continue
            if variant == "x0":
                x0_rec = run_one("x0", source, None)
                if x0_rec is None:
                    return 1
                rate, same, total = match_rate(items_of(x0_rec["run_dir"]), engine_reference(source))
                x0_rec_log = {"label": label, "kind": "x0_vs_engine", "source": source, "match": same, "total": total,
                              "fraction": round(rate, 4), "at": now()}
                log(x0_rec_log)
                print(f"X0 vs engine ({source}): {same}/{total} = {rate:.4f}")
                if rate < CFG["x0_match_stop_fraction"]:
                    print(f"STOP: X0 does not reproduce the engine (< {CFG['x0_match_stop_fraction']}).")
                    return 5
            else:
                if x0_rec is None:
                    x0_rec = latest_ok("x0", source)
                if x0_rec is None:
                    print(f"no X0 run for {source}; run X0 first")
                    return 1
                if run_one(variant, source, str(Path(x0_rec["run_dir"]) / "text_translation_result.json")) is None:
                    return 1
    return 0


def latest_ok(variant: str, source: str) -> dict | None:
    found = None
    if RUNS_LOG.exists():
        for line in RUNS_LOG.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec.get("status") == "ok" and rec.get("variant") == variant and rec.get("source") == source:
                found = rec
    return found


def match_fractions() -> dict:
    out = {}
    if RUNS_LOG.exists():
        for line in RUNS_LOG.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if rec.get("kind") == "x0_vs_engine":
                out[rec["source"]] = rec
    return out


def cmd_summary() -> None:
    matches = match_fractions()
    rows = []
    for variant in VARIANTS:
        for source in ("vi", "en"):
            rec = latest_ok(variant, source)
            if rec is None:
                continue
            ov = rec["overall"]
            items = items_of(rec["run_dir"])
            x0_items = items_of(latest_ok("x0", source)["run_dir"])
            m = matches.get(source)
            rows.append({
                "variant": variant, "direction": DIRECTIONS[source],
                "chrf_plus_plus": round(ov["chrf_plus_plus_mean"], 3), "comet": round(ov["comet_mean"], 4),
                "terms_correct": ov["terms_correct"], "terms_total": ov["terms_total"],
                "translate_ms_p50": ov["translate_ms_without_first"]["median"],
                "translate_ms_p95": ov["translate_ms_without_first"]["p95"],
                "x0_vs_engine_match": f"{m['match']}/{m['total']}" if variant == "x0" and m else "",
                "empty_outputs": sum(1 for i in items if not i["translation"].strip()),
                "differs_from_x0": sum(1 for a, b in zip(items, x0_items) if a["translation"] != b["translation"]),
                "cpu_busy_pct_before": round(rec["cpu_busy_pct_before"], 1), "label": rec["label"]})
    with SUMMARY.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {SUMMARY}")


def pick_evenly(indices: list[int], count: int) -> list[int]:
    """Deterministic, outcome-blind choice: `count` positions evenly spaced over the list of differing sentences."""
    if len(indices) <= count:
        return indices
    return [indices[(k * len(indices)) // count] for k in range(count)]


def cmd_report() -> None:
    refs = {}
    for line in SENTENCES.read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            r = json.loads(line)
            refs[r["text"]] = r
    matches = match_fractions()
    env = None
    lines = ["# S-014 report: previous-sentence context for envit5 (facts only, no screen applied)", "",
             f"Generated {now()} by `scripts/context_survey/run_s014.py report`. Numbers: `s014_summary.csv`, runs: `s014_runs.jsonl`.", ""]
    lines += ["## Setup", "",
              "- Model: `envit5_ct2_int8` (CTranslate2 int8, CPU), greedy (beam 1), 2 threads, one sentence per call, warm-up discarded.",
              "- Context = previous sentence(s) of the same language in the same topic (sentence_id prefix `t<n>-`); none for the first of a topic.",
              "- X1/X2: source = `<src>: ` + context + ` ` + current; decoder `target_prefix` = tokens of `<tgt>: ` + X0 translation(s) of the context; output = text generated after the forced prefix.",
              f"- Forced prefix counts inside CTranslate2 `max_decoding_length`; its length is added to the {CFG['max_decoding_length']} budget so the current sentence has the same budget as X0.",
              "- Scoring: `bench text-score` unchanged. Run directories: `E:\\LiveTranslate_models\\s014_runs`.", ""]
    for source in ("vi", "en"):
        rec = latest_ok("x0", source)
        if rec:
            env = json.loads((Path(rec["run_dir"]) / "environment.json").read_text(encoding="utf-8"))
            break
    if env:
        lines += ["## Environment (from `environment.json` of the X0 run)", "",
                  f"- CPU {env['cpu']}, {env['physical_cores']} physical / {env['logical_cores']} logical cores, RAM {env['ram_mb']} MB, {env['os']}, Python {env['python']}",
                  f"- Libraries: {json.dumps(env['libraries'])}", ""]
    lines += ["## Machine quiet check (overall CPU load sampled before each run; quiet = below "
              f"{QUIET_CPU_PCT}%)", "", "| run | cpu % before | quiet |", "|---|---|---|"]
    for variant in VARIANTS:
        for source in ("vi", "en"):
            rec = latest_ok(variant, source)
            if rec:
                lines.append(f"| {rec['label']} | {rec['cpu_busy_pct_before']:.1f} | {'yes' if rec['quiet'] else 'NO'} |")
    lines += ["", "## X0 versus engine v2 output", ""]
    for source in ("vi", "en"):
        m = matches.get(source)
        if m:
            lines.append(f"- {DIRECTIONS[source]}: {m['match']}/{m['total']} identical ({m['fraction']:.4f}); reference `{CFG['engine_run_prefix']}{source}-{CFG['engine_run_index']}-*`")
    lines += ["", "## Summary table", "", "| " + " | ".join(COLUMNS[:-1]) + " |", "|" + "---|" * (len(COLUMNS) - 1)]
    if SUMMARY.exists():
        for row in csv.DictReader(SUMMARY.open(encoding="utf-8")):
            lines.append("| " + " | ".join(row[c] for c in COLUMNS[:-1]) + " |")
    n = CFG["report_pairs_per_direction"]
    lines += ["", f"## Sentence pairs where X1 differs from X0 ({n} per direction)", "",
              "Choice rule fixed before looking: the sentences whose X1 output differs from X0, `" + str(n) +
              "` positions evenly spaced over that list in file order. Not judged here.", ""]
    for source in ("vi", "en"):
        x0, x1 = latest_ok("x0", source), latest_ok("x1", source)
        if not (x0 and x1):
            continue
        a, b = items_of(x0["run_dir"]), items_of(x1["run_dir"])
        diff = [i for i, (p, q) in enumerate(zip(a, b)) if p["translation"] != q["translation"]]
        lines += [f"### {DIRECTIONS[source]}: {len(diff)} of {len(a)} sentences differ", ""]
        for i in pick_evenly(diff, n):
            ref = refs.get(a[i]["source"], {}).get("reference_translation")
            lines += [f"**#{i}** source: {a[i]['source']}", f"- reference: {ref}", f"- X0: {a[i]['translation']}",
                      f"- X1: {b[i]['translation']}", ""]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"report -> {REPORT}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "run":
        sys.exit(cmd_run(sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None))
    elif cmd == "summary":
        cmd_summary()
    elif cmd == "report":
        cmd_report()
    else:
        print(__doc__)
        sys.exit(2)
