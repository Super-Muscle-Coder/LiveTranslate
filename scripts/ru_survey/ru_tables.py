"""S-018: markdown tables from the raw files (results/survey/s018_*.json) -> results/survey/s018_tables.md."""
import json
from pathlib import Path

import ru_core as K

RESULTS = K.ROOT / "results" / "survey"
MODELS = Path(K.load_config()["paths"]["models_dir"])


def dir_mb(path: Path) -> int:
    return round(sum(p.stat().st_size for p in path.rglob("*") if p.is_file()) / 2**20)


def pct(x):
    return "n/a" if x is None else f"{100 * x:.2f}"


def asr_table() -> list:
    import ru_runner as R
    lines = ["| Model | Set | n | WER % | CER % | decode median ms | decode p95 ms | RTF | non-Cyrillic outputs | punctuated outputs | digits in output (ref) | RAM after load MB | peak RAM MB | size MB |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for key in ("R1", "R2", "R3"):
        path = RESULTS / f"s018_asr_{key}.json"
        if not path.exists():
            continue
        rec = json.loads(path.read_text(encoding="utf-8"))
        if rec.get("status") != "ok":
            lines.append(f"| {key} {rec['model_name']} | load failed | | | | | | | | | | | | |")
            continue
        size = dir_mb(MODELS / R.CFG["asr_models"][key]["dir"])
        for name, s in R.asr_scores(rec).items():
            if "wer" not in s:
                lines.append(f"| {key} {rec['model_name']} | {name} | {s.get('status')} | | | | | | | | | | | |")
                continue
            lines.append(f"| {key} {rec['model_name']} | {name} | {s['n']} | {pct(s['wer'])} | {pct(s['cer'])} | {s['decode_ms_median']:.0f} | "
                         f"{s['decode_ms_p95']:.0f} | {s['rtf']:.3f} | {s['non_cyrillic_outputs']} | {s['punctuated_outputs']} | "
                         f"{s['hyp_with_digits']} ({s['ref_with_digits']}) | {rec['ram_after_load_mb']} | {rec['peak_ram_mb']} | {size} |")
    return lines


def mt_tables() -> list:
    path = RESULTS / "s018_mt.json"
    if not path.exists():
        return []
    mt = json.loads(path.read_text(encoding="utf-8"))
    lines = ["| Job | Direction | n | chrF++ | time median ms | time p95 ms | output language OK / n |", "|---|---|---|---|---|---|---|"]
    for name, j in mt["jobs"].items():
        lc = j["language_check"]
        lines.append(f"| {name} | {j['direction']} | {j['n']} | {j['chrf_pp']:.2f} | {1000 * j['time_s_median']:.0f} | "
                     f"{1000 * j['time_s_p95']:.0f} | {lc['n_ok']} / {lc['n']} ({lc['expected']}) |")
    jobs = mt["jobs"]
    lines += ["", "Punctuation (G6): ru->en chrF++ with punctuated source "
              f"{jobs['ru_en']['chrf_pp']:.2f}, without punctuation (lower case) {jobs['ru_en_nopunct']['chrf_pp']:.2f}, "
              f"drop {jobs['ru_en']['chrf_pp'] - jobs['ru_en_nopunct']['chrf_pp']:.2f} points.",
              f"Missing `>>rus<<` tag: {jobs['en_ru_notag']['language_check']['n_wrong']} of {jobs['en_ru_notag']['n']} outputs are not Russian "
              f"(with tag: {jobs['en_ru']['language_check']['n_wrong']})."]
    return lines


def ram_table() -> list:
    path = RESULTS / "s018_ram.json"
    if not path.exists():
        return []
    ram = json.loads(path.read_text(encoding="utf-8"))
    lines = ["| Step | working set MB | peak MB |", "|---|---|---|"]
    lines += [f"| {s['step']} | {s['working_set_mb']} | {s['peak_wset_mb']} |" for s in ram["steps"]]
    lines += ["", f"Peak working set {ram['peak_wset_mb']} MB (limit {ram['limit_mb']} MB); ASR ru = {ram['asr_ru']}; "
              f"direct vi<->ru models included: {ram['direct_vi_ru_models_included']}."]
    return lines


def write_tables() -> int:
    parts = ["## ASR", *asr_table(), "", "## Translation and punctuation", *mt_tables(), "", "## RAM", *ram_table()]
    (RESULTS / "s018_tables.md").write_text("\n".join(parts) + "\n", encoding="utf-8")
    print("\n".join(parts))
    return 0
