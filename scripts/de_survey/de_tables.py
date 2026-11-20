"""S-021: markdown tables from the raw files (results/survey/s021_*.json) -> results/survey/s021_tables.md. No verdicts."""
import json
from pathlib import Path

import de_core as K

RESULTS = K.ROOT / "results" / "survey"
CFG = K.load_config()
MODELS = Path(CFG["paths"]["models_dir"])


def dir_mb(path: Path) -> int:
    return round(sum(p.stat().st_size for p in path.rglob("*") if p.is_file()) / 2**20)


def pct(x):
    return "n/a" if x is None else f"{100 * x:.2f}"


def asr_table() -> list:
    import de_runner as R
    lines = ["| Model | n | WER % | CER % | decode median ms | decode p95 ms | RTF | wrong-language outputs (undetermined) | punctuated outputs | digits in output (ref) | RAM after load MB | peak RAM MB | size MB |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for key in ("D1", "D2"):
        path = RESULTS / f"s021_asr_{key}.json"
        if not path.exists():
            continue
        rec = json.loads(path.read_text(encoding="utf-8"))
        if rec.get("status") != "ok":
            lines.append(f"| {key} {rec['model_name']} | load failed | | | | | | | | | | | |")
            continue
        size = dir_mb(MODELS / CFG["asr_models"][key]["dir"])
        s = R.asr_scores(rec)["fleurs_de"]
        lines.append(f"| {key} {rec['model_name']} | {s['n']} | {pct(s['wer'])} | {pct(s['cer'])} | {s['decode_ms_median']:.0f} | "
                     f"{s['decode_ms_p95']:.0f} | {s['rtf']:.3f} | {s['wrong_language_outputs']} ({s['undetermined_language_outputs']}) | "
                     f"{s['punctuated_outputs']} | {s['hyp_with_digits']} ({s['ref_with_digits']}) | {rec['ram_after_load_mb']} | "
                     f"{rec['peak_ram_mb']} | {size} |")
    return lines


def mt_tables() -> list:
    path = RESULTS / "s021_mt.json"
    if not path.exists():
        return []
    mt = json.loads(path.read_text(encoding="utf-8"))
    lines = ["| Job | Direction | n | chrF++ | time median ms | time p95 ms | output language OK / n (wrong, undetermined) |", "|---|---|---|---|---|---|---|"]
    for name, j in mt["jobs"].items():
        lc = j["language_check"]
        lines.append(f"| {name} | {j['direction']} | {j['n']} | {j['chrf_pp']:.2f} | {1000 * j['time_s_median']:.0f} | "
                     f"{1000 * j['time_s_p95']:.0f} | {lc['n_ok']} / {lc['n']} ({lc['expected']}; {lc['n_wrong']}, {lc['n_undetermined']}) |")
    jobs = mt["jobs"]
    lines += ["", "Punctuation (G6): de->en chrF++ with punctuated source "
              f"{jobs['de_en']['chrf_pp']:.2f}, without punctuation (lower case) {jobs['de_en_nopunct']['chrf_pp']:.2f}, "
              f"drop {jobs['de_en']['chrf_pp'] - jobs['de_en_nopunct']['chrf_pp']:.2f} points."]
    return lines


def ram_tables() -> list:
    lines = []
    for case in ("vi_en_de", "de_ru_en"):
        path = RESULTS / f"s021_ram_{case}.json"
        if not path.exists():
            continue
        ram = json.loads(path.read_text(encoding="utf-8"))
        lines += [f"### {case} (ASR de = {ram['asr_de']}; MT: {', '.join(ram['mt_models'])})", "",
                  "| Step | working set MB | peak MB |", "|---|---|---|"]
        lines += [f"| {s['step']} | {s['working_set_mb']} | {s['peak_wset_mb']} |" for s in ram["steps"]]
        lines += ["", f"Peak working set {ram['peak_wset_mb']} MB (limit {ram['limit_mb']} MB).", ""]
    return lines


def size_table() -> list:
    path = RESULTS / "s021_size.json"
    if not path.exists():
        return []
    sizes = json.loads(path.read_text(encoding="utf-8"))["sizes"]
    lines = ["| Part | files | raw MB | zip MB |", "|---|---|---|---|"]
    for name, v in sizes.items():
        if "zip_mb" in v:
            lines.append(f"| {name} | {v['files']} | {v['raw_bytes'] / 2**20:.1f} | {v['zip_mb']} |")
    lines += ["", "ASR + mt en_de + mt de_en, zip MB: " + ", ".join(f"{k} {v}" for k, v in sizes["total_asr_plus_mt_en_de_and_de_en"].items())]
    return lines


def write_tables() -> int:
    parts = ["## ASR", *asr_table(), "", "## Translation and punctuation", *mt_tables(), "", "## RAM", *ram_tables(), "## Size", *size_table()]
    (RESULTS / "s021_tables.md").write_text("\n".join(parts) + "\n", encoding="utf-8")
    print("\n".join(parts))
    return 0
