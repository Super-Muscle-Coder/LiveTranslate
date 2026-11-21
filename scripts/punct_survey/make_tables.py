"""S-022: assemble result tables (markdown) from the s022_*.json files (latest file per kind/runner). Prints to stdout; the report
file s022_report.md is written by hand around these tables. No verdicts: thresholds are shown next to numbers only."""
import glob
import json
from pathlib import Path

RES = Path(__file__).resolve().parents[2] / "results" / "survey"
RUNNERS = ["xlmr47_bad_code", "sherpa_online_punct_en", "sherpa_ct_transformer_zh_en_int8", "horizon_small", "horizon_base"]
LANGS = ["vi", "en", "ru", "en-l2vi"]


def latest(pattern):
    files = sorted(x for x in glob.glob(str(RES / pattern)) if "forcedlangs" in x or "forcedlangs" in pattern or "_forced" not in x)
    if "forcedlangs" not in pattern:
        files = [x for x in files if "forcedlangs" not in x]
    return json.load(open(files[-1], encoding="utf-8")) if files else None


def f(x, nd=3):
    return "n/a" if x is None else f"{x:.{nd}f}"


def main():
    base = latest("s022_quality_baseline_*.json")
    print("## Baseline (engine cut points, tol +-1 word)\n")
    print("| set | engine segments | ref boundaries | P | R | F1 | F1 gap150 | F1 gap250 | F1 gap350 | F1 gaps 150-350 pooled |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for l in LANGS:
        v = base["per_lang"][l]["1"]
        g = v["bucket_by_gap"]
        print(f"| {l} | {base['data'][l]['engine_segments']} | {v['boundary']['n_ref']} | {f(v['boundary']['p'])} | {f(v['boundary']['r'])} | "
              f"{f(v['boundary']['f1'])} | {f(g['150']['f1'])} | {f(g['250']['f1'])} | {f(g['350']['f1'])} | {f(v['bucket_150_350']['f1'])} |")
    for tol in ("0", "1", "2"):
        p = base["pooled_vi_en_ru"][tol]
        print(f"\nPooled vi+en+ru, tol +-{tol}: P {f(p['p'])} R {f(p['r'])} F1 {f(p['f1'])} (tp {p['tp']}, pred {p['n_pred']}, ref {p['n_ref']})")
    print("\n## Candidates, per language (tol +-1 word): boundary F1 | '.' F1 | ',' F1 | F1 at gaps 150-350\n")
    print("| runner | lang | in card | boundary F1 (P/R) | . F1 | , F1 | gaps150-350 F1 | pred sentences |")
    print("|---|---|---|---|---|---|---|---|")
    for r in RUNNERS:
        for suffix in ("", "_forcedlangs"):
            d = latest(f"s022_quality_{r}{suffix}_*.json")
            if d is None:
                continue
            for l in LANGS:
                v = d["per_lang"].get(l, {})
                if not v.get("supported"):
                    if suffix == "":
                        print(f"| {r} | {l} | no (not run) | - | - | - | - | - |")
                    continue
                if suffix == "_forcedlangs" and v.get("in_model_card_language_list"):
                    continue
                t = v["by_tol"]["1"]
                card = "yes" if v.get("in_model_card_language_list", True) else "NO (informational)"
                print(f"| {r} | {l} | {card} | {f(t['boundary']['f1'])} ({f(t['boundary']['p'],2)}/{f(t['boundary']['r'],2)}) | "
                      f"{f(t['dot']['f1']) if t['dot']['n_ref'] else '-'} | {f(t['comma']['f1']) if t['comma']['n_ref'] else '-'} | "
                      f"{f(t['bucket_150_350']['f1'])} | {v['n_pred_sentences']} |")
    print("\n## Candidates: pooled P1-P4, P9, P5-P7 (tol +-1 word; P1 pooled only over the languages in the model card)\n")
    print("| runner | P1 pooled F1 (langs) | P2 F1 | P3 . F1 | P4 , F1 | P9 de . F1 | P5 p95 ms | P6 extra RAM MB | P7 zip MB |")
    print("|---|---|---|---|---|---|---|---|---|")
    for r in RUNNERS:
        d = latest(f"s022_quality_{r}_*.json")
        pf = latest(f"s022_perf_{r}_*.json")
        if d is None:
            continue
        pl = d["pooled"]["1"]
        p9 = d["p9_de_dot_f1"]
        p9s = f(p9["1"]["f1"]) if "1" in p9 else "no"
        lat = pf["latency_ms"]["p95"] if pf else None
        ram = pf["ram"]["extra_after_run_mb"] if pf else None
        z = pf["zip_mb"] if pf else None
        print(f"| {r} | {f(pl['p1_boundary_vi_en_ru']['f1'])} ({'+'.join(pl['languages_included'])}) | {f(pl['p2_bucket_150_350']['f1'])} | "
              f"{f(pl['p3_dot']['f1'])} | {f(pl['p4_comma']['f1'])} | {p9s} | {f(lat,1)} | {f(ram,0)} | {f(z,1)} |")


if __name__ == "__main__":
    main()
