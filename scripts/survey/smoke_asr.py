"""Smoke test of bench_asr.child with reduced runs (does NOT write results)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bench_asr as b  # noqa: E402
import survey_common as C  # noqa: E402

C.baseline_cpu = lambda: (0.0, False)
b.RUNS = 2
b.DURATIONS = [10]
b.INC_WINDOWS = [1, 4]
model, st, th = sys.argv[1], sys.argv[2], int(sys.argv[3])
for r in b.child(model, st, th):
    print(r["kind"], r["status"], r.get("audio_seconds"), r.get("rtf_stats"), r.get("load_cold_seconds"),
          r.get("load_warm_seconds"), r.get("rss_peak_mb"), r.get("text_chars_last"), r.get("error"))
print("torch" in sys.modules)
