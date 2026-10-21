"""Build markdown tables from the S-001 JSONL files (Viec 7). Every number printed is read from a JSONL row.

Output: results/survey/s001_report_tables.md  (each cell cites file + 1-based line number)
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "results" / "survey"


def rows(name):
    p = R / name
    if not p.exists():
        return []
    return [(i + 1, json.loads(l)) for i, l in enumerate(p.read_text(encoding="utf-8").splitlines()) if l.strip()]


def f(x, n=3):
    return "-" if x is None else f"{x:.{n}f}"


def asr_tables(out):
    data = rows("s001_asr_speed.jsonl")
    out.append("## Tốc độ nhận dạng (RTF = thời gian giải mã / độ dài âm thanh; nhỏ hơn 1 là theo kịp)\n")
    out.append("Mỗi ô: trung vị / p95 của 10 lượt (sau 1 lượt làm nóng). `[n]` là số dòng trong `s001_asr_speed.jsonl`. "
               "Nhân: `E4` = 4 nhân E, `P4` = 4 nhân P (1 luồng mỗi nhân), `full` = 12 luồng; **giả lập bằng cpu_affinity** với E4 và P4.\n")
    for dur in (10, 30):
        out.append(f"### Âm thanh {dur} s\n")
        models = sorted({r["model"] for _, r in data if r["kind"] == "decode"})
        out.append("| Mô hình | Bộ nhân | 1 luồng | 2 luồng | 3 luồng | 4 luồng |")
        out.append("|---|---|---|---|---|---|")
        for m in models:
            for s in ("E4", "P4", "full"):
                cells = []
                for th in (1, 2, 3, 4):
                    hit = [(i, r) for i, r in data if r["kind"] == "decode" and r["model"] == m
                           and r["affinity_set"] == s and r["num_threads"] == th and r.get("audio_seconds") == dur]
                    if not hit:
                        cells.append("-")
                        continue
                    i, r = hit[-1]
                    st = r["rtf_stats"]
                    flag = "†" if r["noisy_baseline"] else ""
                    cells.append(f"{f(st['median'])} / {f(st['p95'])}{flag} [{i}]")
                out.append(f"| {m} | {s} | " + " | ".join(cells) + " |")
        out.append("")
    out.append("† = `noisy_baseline: true` (tải nền trước cấu hình > 15%).\n")
    out.append("### Giải mã lại cửa sổ tăng dần (chữ tạm): thời gian một lần giải mã, giây, trung vị / p95\n")
    out.append("| Mô hình | Bộ nhân | Luồng | 1 s | 2 s | 4 s | 6 s | 8 s |")
    out.append("|---|---|---|---|---|---|---|---|")
    for m in ("zipformer_vi", "parakeet_tdt_0.6b_v2"):
        for s in ("E4", "P4", "full"):
            for th in (1, 2, 3, 4):
                cells = []
                for w in (1, 2, 4, 6, 8):
                    hit = [(i, r) for i, r in data if r["kind"] == "incremental" and r["model"] == m
                           and r["affinity_set"] == s and r["num_threads"] == th and r["audio_seconds"] == w]
                    if not hit:
                        cells.append("-")
                        continue
                    i, r = hit[-1]
                    st = r["decode_seconds_stats"]
                    cells.append(f"{f(st['median'])} / {f(st['p95'])} [{i}]")
                out.append(f"| {m} | {s} | {th} | " + " | ".join(cells) + " |")
    out.append("")
    out.append("### Nạp mô hình và bộ nhớ (giây; MB)\n")
    out.append("`rss_peak` là peak working set của tiến trình trước lần nạp lại ấm. Nạp lạnh = lần nạp đầu trong tiến trình mới (cache tệp của hệ điều hành không được xóa).\n")
    out.append("| Mô hình | Bộ nhân | Luồng | nạp lạnh | nạp ấm | RSS sau nạp | RSS đỉnh | AV | dòng |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for i, r in data:
        if r["kind"] == "load":
            if r["status"] != "ok":
                out.append(f"| {r['model']} | {r['affinity_set']} | {r['num_threads']} | load_failed: {r.get('error')} | | | | | [{i}] |")
                continue
            out.append(f"| {r['model']} | {r['affinity_set']} | {r['num_threads']} | {f(r['load_cold_seconds'])} | "
                       f"{f(r['load_warm_seconds'])} | {f(r['rss_after_load_mb'], 1)} | {f(r['rss_peak_mb'], 1)} | "
                       f"{r['av_present']} | [{i}] |")
    out.append("")


def mt_tables(out):
    data = rows("s001_mt_speed.jsonl")
    out.append("## Tốc độ dịch (greedy, thời gian dịch một câu, giây)\n")
    out.append("Mỗi ô: trung vị / p95 trên 300 lần dịch (30 câu × 10 lượt). Câu do agent viết, chỉ để đo tốc độ. `[n]` = dòng trong `s001_mt_speed.jsonl`.\n")
    out.append("| Mô hình | Chiều | Bộ nhân | 1 luồng | 2 luồng | nạp lạnh / ấm (s, 1 luồng) | RSS đỉnh MB (1 luồng) | rỗng/lỗi |")
    out.append("|---|---|---|---|---|---|---|---|")
    for m in ("envit5", "opus_mt"):
        for d in ("vi-en", "en-vi"):
            for s in ("E4", "P4", "full"):
                cells, extra = [], ["-", "-", "-"]
                for th in (1, 2):
                    hit = [(i, r) for i, r in data if r["model"] == m and r["direction"] == d
                           and r["affinity_set"] == s and r["num_threads"] == th]
                    if not hit:
                        cells.append("-")
                        continue
                    i, r = hit[-1]
                    if r["status"] != "ok":
                        cells.append(f"load_failed [{i}]")
                        continue
                    st = r["per_sentence_seconds_stats"]
                    cells.append(f"{f(st['median'])} / {f(st['p95'])}{'†' if r['noisy_baseline'] else ''} [{i}]")
                    if th == 1:
                        extra = [f"{f(r['load_cold_seconds'], 2)} / {f(r['load_warm_seconds'], 2)}",
                                 f(r["rss_peak_mb"], 1), f"{r['empty_outputs']}/{r['errors']}"]
                out.append(f"| {m} | {d} | {s} | " + " | ".join(cells + extra) + " |")
    out.append("")


def conc_tables(out):
    data = rows("s001_concurrent.jsonl")
    out.append("## Chạy đồng thời ASR (Zipformer-vi) + MT (envit5), 60 s mỗi cấu hình\n")
    out.append("| Bộ nhân | ASR+MT luồng | RTF ASR trung vị / p95 | dịch 1 câu trung vị / p95 (s) | CPU tiến trình, % của cả bộ nhân, p95 | RSS đỉnh MB | số lần giải mã ASR / số câu dịch | dòng |")
    out.append("|---|---|---|---|---|---|---|---|")
    for i, r in data:
        if r["status"] != "ok":
            out.append(f"| {r['affinity_set']} | {r['asr_threads']}+{r['mt_threads']} | load_failed | | | | | [{i}] |")
            continue
        a, m, c = r["asr_rtf_stats"], r["mt_sentence_seconds_stats"], r["process_cpu_pct_of_affinity_set_stats"]
        out.append(f"| {r['affinity_set']} | {r['asr_threads']}+{r['mt_threads']} | {f(a['median'])} / {f(a['p95'])} | "
                   f"{f(m['median'])} / {f(m['p95'])} | {f(c['p95'], 1)} | {f(r['rss_peak_mb'], 1)} | "
                   f"{r['asr_decodes']} / {r['mt_sentences']} | [{i}]{'†' if r['noisy_baseline'] else ''} |")
    out.append("")


def meta(out):
    noisy = []
    for name in ("s001_asr_speed.jsonl", "s001_mt_speed.jsonl", "s001_concurrent.jsonl"):
        n = [i for i, r in rows(name) if r.get("noisy_baseline")]
        tot = len(rows(name))
        noisy.append(f"{name}: {len(n)}/{tot} dòng `noisy_baseline` {n if n else ''}")
        bad = [i for i, r in rows(name) if r.get("torch_imported")]
        noisy.append(f"{name}: {len(bad)} dòng có torch_imported=true")
    out.append("## Kiểm tra chung\n")
    out.extend(f"- {x}" for x in noisy)
    out.append("")


def main():
    out = ["# S-001 — bảng số đo (sinh tự động từ JSONL bằng make_report.py)\n"]
    meta(out)
    asr_tables(out)
    mt_tables(out)
    conc_tables(out)
    (R / "s001_report_tables.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out)[:3000])


if __name__ == "__main__":
    main()
