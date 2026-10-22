"""S-001b Viec 6: generate results/survey/s001b_report_tables.md from the three JSONL files.

  python s001b_make_report.py

Every table row carries its source as `file:line` (1-based line in the JSONL). Rows with low_sample true never show
median/p95 (shown as "suy bien", with the number of finished sentences). "Worse" = median above 1.15x the best
median of the same (model, core set) series (threshold stated in the output, not a contract value).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import s001b_common as B  # noqa: E402

R = B.RESULTS
WORSE_FACTOR = 1.15


def load(name):
    p = R / name
    return [(n, json.loads(l)) for n, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)]


def f(x, nd=4):
    return "-" if x is None else f"{x:.{nd}f}"


def table_a(asr):
    out = ["## Bảng A — Nhận dạng: RTF theo số luồng (10 lượt đo, đoạn 10 s)", "",
           f"Ký hiệu ⚠ = RTF trung vị > {WORSE_FACTOR}× trung vị tốt nhất của cùng (mô hình, bộ nhân). "
           "★ = trung vị tốt nhất của chuỗi.", "",
           "| Mô hình | Bộ nhân | CPU logic | Nhân vật lý | num_threads | RTF trung vị | RTF max | cpu_over_wall | noisy | Nguồn |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    groups = {}
    for n, r in asr:
        if r.get("status") == "ok":
            groups.setdefault((r["model"], r["affinity_set"], r.get("spin_disabled", False)), []).append((n, r))
    for (m, s, sp), rows in groups.items():
        rows.sort(key=lambda x: x[1]["num_threads"])
        best = min(r["rtf_stats"]["median"] for _, r in rows)
        for n, r in rows:
            med = r["rtf_stats"]["median"]
            mark = " ★" if med == best else (" ⚠" if med > WORSE_FACTOR * best else "")
            out.append(f"| {m} | {s} | {r['logical_cpus_available']} | {r['physical_cores_in_set']} | "
                       f"{r['num_threads']} | {f(med)}{mark} | {f(r['rtf_stats']['max'])} | {r['cpu_over_wall']} | "
                       f"{r['noisy_baseline']} | s001b_asr_threads.jsonl:{n} |")
    return out


def table_b(mt):
    out = ["## Bảng B — Dịch envit5 vi-en: thời gian một câu (s) theo num_threads và env_variant", "",
           "| Bộ nhân | env_variant | num_threads | trung vị | p95 | max | cpu_over_wall | noisy | Nguồn |",
           "|---|---|---|---|---|---|---|---|---|"]
    for n, r in mt:
        if r.get("status") != "ok":
            continue
        st = r["per_sentence_seconds_stats"]
        out.append(f"| {r['affinity_set']} | {r['env_variant']} | {r['num_threads']} | {f(st['median'])} | "
                   f"{f(st['p95'])} | {f(st['max'])} | {r['cpu_over_wall']} | {r['noisy_baseline']} | "
                   f"s001b_mt_threads.jsonl:{n} |")
    return out


def table_d(conc):
    out = ["## Bảng D — Đồng thời Zipformer-vi + envit5 (60 s mỗi cấu hình)", "",
           "`suy biến` = dưới 10 câu dịch xong (low_sample): không trích trung vị/p95. "
           "Dòng `run_tag` ≠ run1 là lượt lặp.", "",
           "| Bộ nhân | CPU logic | (ASR,MT) | Tổng luồng | run | Câu dịch xong | Dịch trung vị (s) | Dịch p95 (s) | "
           "Dịch max (s) | Giải mã ASR | RTF ASR trung vị | cpu_over_wall | noisy | Nguồn |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, r in conc:
        if r.get("status") != "ok":
            out.append(f"| {r.get('affinity_set')} | - | ({r.get('asr_threads')},{r.get('mt_threads')}) | - | "
                       f"{r.get('run_tag')} | FAILED | | | | | | | | s001b_concurrent_threads.jsonl:{n} |")
            continue
        st = r["mt_sentence_seconds_stats"]
        low = r["low_sample"]
        out.append(f"| {r['affinity_set']} | {r['logical_cpus_available']} | ({r['asr_threads']},{r['mt_threads']}) | "
                   f"{r['total_threads']} | {r['run_tag']} | {r['mt_sentences']} | "
                   f"{'suy biến' if low else f(st['median'], 3)} | {'suy biến' if low else f(st['p95'], 3)} | "
                   f"{f(st['max'], 3)} | {r['asr_decodes']} | {f(r['asr_rtf_stats'].get('median'))} | "
                   f"{r['cpu_over_wall']} | {r['noisy_baseline']} | s001b_concurrent_threads.jsonl:{n} |")
    return out


def header(asr, mt, conc):
    allr = [("asr", r) for _, r in asr] + [("mt", r) for _, r in mt] + [("conc", r) for _, r in conc]
    failed = [(k, r.get("affinity_set"), r.get("num_threads", r.get("asr_threads"))) for k, r in allr
              if r.get("status") not in ("ok", "variant_not_applicable")]
    noisy = [k for k, r in allr if r.get("noisy_baseline")]
    return ["# Bảng sinh tự động S-001b (s001b_make_report.py)", "",
            f"- Số dòng: ASR {len(asr)}, MT {len(mt)}, đồng thời {len(conc)}.",
            f"- Cấu hình lỗi (status khác ok): {failed if failed else 'không'}.",
            f"- Dòng noisy_baseline: {len(noisy)} ({', '.join(sorted(set(noisy))) or 'không'}).",
            f"- Dòng low_sample (đồng thời): {sum(1 for _, r in conc if r.get('low_sample'))}.",
            f"- torch_imported true: {sum(1 for _, r in allr if r.get('torch_imported'))}.",
            f"- Lệch bộ nhân so với plan: {B.SET_DEVIATIONS if B.SET_DEVIATIONS else 'không'}.", ""]


if __name__ == "__main__":
    asr, mt, conc = load("s001b_asr_threads.jsonl"), load("s001b_mt_threads.jsonl"), load("s001b_concurrent_threads.jsonl")
    lines = header(asr, mt, conc) + table_a(asr) + [""] + table_b(mt) + [""] + table_d(conc) + [""]
    (R / "s001b_report_tables.md").write_text("\n".join(lines), encoding="utf-8")
    B.log(f"wrote s001b_report_tables.md ({len(lines)} lines)")
