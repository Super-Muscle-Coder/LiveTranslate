# ===WCA-CHECKPOINT-START===
# workflow: tests.memprobe
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-31#E009g
# last_updated_at: 2026-10-31T21:00:00+07:00
#
# EXPERIENCES: []
# UNSOLVED_PROBLEMS: []
# EVIDENCE: []
#
# NOTES:
#   - content: >
#       In bảng Markdown từ tệp JSONL của memprobe_run: mỗi mốc trung vị [min-max] của private/working set/commit (tổng cây, MB), cờ lệch > 25%,
#       phân loại vùng (tiến trình lớn nhất, lượt 1) và các vùng lớn nhất. Chạy: python memprobe_report.py <tệp.jsonl> [<tệp.jsonl> ...]
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memprobe_analysis as analysis  # noqa: E402

MB = analysis.MB


def load(path: str) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def fmt(entry: dict) -> str:
    return f"{entry['median']:.0f} [{entry['min']:.0f}-{entry['max']:.0f}]"


def milestone_table(rows: list[dict]) -> str:
    summary = analysis.summarize(rows)
    order = sorted(summary, key=lambda label: label)
    lines = ["| Mốc | Lần | Private (MB) | Working set (MB) | Commit (MB) |", "|---|---|---|---|---|"]
    for label in order:
        e = summary[label]
        lines.append(f"| {label} | {e['runs']} | {fmt(e['private'])} | {fmt(e['working_set'])} | {fmt(e['commit'])} |")
    unstable = analysis.unstable_labels(summary)
    lines.append("")
    lines.append(f"Mốc lệch > {analysis.SPREAD_LIMIT:.0%} giữa các lần: {', '.join(unstable) if unstable else 'không có'}.")
    return "\n".join(lines)


def region_table(rows: list[dict], label: str, run: int = 1) -> str:
    row = next((r for r in rows if r.get("kind") == "milestone" and r["label"] == label and r["run"] == run), None)
    if not row or not row.get("regions"):
        return f"(không có quét vùng cho {label} lượt {run})"
    out = []
    for pid, scan in row["regions"].items():
        if not scan:
            continue
        out.append(f"**{label}, lượt {run}, pid {pid}** (commit / trong working set, MB):")
        out.append("")
        out.append("| Loại | Commit | Trong working set | Ngoài working set |")
        out.append("|---|---|---|---|")
        for kind, t in scan["by_type"].items():
            out.append(f"| {kind} | {t['commit'] / MB:.0f} | {t['resident'] / MB:.0f} | {(t['commit'] - t['resident']) / MB:.0f} |")
        out.append("")
        hist = scan.get("private_size_hist")
        if hist:
            out.append("| Nhóm private theo cỡ | Số nhóm | Commit | Trong WS |")
            out.append("|---|---|---|---|")
            for bucket, h in sorted(hist.items()):
                out.append(f"| {bucket} | {h['groups']} | {h['commit'] / MB:.0f} | {h['resident'] / MB:.0f} |")
            out.append("")
        out.append("| Vùng lớn nhất (AllocationBase) | Loại | Commit | Trong WS | Số vùng | Tệp |")
        out.append("|---|---|---|---|---|---|")
        for g in scan["top"][:8]:
            out.append(f"| {g['base']} | {g['type']} | {g['commit'] / MB:.0f} | {g['resident'] / MB:.0f} | {g['regions']} | {g['file'] or ''} |")
        out.append("")
    return "\n".join(out)


def main(argv: list[str]) -> int:
    for path in argv:
        rows = load(path)
        print(f"## {Path(path).name}\n")
        print(milestone_table(rows))
        print()
        labels = sorted({r["label"] for r in rows if r.get("kind") == "milestone"})
        for label in labels:
            print(region_table(rows, label))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
