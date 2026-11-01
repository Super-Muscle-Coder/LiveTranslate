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
#       Phần phân tích số, thuần (không chạm hệ điều hành). Đầu vào: các dòng JSONL "milestone" của bộ đo (mỗi dòng một mốc của một lượt chạy), mỗi dòng
#       có label, run, tree.{private,working_set,commit} (tổng cây tiến trình, byte). Đầu ra: trung vị, min, max theo mốc và cờ lệch > ngưỡng.
#     written_at: 2026-10-31
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import statistics

METRICS = ("private", "working_set", "commit")
SPREAD_LIMIT = 0.25
MB = 1024 * 1024


def summarize(rows: list[dict]) -> dict[str, dict]:
    """label -> {runs, metric -> {median, min, max (MB), spread}}; spread = (max-min)/median."""
    by_label: dict[str, list[dict]] = {}
    for row in rows:
        if row.get("kind") == "milestone":
            by_label.setdefault(row["label"], []).append(row)
    summary: dict[str, dict] = {}
    for label, items in by_label.items():
        entry: dict = {"runs": len(items)}
        for metric in METRICS:
            values = [item["tree"][metric] / MB for item in items]
            median = statistics.median(values)
            entry[metric] = {
                "median": median, "min": min(values), "max": max(values), "spread": (max(values) - min(values)) / median if median else 0.0,
            }
        summary[label] = entry
    return summary


def unstable_labels(summary: dict[str, dict], limit: float = SPREAD_LIMIT) -> list[str]:
    """Mốc có độ lệch giữa các lần đo vượt `limit` ở bất kỳ chỉ số nào (plan: báo, không chọn lần đẹp). Cần ít nhất hai lần đo."""
    return sorted(label for label, entry in summary.items() if entry["runs"] >= 2 and any(entry[m]["spread"] > limit for m in METRICS))


def peak_of(samples: list[dict], metric: str) -> float:
    """Đỉnh tức thời của tổng cây (MB) trên các mẫu 1 giây."""
    return max((s["tree"][metric] for s in samples if s.get("kind") == "sample"), default=0) / MB
