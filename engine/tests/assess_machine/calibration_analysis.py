"""Phân tích thí nghiệm phép đo máy (E-009c Việc 2). Không phải test (tên không bắt đầu bằng test_).

Chạy:  engine\\.venv\\Scripts\\python engine\\tests\\assess_machine\\calibration_analysis.py [--runs <jsonl>] [--report <md>]

Đầu vào: results\\engine\\e009c_calibration_runs.jsonl (Việc 1). Đầu ra: results\\engine\\e009c_calibration_report.md (tiếng Việt).
Mỗi dòng đầu vào là một "lượt" (một lần đo máy của engine cũ). Mô phỏng ba phép gộp trên cửa sổ trượt các lượt liên tiếp:
  G0 1 lượt, lấy lớn nhất của mọi câu (hiện tại);  G1 2 lượt gộp chung, p95 hạng gần nhất;  G2 3 lượt, lớn nhất từng lượt rồi lấy trung vị.
Mức "chuẩn" của một điều kiện = mức tính từ p95 hạng gần nhất của MỌI câu trong các lượt của điều kiện. Quy tắc chọn L1-L3 chốt sẵn trong plan.
Ngưỡng đọc từ assess_machine\\configs.toml (Bảng 7.2). Không có chữ trong đầu vào lẫn đầu ra.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import tomllib
from collections import Counter, defaultdict
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[2]
RESULTS_DIR = ENGINE_DIR.parent / "results" / "engine"
CONFIGS = ENGINE_DIR / "workflows" / "assess_machine" / "configs.toml"
DEFAULT_RUNS = RESULTS_DIR / "e009c_calibration_runs.jsonl"
DEFAULT_REPORT = RESULTS_DIR / "e009c_calibration_report.md"

TIERS = ("recommended", "minimum", "below_minimum")
SIMULATED = {"affinity4", "no_throttling_affinity4"}
MERGES = (("G0", 1), ("G1", 2), ("G2", 3))
S_MAX_STABLE = 1.5
S_MIN_UNSTABLE = 2.0
MATCH_MIN = 0.90
ASSESS_LIMIT_S = 90.0
P95 = 0.95
LANG_SLOW = "en"
SELECTABLE = ("no_throttling", "high_priority")


def load_thresholds() -> dict:
    with open(CONFIGS, "rb") as handle:
        return tomllib.load(handle)


def tier_of(finalize: float, translate: float, rtf: float, th: dict) -> str:
    if finalize <= th["finalize_recommended_max_ms"] and translate <= th["translate_recommended_max_ms"] and rtf <= th["rtf_recommended_max"]:
        return "recommended"
    if finalize <= th["finalize_minimum_max_ms"] and translate <= th["translate_minimum_max_ms"] and rtf <= th["rtf_minimum_max"]:
        return "minimum"
    return "below_minimum"


def p95_nearest_rank(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(P95 * len(ordered)) - 1)]


def languages(run: dict) -> dict[str, dict]:
    """Một lượt của engine cũ: mỗi ngôn ngữ một đoạn. Trả {ngôn ngữ: {finalize, decode, translate}}."""
    return {clip["language"]: clip for clip in run["clips"]}


def merge_tier(window: list[dict], kind: str, th: dict) -> tuple[str, float, float]:
    """Mức tính từ một cửa sổ các lượt theo phép gộp `kind`. Trả (mức, finalize, translate); mỗi giá trị là xấu nhất giữa các ngôn ngữ."""
    rtf = statistics.fmean(run["measurements"]["asr_rtf"] for run in window)
    finalize_all, translate_all = [], []
    for lang in {lang for run in window for lang in languages(run)}:
        clips = [languages(run)[lang] for run in window if lang in languages(run)]
        if kind == "G0":
            fin, tr = max(max(c["finalize_ms"]) for c in clips), max(max(c["translate_ms"]) for c in clips)
        elif kind == "G1":
            fin = p95_nearest_rank([v for c in clips for v in c["finalize_ms"]])
            tr = p95_nearest_rank([v for c in clips for v in c["translate_ms"]])
        else:
            fin = statistics.median(max(c["finalize_ms"]) for c in clips)
            tr = statistics.median(max(c["translate_ms"]) for c in clips)
        finalize_all.append(fin)
        translate_all.append(tr)
    finalize, translate = max(finalize_all), max(translate_all)
    return tier_of(finalize, translate, rtf, th), finalize, translate


def baseline_tier(runs: list[dict], th: dict) -> str:
    rtf = statistics.fmean(run["measurements"]["asr_rtf"] for run in runs)
    fin, tr = [], []
    for lang in {lang for run in runs for lang in languages(run)}:
        clips = [languages(run)[lang] for run in runs if lang in languages(run)]
        fin.append(p95_nearest_rank([v for c in clips for v in c["finalize_ms"]]))
        tr.append(p95_nearest_rank([v for c in clips for v in c["translate_ms"]]))
    return tier_of(max(fin), max(tr), rtf, th)


def condition_stats(runs: list[dict], th: dict) -> dict:
    tiers = Counter(run["tier"] for run in runs)
    medians = [statistics.median(languages(run)[LANG_SLOW]["decode_ms"]) for run in runs if LANG_SLOW in languages(run)]
    base = baseline_tier(runs, th)
    merges = {}
    for name, width in MERGES:
        windows = [runs[i:i + width] for i in range(len(runs) - width + 1)]
        results = [merge_tier(w, name, th)[0] for w in windows]
        merges[name] = {"match": sum(1 for r in results if r == base) / len(results), "windows": len(results), "tiers": Counter(results)}
    return {
        "tiers": tiers, "all_same_tier": len(tiers) == 1, "baseline": base,
        "S": max(medians) / min(medians) if medians else float("nan"), "decode_medians": medians,
        "elapsed_mean": statistics.fmean(run["elapsed_s"] for run in runs), "merges": merges,
        "rtf": [run["measurements"]["asr_rtf"] for run in runs],
        "per_run": [{
            "fin": {lang: max(c["finalize_ms"]) for lang, c in languages(run).items()},
            "tr": {lang: max(c["translate_ms"]) for lang, c in languages(run).items()},
            "dec_en": statistics.median(languages(run)[LANG_SLOW]["decode_ms"]) if LANG_SLOW in languages(run) else None,
            "tier": run["tier"], "elapsed": run["elapsed_s"],
        } for run in runs],
    }


def choose(stats: dict) -> dict:
    default = stats.get("default")
    l1 = None
    notes = []
    for name in SELECTABLE:
        cond = stats.get(name)
        if cond is None or default is None:
            notes.append(f"L1 {name}: thiếu dữ liệu")
            continue
        ok = cond["S"] <= S_MAX_STABLE and default["S"] >= S_MIN_UNSTABLE and cond["all_same_tier"]
        notes.append(f"L1 {name}: S={cond['S']:.2f} (≤{S_MAX_STABLE}: {cond['S'] <= S_MAX_STABLE}); S(default)={default['S']:.2f} "
                     f"(≥{S_MIN_UNSTABLE}: {default['S'] >= S_MIN_UNSTABLE}); 8 lượt cùng mức: {cond['all_same_tier']} -> {'đạt' if ok else 'không đạt'}")
        if ok:
            l1 = name
            break
    basis = stats.get(l1) if l1 else default
    basis_name = l1 or "default"
    l2 = None
    for name, width in MERGES:
        merge = basis["merges"][name]
        est = width * basis["elapsed_mean"]
        qualifies = merge["match"] >= MATCH_MIN
        within = est <= ASSESS_LIMIT_S
        notes.append(f"L2/L3 {name} trên {basis_name}: khớp {merge['match']:.0%} (≥90%: {qualifies}); thời gian ước tính {est:.0f} s (≤{ASSESS_LIMIT_S:.0f}: {within})")
        if qualifies and within and l2 is None:
            l2 = name
    return {"l1": l1, "basis": basis_name, "merge": l2, "notes": notes}


def fmt_tiers(counter: Counter) -> str:
    return ", ".join(f"{t} {counter[t]}" for t in TIERS if counter[t]) or "-"


def write_report(path: Path, stats: dict, decision: dict, meta: dict) -> None:
    lines = ["# Báo cáo phép đo máy bền (E-009c, Việc 2)", "",
             f"Máy: {meta['cpu']}, {meta['logical_cores']} luồng logic, nguồn điện `{meta['power_source']}`; {meta['platform']}; Python {meta['python']}; "
             f"sherpa-onnx {meta['sherpa_onnx']}, ctranslate2 {meta['ctranslate2']}, numpy {meta['numpy']}.",
             "Dữ liệu: `results/engine/e009c_calibration_runs.jsonl`. Ngưỡng Bảng 7.2 giữ nguyên (đọc từ `assess_machine/configs.toml`).",
             "**Các điều kiện `affinity4*` là GIẢ LẬP** (giới hạn 4 luồng logic đầu): chỉ là số tham khảo, không dùng để chọn.", "",
             "## Bảng chính", "",
             "| Điều kiện | Phân bố mức (engine) | Mức chuẩn | S (decode en) | Khớp G0 | Khớp G1 | Khớp G2 | Thời gian mỗi lượt (s) |", "|---|---|---|---|---|---|---|---|"]
    for name, st in stats.items():
        label = name + (" (giả lập)" if name in SIMULATED else "")
        m = st["merges"]
        lines.append(f"| {label} | {fmt_tiers(st['tiers'])} | {st['baseline']} | {st['S']:.2f} | {m['G0']['match']:.0%} | {m['G1']['match']:.0%} | "
                     f"{m['G2']['match']:.0%} | {st['elapsed_mean']:.1f} |")
    lines += ["", "## Theo từng lần đo", ""]
    for name, st in stats.items():
        lines += [f"### {name}" + (" (giả lập)" if name in SIMULATED else ""), "",
                  "| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây |", "|---|---|---|---|---|---|---|---|"]
        for index, row in enumerate(st["per_run"]):
            lines.append(f"| {index} | {row['tier']} | {row['fin'].get('vi', '-'):.0f} | {row['fin'].get('en', '-'):.0f} | {row['dec_en']:.0f} | "
                         f"{max(row['tr'].values()):.0f} | {st['rtf'][index]:.3f} | {row['elapsed']:.1f} |")
        lines.append("")
    lines += ["## Lựa chọn (đúng thứ tự L1-L3 của plan)", ""] + [f"- {note}" for note in decision["notes"]]
    lines += ["", "## Kết luận", "",
              f"- L1 (thiết lập tiến trình): **{decision['l1'] or 'không áp thiết lập nào'}**.",
              f"- L2/L3 (phép gộp, trên `{decision['basis']}`): **{decision['merge'] or 'KHÔNG CÓ phép nào qua L2 và L3 -> dừng và báo'}**.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", default=str(DEFAULT_RUNS))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--label", default="experiment")
    args = parser.parse_args()
    th = load_thresholds()
    rows = [json.loads(line) for line in open(args.runs, encoding="utf-8") if line.strip()]
    rows = [r for r in rows if r.get("label") == args.label and r.get("http_status") == 200]
    if not rows:
        print("no usable rows", file=sys.stderr)
        return 1
    by_condition = defaultdict(list)
    for row in rows:
        by_condition[row["condition"]].append(row)
    stats = {name: condition_stats(sorted(runs, key=lambda r: r["run_index"]), th) for name, runs in by_condition.items()}
    decision = choose(stats)
    write_report(Path(args.report), stats, decision, {**rows[0], "power_source": Counter(r["power_source"] for r in rows).most_common(1)[0][0]})
    print(json.dumps({"l1": decision["l1"], "merge": decision["merge"], "notes": decision["notes"]}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
