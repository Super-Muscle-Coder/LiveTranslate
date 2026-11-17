"""B-013 aggregate: per config x order numbers, WER per speaker, D-vi v3/v4 text-identity counts.
Reuses bench's ScoreRunService (stub chrF/COMET: not used here) so WER/latency follow bench's own definitions.
Prints and writes ONLY numbers and counts, never reference/recognised/translated text.
Usage: bench\\.venv\\Scripts\\python results\\bench\\b013_aggregate.py"""
import glob
import hashlib
import json
import re
import statistics as st
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "bench"))
from main import SCORE_RUN_TOML, read_number_words, read_toml  # noqa: E402
from workflows.score_run.adapters import DatasetFiles, ErrorCounter, RunLogFiles, RunSource  # noqa: E402
from workflows.score_run.entities import ScoreRunConfig  # noqa: E402
from workflows.score_run.services import ScoreRunService  # noqa: E402

RUN_IDX = re.compile(r"-r(\d+)-\d{8}t\d{6}$")
OUT = "E:/LiveTranslate_work/out_b013/"
DATA = "E:/LiveTranslateData/datasets/"
ORDERS = {"T-read": [("v4test-l2vi-read", "b013-t-read")],
          "T-suit": [("v4test-l2vi-suitcase", "b013-t-suit")],
          "D-vi": [(f"v3dev-t{i}", f"b013-d-vi-v3dev-t{i}") for i in range(1, 5)]}


class _Stub:
    def sentence(self, *a):
        return 0.0

    def scores(self, items):
        return [0.0] * len(items)

    def note(self, m):
        pass


def make_service():
    cfg = ScoreRunConfig.from_toml(read_toml(SCORE_RUN_TOML), read_number_words())
    read_run = lambda q: (200, json.load(open(q["run_dir"] + "/run_manifest.json", encoding="utf-8")))  # noqa: E731
    return ScoreRunService(cfg, RunSource(read_run), DatasetFiles(cfg), RunLogFiles(cfg), ErrorCounter(), _Stub(), _Stub(), _Stub())


def final_hashes(run_dir):
    """segment order -> sha1 of final text (text never leaves this function)."""
    out = []
    for l in open(run_dir + "/log_events.jsonl", encoding="utf-8"):
        if '"final_emitted"' not in l:
            continue
        e = json.loads(l)
        if e["event"] == "final_emitted":
            out.append((e.get("stream_ms"), hashlib.sha1((e.get("text") or "").encode()).hexdigest()))
    return out


def main():
    svc = make_service()
    res = {}
    ident = {}
    for order, parts in ORDERS.items():
        for cfg in ("v3", "v4"):
            runs = []  # one entry per (dataset, repeat)
            for ds, prefix in parts:
                for d in sorted(glob.glob(f"{OUT}{prefix}-{cfg}-r*")):
                    rs = svc.score(d, DATA + ds)
                    runs.append((ds, d, rs))
            if not runs:
                continue
            ref = sum(c.ref_words for _, _, r in runs for c in r.clip_scores)
            err = sum(c.asr_errors for _, _, r in runs for c in r.clip_scores)
            cref = sum(c.ref_chars for _, _, r in runs for c in r.clip_scores)
            cerr = sum(c.asr_char_errors for _, _, r in runs for c in r.clip_scores)
            spk = {}
            for _, _, r in runs:
                for c in r.clip_scores:
                    a = spk.setdefault(c.speaker_id, [0, 0])
                    a[0] += c.ref_words
                    a[1] += c.asr_errors
            def med(key, sub):
                return round(st.median(r.latency[key][sub] for _, _, r in runs), 1)
            res[f"{order}-{cfg}"] = {
                "runs": len(runs), "wer_pooled_pct": round(100 * err / ref, 2), "cer_pooled_pct": round(100 * cerr / cref, 2),
                "ref_words_total": ref, "wer_by_speaker_pct": {k: round(100 * v[1] / v[0], 2) for k, v in sorted(spk.items())},
                "ref_words_by_speaker": {k: v[0] for k, v in sorted(spk.items())},
                "finalize_ms_median_of_runs": med("finalize_ms", "median"), "finalize_ms_p95_median_of_runs": med("finalize_ms", "p95"),
                "translation_ms_median_of_runs": med("translation_ms", "median"), "translation_ms_p95_median_of_runs": med("translation_ms", "p95"),
                "finalize_decode_ms_median_of_runs": med("finalize_decode_ms", "median"),
                "cpu_p95_percent_max_of_runs": max(r.resources["cpu_p95_percent"] for _, _, r in runs),
                "rss_peak_mb_max": max(r.resources["rss_peak_mb"] for _, _, r in runs),
                "final_emitted_total": sum(len(final_hashes(d)) for _, d, _ in runs),
                "final_emitted_per_run": round(sum(len(final_hashes(d)) for _, d, _ in runs) / len(runs), 1),
                "unassigned_segments_max": max(r.unassigned_segments for _, _, r in runs),
                "unassigned_segments_total": sum(r.unassigned_segments for _, _, r in runs),
            }
            # numbers per (dataset) for D-vi / per repeat for T-*
            res[f"{order}-{cfg}"]["per_run_wer_pct"] = {
                ds + ":" + RUN_IDX.search(Path(d).name).group(1): round(100 * sum(c.asr_errors for c in r.clip_scores) / max(1, sum(c.ref_words for c in r.clip_scores)), 2)
                for ds, d, r in runs}
    # D-vi identity: aligned by order within each dataset (repeat 0), plus unordered hash-multiset overlap
    tot_v3 = tot_v4 = aligned = bag = 0
    for ds, prefix in ORDERS["D-vi"]:
        a = sorted(glob.glob(f"{OUT}{prefix}-v3-r0-*"))
        b = sorted(glob.glob(f"{OUT}{prefix}-v4-r0-*"))
        if not a or not b:
            continue
        h3, h4 = final_hashes(a[0]), final_hashes(b[0])
        tot_v3 += len(h3)
        tot_v4 += len(h4)
        aligned += sum(1 for x, y in zip(h3, h4) if x[1] == y[1] and x[0] == y[0])
        pool = [h for _, h in h4]
        for _, h in h3:
            if h in pool:
                pool.remove(h)
                bag += 1
    ident = {"finals_v3": tot_v3, "finals_v4": tot_v4, "identical_same_order_and_stream_ms": aligned, "identical_text_any_order": bag}
    out = {"configs": res, "dvi_identity": ident}
    Path(REPO / "results/bench/b013_aggregate.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
