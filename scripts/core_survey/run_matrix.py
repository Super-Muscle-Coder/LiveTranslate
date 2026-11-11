"""S-013 driver: run the screening matrix for one candidate and score every run with `bench text-score`.

  python run_matrix.py run <model_key> [--only <label-substring>]     runs + scores, appends to results/survey/s013_runs.jsonl
  python run_matrix.py summary                                        writes results/survey/s013_summary.csv

Each run is its own process (a clean peak working set). The driver does not interpret results and never applies the
selection rule. Run directories live outside the repo (E:\\LiveTranslate_models\\s013_runs).
"""
import csv
import datetime
import json
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CFG = tomllib.loads((HERE / "core_config.toml").read_text(encoding="utf-8"))
RUNS_ROOT = Path(CFG["models_root"]) / "s013_runs"
RUNS_LOG = ROOT / "results" / "survey" / "s013_runs.jsonl"
SUMMARY = ROOT / "results" / "survey" / "s013_summary.csv"
SENTENCES = Path(CFG["work_dir"]) / "eval_sentences.jsonl"
META = Path(CFG["work_dir"]) / "score_meta.jsonl"
SURVEY_PY = ROOT / "scripts" / "survey" / ".venv" / "Scripts" / "python.exe"
BENCH_PY = ROOT / "bench" / ".venv" / "Scripts" / "python.exe"
DIRECTIONS = {"vi": "vi:en", "en": "en:vi"}  # label suffix = source language, as in S-012
B4_T4_TRIGGER_P95_MS = 1000  # plan task 4: beam 4 / threads 4 only when beam 4 / threads 2 is slower than this
SHORT = {"madlad3b": "madlad3b", "nllb13b": "nllb13b", "nllb33b": "nllb33b"}


def now() -> str:
    return datetime.datetime.now().astimezone().isoformat()


def log(rec: dict) -> None:
    with RUNS_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def label_for(key: str, beam: int, threads: int, source: str) -> str:
    return f"{SHORT[key]}-b{beam}-t{threads}-{source}"


def run_one(key: str, beam: int, threads: int, source: str) -> dict | None:
    """Returns the text_score `overall` dict, or None when the run did not finish (recorded in the log)."""
    label = label_for(key, beam, threads, source)
    RUNS_ROOT.mkdir(parents=True, exist_ok=True)
    cmd = [str(SURVEY_PY), "-I", str(HERE / "core_baseline.py"), "--model-key", key, "--sentences", str(SENTENCES),
           "--direction", DIRECTIONS[source], "--label", label, "--out-dir", str(RUNS_ROOT),
           "--threads", str(threads), "--beam-size", str(beam)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    rec = {"label": label, "model_key": key, "beam": beam, "threads": threads, "source": source, "at": now(),
           "returncode": r.returncode}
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
    log(rec)
    ov = score["overall"]
    print(label, "ok", round(ov["chrf_plus_plus_mean"], 2), round(ov["comet_mean"], 4), ov["translate_ms_without_first"])
    return ov


def cmd_run(key: str, only: str | None) -> None:
    for source in ("vi", "en"):
        plan = [(1, 2), (4, 2)]
        done_b4t2 = None
        for beam, threads in plan:
            if only and only not in label_for(key, beam, threads, source):
                continue
            ov = run_one(key, beam, threads, source)
            if (beam, threads) == (4, 2):
                done_b4t2 = ov
        if done_b4t2 is not None and done_b4t2["translate_ms_without_first"]["p95"] > B4_T4_TRIGGER_P95_MS:
            if not only or only in label_for(key, 4, 4, source):
                run_one(key, 4, 4, source)


# ------------------------------------------------------------------ summary
# v2 and NLLB-600M rows copied from .plans/v3/m1_text_results_v2.md (source=m1; operator-run numbers, as stated there).
M1_ROWS = [
    ("envit5 (v2)", "~0.2B", "", "vi:en", "greedy", 2, 52.861, 0.8439, 12, 27, 94, 188),
    ("envit5 (v2)", "~0.2B", "", "en:vi", "greedy", 2, 52.159, 0.8738, 18, 37, 109, 203),
    ("nllb-200-distilled-600m", "0.6B", "", "vi:en", 1, 2, 51.21, 0.8234, 12, 27, 297, 547),
    ("nllb-200-distilled-600m", "0.6B", "", "vi:en", 4, 2, 51.85, 0.8271, 12, 27, 422, 859),
    ("nllb-200-distilled-600m", "0.6B", "", "en:vi", 1, 2, 49.11, 0.8542, 13, 37, 343, 703),
    ("nllb-200-distilled-600m", "0.6B", "", "en:vi", 4, 2, 50.60, 0.8686, 16, 37, 422, 859),
]
COLUMNS = ["source", "model", "params", "disk_mb", "direction", "beam", "threads", "chrf_plus_plus", "comet",
           "terms_correct", "terms_total", "translate_ms_p50", "translate_ms_p95", "peak_ws_mb", "load_ms", "label"]


def cmd_summary() -> None:
    rows = []
    for m in M1_ROWS:
        rows.append({
            "source": "m1", "model": m[0], "params": m[1], "disk_mb": m[2], "direction": m[3], "beam": m[4],
            "threads": m[5], "chrf_plus_plus": m[6], "comet": m[7], "terms_correct": m[8], "terms_total": m[9],
            "translate_ms_p50": m[10], "translate_ms_p95": m[11], "peak_ws_mb": "", "load_ms": "", "label": ""})
    for line in RUNS_LOG.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        if rec.get("status") != "ok":
            continue
        env = json.loads((Path(rec["run_dir"]) / "environment.json").read_text(encoding="utf-8"))
        ov = rec["overall"]
        model = CFG["models"][rec["model_key"]]
        rows.append({
            "source": "s013", "model": model["pack_id"], "params": model["params"], "disk_mb": env["ct2_dir_mb"],
            "direction": DIRECTIONS[rec["source"]], "beam": rec["beam"], "threads": rec["threads"],
            "chrf_plus_plus": round(ov["chrf_plus_plus_mean"], 3), "comet": round(ov["comet_mean"], 4),
            "terms_correct": ov["terms_correct"], "terms_total": ov["terms_total"],
            "translate_ms_p50": ov["translate_ms_without_first"]["median"],
            "translate_ms_p95": ov["translate_ms_without_first"]["p95"],
            "peak_ws_mb": env["peak_working_set_mb"], "load_ms": env["model_load_ms"], "label": rec["label"]})
    with SUMMARY.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {SUMMARY}")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        cmd_run(sys.argv[2], sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None)
    else:
        cmd_summary()
