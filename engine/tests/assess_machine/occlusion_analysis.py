"""Phân tích thí nghiệm che cửa sổ (E-009d Việc 2, 4, 5). Không phải test (tên không bắt đầu bằng test_).

Chạy:  engine\\.venv\\Scripts\\python engine\\tests\\assess_machine\\occlusion_analysis.py A|B|C|session [--runs <jsonl>] [--report <md>]

  A        Pha A: bảng theo điều kiện, tái hiện được không, điều kiện mạnh nhất R (điều kiện dừng Pha A của plan).
  B        Pha B: mỗi biện pháp trên R so với chuẩn, bốn tiêu chí chốt sẵn, chọn M1 -> M2 -> M3 đầu tiên đạt.
  C        Pha C (tệp e009d_confirm.jsonl): tiêu chí 1-3 của Việc 4 và đánh giá phép gộp P1-P4.
  session  Việc 5: phiên thật, chưa sửa so với đã sửa.
Ngưỡng đọc từ assess_machine\\configs.toml (Bảng 7.2). Không có chữ trong đầu vào lẫn đầu ra.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calibration_analysis import MERGES, MATCH_MIN, baseline_tier, load_thresholds, merge_tier, p95_nearest_rank  # noqa: E402

RESULTS_DIR = Path(__file__).resolve().parents[3] / "results" / "engine"
SLOW = "en"
REPRO_RATIO = 1.5
REPRO_DIFF_RUNS = 3
PASS_DECODE_RATIO = 1.3
PASS_S_MAX = 1.5
PASS_SAME_TIER_RUNS = 4
PASS_FINALIZE_RUNS = 4
FINALIZE_MARGIN = 1.05
REMEDIES = ("M1", "M2", "M3")
BASE_OF = {"W": "W-V", "C": "C-V"}
SESSION_RATIO = 1.3
P95_SESSION = 0.95


def load_rows(path: Path, labels: set[str] | None = None) -> list[dict]:
    rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    return [r for r in rows if r.get("event") != "aborted" and (labels is None or r.get("label") in labels)]


def clips_of(row: dict, language: str) -> list[dict]:
    return [c for c in row["clips"] if c["language"] == language]


def per_run(row: dict) -> dict:
    en = clips_of(row, SLOW)
    vi = clips_of(row, "vi")
    decode = [v for c in en for v in c["decode_ms"]]
    translates = [v for c in row["clips"] for v in c["translate_ms"]]
    cs = row.get("core_share") or {}
    return {
        "tier": row["tier"], "fin_vi": max((v for c in vi for v in c["finalize_ms"]), default=None),
        "fin_en": max((v for c in en for v in c["finalize_ms"]), default=None),
        "dec_en": statistics.median(decode) if decode else None, "tr": max(translates, default=None),
        "rtf": (row["measurements"] or {}).get("asr_rtf"), "elapsed": row["elapsed_s"], "e_fraction": cs.get("e_fraction"),
        "throttle": (row.get("throttle_after") or {}).get("state_mask"),
    }


def cond_stats(rows: list[dict]) -> dict:
    runs = [per_run(r) for r in sorted(rows, key=lambda r: r["run_index"])]
    medians = [r["dec_en"] for r in runs if r["dec_en"]]
    tiers = Counter(r["tier"] for r in runs)
    return {"runs": runs, "tiers": tiers, "mode_tier": tiers.most_common(1)[0][0], "dec_med": statistics.median(medians) if medians else None,
            "S": max(medians) / min(medians) if medians else float("nan"), "fin_en_med": statistics.median([r["fin_en"] for r in runs if r["fin_en"]]),
            "raw": rows}


def group(rows: list[dict]) -> dict[str, dict]:
    by = defaultdict(list)
    for r in rows:
        if r.get("http_status") == 200:
            by[f"{r['condition']}:{r['mitigation']}" if r["mitigation"] != "none" else r["condition"]].append(r)
    return {k: cond_stats(v) for k, v in by.items()}


def fmt(v, digits=0) -> str:
    return "-" if v is None else f"{v:.{digits}f}"


def tier_str(c: Counter) -> str:
    return ", ".join(f"{t} {n}" for t, n in c.items())


def table(stats: dict, base_of) -> list[str]:
    lines = ["| Điều kiện | Phân bố mức | Trung vị decode en (ms) | Tỷ lệ so chuẩn | S | Khác mức chuẩn | finalize en trung vị (ms) | Phần bận trên nhân E | Giây/lần |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name, st in stats.items():
        base = stats.get(base_of(name))
        ratio = st["dec_med"] / base["dec_med"] if base and base["dec_med"] and st["dec_med"] else None
        differ = sum(1 for r in st["runs"] if base and r["tier"] != base["mode_tier"]) if base else None
        e_frac = [r["e_fraction"] for r in st["runs"] if r["e_fraction"] is not None]
        lines.append(f"| {name} | {tier_str(st['tiers'])} | {fmt(st['dec_med'])} | {fmt(ratio, 2)} | {st['S']:.2f} | {differ if differ is not None else '-'}/{len(st['runs'])} | "
                     f"{fmt(st['fin_en_med'])} | {fmt(statistics.fmean(e_frac), 2) if e_frac else '-'} | {fmt(statistics.fmean(r['elapsed'] for r in st['runs']), 1)} |")
    return lines


def per_run_table(stats: dict) -> list[str]:
    lines = []
    for name, st in stats.items():
        lines += [f"### {name}", "", "| Lần | Mức | finalize vi (ms) | finalize en (ms) | trung vị decode en (ms) | translate lớn nhất (ms) | asr_rtf | giây | điều tiết (StateMask) |", "|---|---|---|---|---|---|---|---|---|"]
        for i, r in enumerate(st["runs"]):
            lines.append(f"| {i} | {r['tier']} | {fmt(r['fin_vi'])} | {fmt(r['fin_en'])} | {fmt(r['dec_en'])} | {fmt(r['tr'])} | {fmt(r['rtf'], 3)} | {r['elapsed']:.1f} | {r['throttle']} |")
        lines.append("")
    return lines


def meta_line(rows: list[dict]) -> str:
    r = rows[0]
    return (f"Máy: {r['cpu']}, {r['logical_cores']} luồng logic, nguồn điện `{Counter(x['power_source'] for x in rows).most_common(1)[0][0]}`; {r['platform']}; Python {r['python']}; "
            f"sherpa-onnx {r['sherpa_onnx']}, ctranslate2 {r['ctranslate2']}, numpy {r['numpy']}.")


def phase_a(rows: list[dict], report: Path) -> int:
    stats = group(rows)
    base_of = lambda name: BASE_OF.get(name[0]) if name[0] in BASE_OF else None  # noqa: E731
    lines = ["# Báo cáo che cửa sổ (E-009d)", "", meta_line(rows), "", "## Pha A — tái hiện", ""] + table(stats, base_of)
    candidates = []
    for name, st in stats.items():
        if name in ("W-V", "C-V", "N"):
            continue
        base = stats.get(base_of(name))
        if not base or not st["dec_med"] or not base["dec_med"]:
            continue
        ratio = st["dec_med"] / base["dec_med"]
        differ = sum(1 for r in st["runs"] if r["tier"] != base["mode_tier"])
        if ratio >= REPRO_RATIO and differ >= REPRO_DIFF_RUNS:
            candidates.append((ratio, name))
    lines += ["", "## Điều kiện dừng Pha A", ""]
    if candidates:
        candidates.sort(reverse=True)
        lines.append(f"Tái hiện được: " + ", ".join(f"{n} (x{r:.2f})" for r, n in candidates) + f". **R = {candidates[0][1]}**.")
    else:
        lines.append("**Không điều kiện nào tái hiện được -> dừng và báo.**")
    lines += [""] + per_run_table(stats)
    report.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"R": candidates[0][1] if candidates else None, "candidates": candidates}, ensure_ascii=False))
    return 0


def meets(st: dict, base: dict, th: dict) -> tuple[bool, list[str]]:
    notes = []
    ratio = st["dec_med"] / base["dec_med"]
    c1 = ratio <= PASS_DECODE_RATIO
    notes.append(f"1. trung vị decode en x{ratio:.2f} (<= {PASS_DECODE_RATIO}): {c1}")
    c2 = st["S"] <= PASS_S_MAX
    notes.append(f"2. S = {st['S']:.2f} (<= {PASS_S_MAX}): {c2}")
    same = sum(1 for r in st["runs"] if r["tier"] == base["mode_tier"])
    c3 = same >= PASS_SAME_TIER_RUNS
    notes.append(f"3. cùng mức chuẩn ({base['mode_tier']}): {same}/{len(st['runs'])} (>= {PASS_SAME_TIER_RUNS}): {c3}")
    limit = FINALIZE_MARGIN * max(th["finalize_recommended_max_ms"], base["fin_en_med"])
    fine = sum(1 for r in st["runs"] if r["fin_en"] is not None and r["fin_en"] <= limit)
    c4 = fine >= PASS_FINALIZE_RUNS
    notes.append(f"4. finalize en <= {limit:.0f} ms (1,05 x max(ngưỡng recommended, trung vị finalize en của chuẩn)): {fine}/{len(st['runs'])} (>= {PASS_FINALIZE_RUNS}): {c4}")
    return c1 and c2 and c3 and c4, notes


def phase_b(rows: list[dict], report: Path, r_condition: str) -> int:
    th = load_thresholds()
    stats = group(rows)
    base = stats[BASE_OF[r_condition[0]]]
    lines = ["", f"## Pha B — biện pháp trên R = {r_condition}", "", f"Chuẩn: `{BASE_OF[r_condition[0]]}` (mức {base['mode_tier']}, trung vị decode en {base['dec_med']:.0f} ms).", ""]
    lines += table({k: v for k, v in stats.items() if k.startswith(f"{r_condition}:") or k in (r_condition, BASE_OF[r_condition[0]])}, lambda n: BASE_OF[r_condition[0]])
    chosen = None
    lines += ["", "### Tiêu chí theo thứ tự M1 -> M2 -> M3 (M4 chỉ điều tra)", ""]
    for m in (*REMEDIES, "M4"):
        st = stats.get(f"{r_condition}:{m}")
        if st is None:
            lines.append(f"- **{m}**: chưa có dữ liệu")
            continue
        ok, notes = meets(st, base, th)
        lines.append(f"- **{m}**: {'ĐẠT' if ok else 'không đạt'}" + (" (chỉ điều tra)" if m == "M4" else ""))
        lines += [f"  - {n}" for n in notes]
        if ok and m != "M4" and chosen is None:
            chosen = m
    only_m4 = chosen is None and stats.get(f"{r_condition}:M4") and meets(stats[f"{r_condition}:M4"], base, th)[0]
    lines += ["", f"**Chọn: {chosen or ('chỉ M4 đạt -> dừng và báo (chỉ khi tách console)' if only_m4 else 'không biện pháp nào đạt -> dừng và báo')}**", ""]
    lines += per_run_table({k: v for k, v in stats.items() if ":" in k})
    with open(report, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(json.dumps({"chosen": chosen, "only_m4": bool(only_m4)}))
    return 0


def phase_c(rows: list[dict], report: Path) -> int:
    th = load_thresholds()
    stats = group(rows)
    lines = ["", "## Pha C — xác nhận bằng engine đã sửa", "", meta_line(rows), ""] + table(stats, lambda n: "W-V")
    v, o = stats.get("W-V"), stats.get("W-O")
    lines += ["", "### Tiêu chí Việc 4", ""]
    ok_all = True
    for name, st in stats.items():
        same = len(st["tiers"]) == 1
        s_ok = st["S"] <= PASS_S_MAX
        lines.append(f"- {name}: cùng một mức {same} ({tier_str(st['tiers'])}); S = {st['S']:.2f} (<= {PASS_S_MAX}): {s_ok}")
        ok_all &= same and s_ok
    if v and o:
        ratio = o["dec_med"] / v["dec_med"]
        eq = o["mode_tier"] == v["mode_tier"]
        lines.append(f"- W-O so với W-V: mức bằng nhau {eq}; trung vị decode en x{ratio:.2f} (<= {PASS_DECODE_RATIO}): {ratio <= PASS_DECODE_RATIO}")
        ok_all &= eq and ratio <= PASS_DECODE_RATIO
        base_fin = v["fin_en_med"]
        over = [(n, i, r["fin_en"]) for n, st in stats.items() for i, r in enumerate(st["runs"]) if r["fin_en"] and r["fin_en"] > 1000 and not any(x["fin_en"] and x["fin_en"] > 1000 for x in v["runs"])]
        near = [(n, i, r["fin_en"]) for n, st in stats.items() for i, r in enumerate(st["runs"]) if r["fin_en"] and 900 < r["fin_en"] <= 1000]
        lines.append(f"- finalize en > 1000 ms mà chuẩn không vượt: {over or 'không có'}; gần ngưỡng (900-1000 ms): {near or 'không có'}")
        ok_all &= not over
    lines += ["", f"**Việc 4: {'ĐẠT' if ok_all else 'KHÔNG ĐẠT (ghi nguyên, không đổi tiêu chí)'}**", "", "### Đánh giá phép gộp (P1-P4), mô phỏng trên dữ liệu từng lượt", ""]
    lines += ["| Điều kiện | Mức chuẩn (p95 mọi câu) | G0 khớp | G1 khớp | G2 khớp |", "|---|---|---|---|---|"]
    match = {}
    for name, st in stats.items():
        raw = sorted(st["raw"], key=lambda r: r["run_index"])
        # mỗi dòng đo máy của engine đã sửa chứa đủ các lượt: tách mỗi lượt thành một "lượt" riêng để cửa sổ trượt G0/G1/G2 có nghĩa
        passes = split_passes(raw)
        base = baseline_tier(passes, th)
        m = {}
        for kind, width in MERGES:
            windows = [passes[i:i + width] for i in range(len(passes) - width + 1)]
            res = [merge_tier(w, kind, th)[0] for w in windows]
            m[kind] = sum(1 for x in res if x == base) / len(res)
        match[name] = m
        lines.append(f"| {name} | {base} | {m['G0']:.0%} | {m['G1']:.0%} | {m['G2']:.0%} |")
    pick = next((k for k, _ in MERGES if all(m[k] >= MATCH_MIN for m in match.values())), None)
    lines += ["", f"**P2: phép gộp rẻ nhất khớp >= 90 % ở mọi điều kiện: {pick or 'KHÔNG CÓ -> dừng và báo (P4)'}**", ""]
    lines += per_run_table(stats)
    with open(report, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(json.dumps({"confirm_ok": ok_all, "merge": pick, "match": match}))
    return 0


def split_passes(rows: list[dict]) -> list[dict]:
    """Tách mỗi dòng đo máy (nhiều lượt trong một lần) thành các 'lượt' độc lập: mỗi lượt có clips vi, en của pass_index đó."""
    out = []
    for row in rows:
        passes = sorted({c["pass_index"] for c in row["clips"]})
        for p in passes:
            out.append({"clips": [c for c in row["clips"] if c["pass_index"] == p], "measurements": row["measurements"], "tier": row["tier"]})
    return out


def phase_session(rows: list[dict], report: Path) -> int:
    by = defaultdict(list)
    for r in rows:
        key = f"{r['condition']}:{r['mitigation']}" if r.get("mitigation") not in (None, "none") else r["condition"]
        by[(r["label"], key)].append(r)
    lines = ["", "## Việc 5 — phiên thật", "", "| Nhãn | Điều kiện | Số lần | p95 finalize (ms) | trung vị decode (ms) | trung vị chữ tạm đầu (ms) | thoát |", "|---|---|---|---|---|---|---|"]
    summary = {}
    for (label, cond), rs in sorted(by.items()):
        fin = [v for r in rs for v in r["finalize_ms"]]
        dec = [v for r in rs for v in r["decode_ms"]]
        par = [v for r in rs for v in r["partial_ms"][:1]]
        summary[(label, cond)] = (p95_nearest_rank(fin) if fin else None, statistics.median(dec) if dec else None)
        lines.append(f"| {label} | {cond} | {len(rs)} | {fmt(summary[(label, cond)][0])} | {fmt(summary[(label, cond)][1])} | {fmt(statistics.median(par) if par else None)} | {Counter(r['exit_code'] for r in rs)} |")
    with open(report, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(json.dumps({f"{k[0]}|{k[1]}": v for k, v in summary.items()}))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("A", "B", "C", "session"))
    parser.add_argument("--runs", default=None)
    parser.add_argument("--report", default=str(RESULTS_DIR / "e009d_report.md"))
    parser.add_argument("--label", default=None, help="chỉ dùng các dòng có nhãn này (nhiều nhãn cách nhau dấu phẩy)")
    parser.add_argument("--r", default=None, help="điều kiện R cho Pha B, ví dụ W-O")
    args = parser.parse_args()
    default_runs = {"A": "e009d_runs.jsonl", "B": "e009d_runs.jsonl", "C": "e009d_confirm.jsonl", "session": "e009d_session.jsonl"}[args.phase]
    labels = set(args.label.split(",")) if args.label else ({"phaseA"} if args.phase == "A" else {"phaseB", "phaseA"} if args.phase == "B" else None)
    rows = load_rows(Path(args.runs) if args.runs else RESULTS_DIR / default_runs, labels)
    if not rows:
        print("no usable rows", file=sys.stderr)
        return 1
    report = Path(args.report)
    if args.phase == "A":
        return phase_a(rows, report)
    if args.phase == "B":
        return phase_b(rows, report, args.r)
    if args.phase == "C":
        return phase_c(rows, report)
    return phase_session(rows, report)


if __name__ == "__main__":
    sys.exit(main())
