"""S-026 tables: gate evaluation and ranking from the raw simulation numbers. Numbers only; no configuration is chosen here.
Run: scripts\\survey\\.venv\\Scripts\\python scripts\\punct_survey\\s026_tables.py <STAMP>
Reads results/survey/s026_raw_<lang>_<STAMP>.json (4 files), the S-025 raw numbers (engine flag off / on) and the S-024b simulation JSON.
Writes results/survey/s026_tables_<STAMP>.md and s026_grid_<STAMP>.csv (never overwrites)."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from punct_core import Tally  # noqa: E402
from s024_metrics import lat_summary  # noqa: E402

ROOT = HERE.parents[1]
OUT = ROOT / "results" / "survey"
LANGS = ("vi", "en", "ru", "en-l2vi")
POOL3 = ("vi", "en", "ru")
S025 = OUT / "s025_raw_20261123T051541Z.json"
S024B = "20261121T172107Z"
# locked thresholds (.plans/v5/lock_a2_v5.md), copied, not changed
G1, G2, G3_MARGIN = 0.62, 0.50, 0.10
G4_P50, G4_P95, G5_P50, G5_P95 = 2600, 6500, 1200, 4500
G8_MAX_RISE = 0.05
# bench fragmented_ratio of the engine with the flag off (G6 baseline), copied from results/bench/b015v3_scores_*.json via S-025 raw
GATE_NAMES = ("G1", "G2", "G3", "G4", "G5", "G6", "G8")


def load_raw(stamp: str) -> dict:
    return {lg: json.loads((OUT / f"s026_raw_{lg}_{stamp}.json").read_text(encoding="utf-8")) for lg in LANGS}


def baselines() -> dict:
    s = json.loads(S025.read_text(encoding="utf-8"))
    off = {lg: {"f1": s["sets"][f"{lg}|off"]["score"]["tally"]["1"]["f1"], "frag": s["bench_copied"][lg]["fragmented_off"],
                "flicker": s["sets"][f"{lg}|off"]["flicker"]["flicker_ratio"], "removed": s["sets"][f"{lg}|off"]["flicker"]["removed_words"],
                "final_words": s["sets"][f"{lg}|off"]["flicker"]["final_words"]} for lg in LANGS}
    on = {lg: {"f1": s["sets"][f"{lg}|on"]["score"]["tally"]["1"]["f1"], "frag": s["bench_copied"][lg]["fragmented_on"],
               "flicker": s["sets"][f"{lg}|on"]["flicker"]["flicker_ratio"], "lt450": s["sets"][f"{lg}|on"]["lat"]["lt450"],
               "ge450": s["sets"][f"{lg}|on"]["lat"]["ge450"]} for lg in LANGS}
    pooled_off = s["pooled"]["flicker_all4|off"]["ratio"]
    return {"off": off, "on": on, "flicker_off_pooled": pooled_off, "flicker_on_pooled": s["pooled"]["flicker_all4|on"]["ratio"],
            "pooled3_on": s["pooled"]["vi+en+ru|on"]}


def pooled_f1(cells: dict, langs) -> dict:
    t = Tally()
    for lg in langs:
        x = cells[lg]["tally"]["1"]
        t.add(x["tp"], x["n_pred"], x["n_ref"])
    return t.as_dict()


def pooled_lat(cells: dict, langs, key: str) -> dict:
    xs = [v for lg in langs for v in cells[lg]["lat_samples"][key]]
    return lat_summary(xs)


def evaluate(cells: dict, base: dict) -> dict:
    """cells: {lang: cell} of one configuration. Returns the numbers and the pass/fail of each simulable gate."""
    f_pool = pooled_f1(cells, POOL3)
    f = {lg: cells[lg]["tally"]["1"]["f1"] for lg in LANGS}
    lat1, lat2 = pooled_lat(cells, POOL3, "lt450"), pooled_lat(cells, POOL3, "ge450")
    set_lat = {lg: {"lt450": lat_summary(cells[lg]["lat_samples"]["lt450"]), "ge450": lat_summary(cells[lg]["lat_samples"]["ge450"])} for lg in LANGS}
    frag = {lg: cells[lg]["frag_time"] / cells[lg]["frag_time_scored"] for lg in LANGS}
    rem = sum(cells[lg]["flicker_bench"]["removed"] for lg in LANGS)
    fin = sum(cells[lg]["flicker_bench"]["final_words"] for lg in LANGS)
    fl = {lg: cells[lg]["flicker_bench"]["ratio"] for lg in LANGS}
    fl_pool = rem / fin
    rem_n = sum(cells[lg]["flicker_norm"]["removed"] for lg in LANGS)
    fin_n = sum(cells[lg]["flicker_norm"]["final_words"] for lg in LANGS)
    off = base["off"]
    g3 = {lg: f[lg] >= off[lg]["f1"] + G3_MARGIN for lg in LANGS}
    g4 = lat1["p50"] <= G4_P50 and lat1["p95"] <= G4_P95
    g5 = lat2["p50"] <= G5_P50 and lat2["p95"] <= G5_P95
    g6 = {lg: frag[lg] <= off[lg]["frag"] for lg in LANGS}
    g8_rise = fl_pool - base["flicker_off_pooled"]
    g8_set = {lg: fl[lg] - off[lg]["flicker"] for lg in LANGS}
    gates = {"G1": f_pool["f1"] >= G1, "G2": f["vi"] >= G2, "G3": all(g3.values()), "G4": g4, "G5": g5, "G6": all(g6.values()),
             "G8": g8_rise <= G8_MAX_RISE}
    g4_set = {lg: set_lat[lg]["lt450"]["p50"] is None or (set_lat[lg]["lt450"]["p50"] <= G4_P50 and set_lat[lg]["lt450"]["p95"] <= G4_P95) for lg in LANGS}
    g5_set = {lg: set_lat[lg]["ge450"]["p50"] is None or (set_lat[lg]["ge450"]["p50"] <= G5_P50 and set_lat[lg]["ge450"]["p95"] <= G5_P95) for lg in LANGS}
    g8_ok_set = {lg: g8_set[lg] <= G8_MAX_RISE for lg in LANGS}
    sub = sum(g3.values()) + sum(g6.values()) + sum(g4_set.values()) + sum(g5_set.values()) + sum(g8_ok_set.values())
    jumps = {k: sum(cells[lg]["jumps"][k] for lg in LANGS) for k in ("shown", "jump_display", "jump_final", "jump_last_word")}
    n_sent = sum(cells[lg]["n_sentences"] for lg in LANGS)
    over30 = sum(cells[lg]["over30"] for lg in LANGS)
    audio_s = sum(cells[lg]["_audio_ms"] for lg in LANGS) / 1000.0
    return {"f_pool": f_pool, "f": f, "lat1": lat1, "lat2": lat2, "set_lat": set_lat, "frag": frag, "flick": fl, "flick_pool": fl_pool,
            "flick_norm_pool": rem_n / fin_n, "flick_rise": g8_rise, "flick_set_rise": g8_set, "g3": g3, "g6": g6, "g4_set": g4_set,
            "g5_set": g5_set, "g8_set": g8_ok_set, "gates": gates, "n_gates": sum(gates.values()), "sub": sub, "jumps": jumps,
            "n_sentences": n_sent, "over30": over30, "over30_share": over30 / n_sent, "words_p99": {lg: cells[lg]["words_p99"] for lg in LANGS},
            "words_max": max(cells[lg]["words_max"] for lg in LANGS), "calls_per_s": sum(cells[lg]["calls"] for lg in LANGS) / audio_s,
            "frag_words": {lg: cells[lg]["ref_sentences_split"] / cells[lg]["n_ref_sentences"] for lg in LANGS},
            "n_pred": {lg: cells[lg]["n_pred_sentences"] for lg in LANGS},
            "forced": {lg: cells[lg]["forced"] for lg in LANGS}, "reasons": {lg: cells[lg]["commit_reasons"] for lg in LANGS}}


def by_config(raw: dict) -> dict:
    out = {}
    for lg in LANGS:
        for c in raw[lg]["configs"]:
            c = dict(c)
            c["_audio_ms"] = raw[lg]["audio_ms"]
            key = (c["cfg"]["v1"], c["cfg"]["v2"], c["cfg"]["K"], c["cfg"]["M"], c["cfg"]["N"])
            out.setdefault(key, {})[lg] = c
    return out


def label_of(key) -> str:
    v1, v2, k, m, n = key
    parts = (["V1"] if v1 else []) + (["V2"] if v2 else []) + ([f"V3(K={k})"] if k != 2 else []) + ([f"V4(M={m})"] if m else []) + \
        ([f"V5(N={n})"] if n != 60 else [])
    return "+".join(parts) if parts else "baseline"


def ms(x):
    return "-" if x is None else f"{x:.0f}"


def lat_cell(s):
    return f"{ms(s['p50'])} / {ms(s['p95'])} ({s['n']})"


def mark(ok):
    return "ok" if ok else "FAIL"


def row_main(label, e):
    g = e["gates"]
    flag = " ".join(f"{n}:{mark(g[n])}" for n in GATE_NAMES)
    return (f"| {label} | {e['n_gates']}/7 | {e['sub']}/20 | {e['f_pool']['f1']:.3f} | {e['f']['vi']:.3f} | {e['f']['en']:.3f} | {e['f']['ru']:.3f} | "
            f"{e['f']['en-l2vi']:.3f} | {lat_cell(e['lat1'])} | {lat_cell(e['lat2'])} | "
            f"{e['frag']['vi']:.4f} / {e['frag']['en']:.4f} / {e['frag']['ru']:.4f} / {e['frag']['en-l2vi']:.4f} | {e['flick_pool']:.3f} ({e['flick_rise']:+.3f}) | "
            f"{e['flick_norm_pool']:.3f} | {e['jumps']['jump_display']}/{e['jumps']['shown']} | {100 * e['over30_share']:.1f} % | {e['calls_per_s']:.2f} | {flag} |")


MAIN_HEAD = ("| config | gates | sub | F1 vi+en+ru | F1 vi | F1 en | F1 ru | F1 en-l2vi | G4 lat<450 p50 / p95 (n) | G5 lat>=450 p50 / p95 (n) | "
             "time-frag vi / en / ru / en-l2vi | flicker bench pooled (rise) | flicker norm pooled | mark jumps / shown | >30 words | calls/s | gates |\n"
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def main():
    stamp = sys.argv[1]
    raw = load_raw(stamp)
    base = baselines()
    cfgs = by_config(raw)
    ev = {k: evaluate(v, base) for k, v in cfgs.items()}
    out_md = OUT / f"s026_tables_{stamp}.md"
    out_csv = OUT / f"s026_grid_{stamp}.csv"
    assert not out_md.exists() and not out_csv.exists()
    L = []
    w = L.append
    w(f"# S-026 tables (generated by `scripts/punct_survey/s026_tables.py` from `s026_raw_<lang>_{stamp}.json`)\n")
    w("Numbers only. No configuration is chosen. 'gates' = simulable locked gates passed (G1 G2 G3 G4 G5 G6 G8; G7, G9, G10, G11 cannot be measured here). "
      "'sub' = sub-checks passed of 20: G3 per set (4), G6 per set (4), G4 per set (4), G5 per set (4), G8 per set (4). "
      "Thresholds copied from `.plans/v5/lock_a2_v5.md`; G3 and G6 and G8 baselines are the ENGINE flag-off numbers of S-025 (F1 "
      + ", ".join(f"{lg} {base['off'][lg]['f1']:.4f}" for lg in LANGS) + "; bench fragmented_ratio "
      + ", ".join(f"{lg} {base['off'][lg]['frag']:.4f}" for lg in LANGS) + f"; pooled flicker {base['flicker_off_pooled']:.3f}). "
      "G4/G5 are judged on the pooled vi+en+ru latency (the reading of S-025); per-set results are in section 4.\n")

    # ---- 1. baseline reproduction
    w("## 1. Baseline (K=2, theta=0.7, Y_max=3000, N=60, W=64) against S-024b and against the real engine run (S-025)\n")
    b = ev[(False, False, 2, 0, 60)]
    ident = []
    for lg in LANGS:
        ref = json.loads((OUT / f"s024b_sim_{lg}_{S024B}.json").read_text(encoding="utf-8"))
        r = next(x for x in ref["configs"] if (x["K"], x["theta"], x["Ymax"], x["N"], x["src"]) == (2, 0.7, 3000, 60, "S"))
        c = cfgs[(False, False, 2, 0, 60)][lg]
        same = (r["tally"] == c["tally"] and r["lat_samples"] == c["lat_samples"] and r["n_commits"] == sum(c["commit_reasons"].values())
                and r["calls"] == c["calls"] and r["ref_sentences_split"] == c["ref_sentences_split"])
        ident.append((lg, same, r["tally"]["1"]["f1"], c["tally"]["1"]["f1"], r["n_commits"], sum(c["commit_reasons"].values())))
    w("Identity with the stored S-024b simulation (same configuration, same data): tally (tolerances 0/1/2), latency samples, number of commits, model calls, split reference sentences.\n")
    w("| set | identical to S-024b | F1 S-024b | F1 here | commits S-024b | commits here |\n|---|---|---|---|---|---|")
    for lg, same, f0, f1, n0, n1 in ident:
        w(f"| {lg} | {'yes' if same else 'NO'} | {f0:.4f} | {f1:.4f} | {n0} | {n1} |")
    w("")
    w("Against the real engine with the flag on (S-025, B-019 logs). The simulation also models what the engine shows (partial display and committed text), so G6 (time level) and G8 are reproduced here too:\n")
    w("| set | F1 sim | F1 engine | time-frag sim | engine | flicker bench sim | engine | lat<450 p50/p95 sim | engine | lat>=450 p50/p95 sim | engine |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for lg in LANGS:
        o = base["on"][lg]
        s = b["set_lat"][lg]
        w(f"| {lg} | {b['f'][lg]:.4f} | {o['f1']:.4f} | {b['frag'][lg]:.4f} | {o['frag']:.4f} | {b['flick'][lg]:.3f} | {o['flicker']:.3f} | "
          f"{ms(s['lt450']['p50'])} / {ms(s['lt450']['p95'])} | {ms(o['lt450']['p50'])} / {ms(o['lt450']['p95'])} | "
          f"{ms(s['ge450']['p50'])} / {ms(s['ge450']['p95'])} | {ms(o['ge450']['p50'])} / {ms(o['ge450']['p95'])} |")
    p3 = base["pooled3_on"]
    w(f"| vi+en+ru | {b['f_pool']['f1']:.4f} | {p3['f1']['f1']:.4f} | | | | | {ms(b['lat1']['p50'])} / {ms(b['lat1']['p95'])} | {ms(p3['lat']['lt450']['p50'])} / {ms(p3['lat']['lt450']['p95'])} | "
      f"{ms(b['lat2']['p50'])} / {ms(b['lat2']['p95'])} | {ms(p3['lat']['ge450']['p50'])} / {ms(p3['lat']['ge450']['p95'])} |")
    w(f"| pooled 4 sets flicker | | | | | {b['flick_pool']:.3f} | {base['flicker_on_pooled']:.3f} | | | | |")
    w("\nThe simulation does not include the model inference time (the engine's latency does), see S-025 section 5.\n")

    # ---- 2. singles
    singles = [(False, False, 2, 0, 60), (True, False, 2, 0, 60), (False, True, 2, 0, 60), (False, False, 1, 0, 60), (False, False, 2, 3, 60),
               (False, False, 2, 4, 60), (False, False, 2, 0, 30), (False, False, 2, 0, 40)]
    w("## 2. Each variant alone (all other parameters at the locked values)\n")
    w(MAIN_HEAD)
    for k in singles:
        w(row_main(label_of(k), ev[k]))
    w("")
    w("Change of each single variant against the baseline (positive = higher):\n")
    w("| variant | dF1 pooled | dF1 vi | dF1 en | dF1 ru | dF1 en-l2vi | dp50 lat<450 (ms) | dp95 lat<450 | dp50 lat>=450 | dp95 lat>=450 | dflicker bench pooled | dflicker norm pooled | d>30 words (pts) | dsentences |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k in singles[1:]:
        e = ev[k]
        d = lambda a, c: a - c  # noqa: E731
        w(f"| {label_of(k)} | {d(e['f_pool']['f1'], b['f_pool']['f1']):+.3f} | {d(e['f']['vi'], b['f']['vi']):+.3f} | {d(e['f']['en'], b['f']['en']):+.3f} | "
          f"{d(e['f']['ru'], b['f']['ru']):+.3f} | {d(e['f']['en-l2vi'], b['f']['en-l2vi']):+.3f} | {d(e['lat1']['p50'], b['lat1']['p50']):+.0f} | "
          f"{d(e['lat1']['p95'], b['lat1']['p95']):+.0f} | {d(e['lat2']['p50'], b['lat2']['p50']):+.0f} | {d(e['lat2']['p95'], b['lat2']['p95']):+.0f} | "
          f"{d(e['flick_pool'], b['flick_pool']):+.3f} | {d(e['flick_norm_pool'], b['flick_norm_pool']):+.3f} | "
          f"{100 * d(e['over30_share'], b['over30_share']):+.1f} | {e['n_sentences'] - b['n_sentences']:+d} |")
    w("")

    # ---- 3. ranking
    order = sorted(ev, key=lambda k: (-ev[k]["n_gates"], -ev[k]["sub"], -ev[k]["f_pool"]["f1"], k))
    w("## 3. All 72 configurations (V1 x V2 x K{2,1} x M{off,3,4} x N{60,30,40}) ranked by: simulable gates passed, then sub-checks passed, then pooled F1\n")
    w("The rank key is a plain count; it is a way to order the table, not a recommendation. Top 20:\n")
    w(MAIN_HEAD)
    for k in order[:20]:
        w(row_main(label_of(k), ev[k]))
    w("")
    w("Rank of the baseline and of each single variant in that order: " + ", ".join(f"{label_of(k)} #{order.index(k) + 1}" for k in singles) + ".\n")

    # ---- 4. per-set G4/G5, G6, G8 detail for the baseline, singles and top 5
    shown = list(dict.fromkeys(singles + order[:5]))
    w("## 4. Per-set detail (baseline, each single, top 5 of the ranking)\n")
    w("### 4a. G4 / G5 latency per set: p50 / p95 ms (n); 'ok' marks the locked thresholds applied to that set alone\n")
    w("| config | " + " | ".join(f"{lg} lat<450 | {lg} lat>=450" for lg in LANGS) + " |\n|---|" + "---|" * 8)
    for k in shown:
        e = ev[k]
        cells = []
        for lg in LANGS:
            s = e["set_lat"][lg]
            cells += [f"{lat_cell(s['lt450'])} {mark(e['g4_set'][lg])}", f"{lat_cell(s['ge450'])} {mark(e['g5_set'][lg])}"]
        w(f"| {label_of(k)} | " + " | ".join(cells) + " |")
    w("\n### 4b. G6 fragmentation (time level, bench definition) per set against the engine flag-off baseline; word-level share of reference sentences with a stray cut\n")
    w("| config | " + " | ".join(f"{lg} time (<= {base['off'][lg]['frag']:.4f}?)" for lg in LANGS) + " | " + " | ".join(f"{lg} word-level" for lg in LANGS) + " | sentences " + " |\n|---|" + "---|" * 9)
    for k in shown:
        e = ev[k]
        w(f"| {label_of(k)} | " + " | ".join(f"{e['frag'][lg]:.4f} {mark(e['g6'][lg])}" for lg in LANGS) + " | " +
          " | ".join(f"{e['frag_words'][lg]:.3f}" for lg in LANGS) + " | " + " / ".join(str(e["n_pred"][lg]) for lg in LANGS) + " |")
    w("\n### 4c. G8 flicker per set (bench definition, verbatim) and its rise over the engine flag-off value; mark jumps (V1 metric)\n")
    w("| config | " + " | ".join(f"{lg} (off {base['off'][lg]['flicker']:.3f})" for lg in LANGS) + " | pooled (off " + f"{base['flicker_off_pooled']:.3f}" + ") | norm pooled | jumps display / final / at last stable word / shown |\n|---|" + "---|" * 7)
    for k in shown:
        e = ev[k]
        j = e["jumps"]
        w(f"| {label_of(k)} | " + " | ".join(f"{e['flick'][lg]:.3f} ({e['flick_set_rise'][lg]:+.3f} {mark(e['g8_set'][lg])})" for lg in LANGS) +
          f" | {e['flick_pool']:.3f} ({e['flick_rise']:+.3f} {mark(e['gates']['G8'])}) | {e['flick_norm_pool']:.3f} | {j['jump_display']} / {j['jump_final']} / {j['jump_last_word']} / {j['shown']} |")
    w("\n### 4d. Sentence length (words): share over 30 and p99 per set (bench `over_long_words_ratio` uses > 30 words)\n")
    w("| config | over 30 (pooled) | p99 vi / en / ru / en-l2vi | longest | model calls per s |\n|---|---|---|---|---|")
    for k in shown:
        e = ev[k]
        w(f"| {label_of(k)} | {100 * e['over30_share']:.1f} % ({e['over30']}/{e['n_sentences']}) | " + " / ".join(str(e["words_p99"][lg]) for lg in LANGS) +
          f" | {e['words_max']} | {e['calls_per_s']:.2f} |")
    w("\n### 4e. Commit reasons and forced-cut checks (V2)\n")
    w("| config | " + " | ".join(lg for lg in LANGS) + " |\n|---|" + "---|" * 4)
    for k in shown:
        e = ev[k]
        cell = []
        for lg in LANGS:
            r = e["reasons"][lg]
            f = e["forced"][lg]
            cell.append(", ".join(f"{a} {r[a]}" for a in sorted(r)) + (f"; forced checks {f['confirmed']}/{f['armed']}" if f["armed"] else ""))
        w(f"| {label_of(k)} | " + " | ".join(cell) + " |")
    w("")
    out_md.write_text("\n".join(L), encoding="utf-8")

    cols = ["config", "v1", "v2", "K", "M", "N", "gates", "sub", "f1_pool", "f1_vi", "f1_en", "f1_ru", "f1_en_l2vi", "lat1_p50", "lat1_p95", "lat1_n", "lat2_p50", "lat2_p95",
            "lat2_n", "frag_vi", "frag_en", "frag_ru", "frag_en_l2vi", "flicker_pool", "flicker_rise", "flicker_norm_pool", "jump_display", "jump_final", "marks_shown",
            "over30_share", "calls_per_s"] + [f"gate_{n}" for n in GATE_NAMES] + [f"lat1_{lg}_{q}" for lg in LANGS for q in ("p50", "p95", "n")] + \
           [f"lat2_{lg}_{q}" for lg in LANGS for q in ("p50", "p95", "n")]
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(cols)
        for k in order:
            e = ev[k]
            v1, v2, kk, m, n = k
            row = [label_of(k), v1, v2, kk, m, n, e["n_gates"], e["sub"], e["f_pool"]["f1"], e["f"]["vi"], e["f"]["en"], e["f"]["ru"], e["f"]["en-l2vi"],
                   e["lat1"]["p50"], e["lat1"]["p95"], e["lat1"]["n"], e["lat2"]["p50"], e["lat2"]["p95"], e["lat2"]["n"], e["frag"]["vi"], e["frag"]["en"],
                   e["frag"]["ru"], e["frag"]["en-l2vi"], e["flick_pool"], e["flick_rise"], e["flick_norm_pool"], e["jumps"]["jump_display"],
                   e["jumps"]["jump_final"], e["jumps"]["shown"], e["over30_share"], e["calls_per_s"]] + [e["gates"][n_] for n_ in GATE_NAMES]
            for lg in LANGS:
                s = e["set_lat"][lg]["lt450"]
                row += [s["p50"], s["p95"], s["n"]]
            for lg in LANGS:
                s = e["set_lat"][lg]["ge450"]
                row += [s["p50"], s["p95"], s["n"]]
            wr.writerow(row)
    print("wrote", out_md)
    print("wrote", out_csv)


if __name__ == "__main__":
    main()
