"""S-002: cross-check s002_common.normalize_text against bench's score_run normalisation (rule S3 of B-003).

  python s002_check_norm.py

Bench is not imported here: its function runs in a child process of bench\\.venv. Texts checked: every `selection`
reference of ds-clean, every recorded ASR hypothesis (if s002_asr.jsonl exists) and a fixed list of edge cases.
Differing texts must be 0, otherwise this script exits 1 (stop and report).
"""
import json
import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s002_common as C  # noqa: E402

EDGE_CASES = [
    ("vi", "Hòa bình"), ("vi", "Thủy"), ("vi", "Năm 2026, ngàn lẻ một đêm."), ("vi", "Có 105 người và 1000 xe, số 007."),
    ("vi", "nhăm nhăm, hai mươi nhăm"), ("vi", "Quỷ thuật hoặc hoạ sĩ khỏe?"), ("vi", "Giá 21.500 đồng"),
    ("en", "21"), ("en", "I don't know, it's 2026!"), ("en", "Rock 'n' roll — 1,000,000 times"),
    ("en", "Mr. O’Neil has 999999 items and 100 more."), ("vi", "Số 1000000 quá lớn."),
]

CHILD_CODE = r"""
import json, sys, tomllib
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, str(root / "bench"))
from workflows.score_run.entities import ScoreRunConfig, normalize_text
raw = tomllib.loads((root / "bench/workflows/score_run/configs.toml").read_text(encoding="utf-8"))
words = {p.stem: tomllib.loads(p.read_text(encoding="utf-8")) for p in (root / "bench/workflows/score_run/number_words").glob("*.toml")}
config = ScoreRunConfig.from_toml(raw, words)
items = json.load(sys.stdin)
print(json.dumps([normalize_text(text, lang, config) for lang, text in items]))
"""


def gather():
    items = []
    clips, _ = C.load_clips(C.MAIN_DATASET, (C.SELECTION,))
    references = [(c.language, c.reference_text) for c in clips]
    items.extend(references)
    hypotheses = [(r["language"], r["hypothesis"]) for r in C.read_jsonl(C.ASR_OUT) if r.get("kind") == "clip"]
    items.extend(hypotheses)
    items.extend(EDGE_CASES)
    return items, len(references), len(hypotheses)


def main():
    items, n_ref, n_hyp = gather()
    result = subprocess.run([str(C.BENCH_PYTHON), "-I", "-c", CHILD_CODE, str(C.ROOT)], input=json.dumps(items),
                            capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        print("bench child failed:", result.stderr[-800:])
        return 2
    bench_out = json.loads(result.stdout)
    differing = [{"language": lang, "text": text, "survey": C.normalize_text(text, lang), "bench": b}
                 for (lang, text), b in zip(items, bench_out) if C.normalize_text(text, lang) != b]
    report = {"session": C.SESSION, "references_checked": n_ref, "hypotheses_checked": n_hyp,
              "edge_cases_checked": len(EDGE_CASES), "texts_checked": len(items), "differing": len(differing),
              "differing_examples": differing[:10], "recorded_at": C.now_iso()}
    C.NORM_CHECK_OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "differing_examples"}, ensure_ascii=False))
    for example in differing[:10]:
        print(example)
    return 0 if not differing else 1


if __name__ == "__main__":
    sys.exit(main())
