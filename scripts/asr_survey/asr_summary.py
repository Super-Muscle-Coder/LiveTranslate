"""S-017: read results/survey/s017_raw/*.json and write results/survey/s017_summary.csv (+ s017_e2_language.json).
No ranking, no conclusion: one row per config."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asr_core as K  # noqa: E402

CFG = K.load_config()
RESULTS = K.ROOT / CFG["paths"]["results_dir"]
RAW = RESULTS
PREFIX = CFG["paths"]["raw_prefix"]
SUMMARY_CSV = RESULTS / "s017_summary.csv"
E2_JSON = RESULTS / "s017_e2_language.json"
DEV = CFG["data"]["dev_datasets"]
SHORT_S = CFG["timing"]["short_segment_s"]
ROUND = 4


def rate(errors, totals):
    return None if not totals else round(sum(errors) / sum(totals), ROUND)


def summarize(data: dict) -> dict:
    row = {"label": data["label"], "model": data.get("model_key"), "model_name": data.get("model_name"),
           "min_silence_ms": data.get("min_silence_ms"), "hotwords": data.get("hotwords"), "status": data["status"],
           "note": data.get("error") or ""}
    if data["status"] != "ok":
        return row
    clips, segs = data["clip_rows"], data["segment_rows"]
    row.update(wer=rate([c["errors"] for c in clips], [c["ref_words"] for c in clips]),
               cer=rate([c["char_errors"] for c in clips], [c["ref_chars"] for c in clips]))
    for dataset in DEV:
        subset = [c for c in clips if c["dataset"] == dataset]
        row[f"wer_{dataset}"] = rate([c["errors"] for c in subset], [c["ref_words"] for c in subset])
    with_terms = [c for c in clips if c["terms_total"]]
    row.update(terms_found=sum(c["terms_found"] for c in with_terms), terms_total=sum(c["terms_total"] for c in with_terms))
    per_turn = [c["segments"] for c in clips]
    decode = [s["decode_ms"] for s in segs]
    latency = [K.estimated_endpoint_latency_ms(data["min_silence_ms"], d) for d in decode]
    decoded_s = sum(s["dur_s"] for s in segs)
    row.update(clips_n=len(clips), segments_n=len(segs), segments_per_turn_mean=round(sum(per_turn) / len(per_turn), 2),
               segments_per_turn_median=K.median(per_turn),
               short_segment_rate=round(sum(s["dur_s"] < SHORT_S for s in segs) / len(segs), ROUND),
               decode_ms_median=round(K.median(decode), 1), decode_ms_p95=round(K.percentile_95(decode), 1),
               endpoint_latency_est_median_ms=round(K.median(latency), 1),
               endpoint_latency_est_p95_ms=round(K.percentile_95(latency), 1),
               rtf=round(sum(decode) / 1000 / decoded_s, ROUND), load_s=data["load_s"],
               ram_after_load_mb=data["ram_after_load_mb"], peak_ram_mb=data["peak_ram_mb_end"],
               empty_or_odd_segments=sum(s["empty_or_odd"] for s in segs),
               alphabet_flag_segments=sum(s["alphabet_flag"] is not None for s in segs),
               text_stable=data["text_stable"], noisy_baseline=data["quiet_check"]["noisy_baseline"],
               baseline_cpu_pct=data["quiet_check"]["baseline_cpu_pct"], torch_imported=data["torch_imported"],
               sherpa_onnx=data["sherpa_onnx"])
    return row


def e2_language(rows_by_label: dict) -> dict:
    out = {}
    for label, data in rows_by_label.items():
        if data.get("model_key") != "E2" or data["status"] != "ok":
            continue
        flagged = [{"segment": f"{s['dataset']}/{s['clip']}#{s['index']}", "flag": s["alphabet_flag"]}
                   for s in data["segment_rows"] if s["alphabet_flag"]]
        out[label] = {"segments_n": len(data["segment_rows"]), "flagged_n": len(flagged), "flagged": flagged,
                      "method": "alphabet only (no language identifier in the venv)"}
    return out


def main():
    loaded = {p.stem[len(PREFIX):]: json.loads(p.read_text(encoding="utf-8")) for p in sorted(RAW.glob(f"{PREFIX}*.json"))}
    rows = [summarize(d) for d in loaded.values()]
    columns = []
    for row in rows:
        columns += [k for k in row if k not in columns]
    with open(SUMMARY_CSV, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    E2_JSON.write_text(json.dumps(e2_language(loaded), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(rows)} configs -> {SUMMARY_CSV}")


if __name__ == "__main__":
    main()
