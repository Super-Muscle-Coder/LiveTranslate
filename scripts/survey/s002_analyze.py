"""S-002 Viec 4: aggregate s002_asr.jsonl and s002_mt.jsonl, paired bootstrap comparisons, write the report.

  python s002_analyze.py     # writes results/survey/s002_report.md and s002_summary.json (new files)

Pooled WER/CER = total errors / total reference words (never an average of sentences). Paired bootstrap on clips,
1000 rounds, fixed seed, 95% interval (percentiles 2.5 / 97.5). Hard sets are described only (40 clips, 24 selection).
"""
import json
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import s002_common as C  # noqa: E402

S001_ASR = C.RESULTS / "s001_asr_speed.jsonl"
S001_MT = C.RESULTS / "s001_mt_speed.jsonl"
SPEED_SET, SPEED_THREADS, SPEED_AUDIO_S = "P4", 2, 10
PUNCTUATION_LOSS_POINTS = 3.0       # doc 02 section 4.5: add a punctuation model when the loss is >= 3 chrF++ points
ASR_MODELS = {"vi": ["zipformer_vi", "phowhisper_small_ct2"],
              "en": ["parakeet_tdt_0.6b_v2", "moonshine_tiny_en", "moonshine_base_en"]}
ASR_DEFAULT = {"vi": "zipformer_vi", "en": "parakeet_tdt_0.6b_v2"}
MT_MODELS = ["envit5", "opus_mt"]
DIRECTIONS = ["vi-en", "en-vi"]
DATASET_NOTES = {
    "ds-quiet": "nói nhỏ KHÔNG đều: 5/40 đoạn đỉnh ≤ -24 dBFS, 25 đoạn -24..-18, 10 đoạn trên -18 (gần mức bình thường)",
    "ds-loud": "đỉnh trung vị -4,8 dBFS; 3 đoạn chạm trần 1-6 mẫu (không đáng kể)",
    "ds-fast": "nói nhanh", "ds-slow": "nói chậm", "ds-disfluent": "chèn từ đệm vào tiếng, đáp án không ghi từ đệm",
    "ds-mispron": "ngọng, sai âm, sai ngữ điệu: MÔ PHỎNG do người nói cố ý",
}


# ------------------------------------------------------------------------------------------------ helpers
def pct(x, digits=1):
    return "—" if x is None else f"{100 * x:.{digits}f}%".replace(".", ",")


def num(x, digits=2):
    return "—" if x is None else f"{x:.{digits}f}".replace(".", ",")


def ci_text(b, scale=1.0, digits=2, unit=""):
    f = lambda v: f"{v * scale:+.{digits}f}".replace(".", ",")  # noqa: E731
    mark = " **(khác thật)**" if b["excludes_zero"] else " (chứa 0)"
    return f"{f(b['point'])}{unit} [{f(b['ci_low'])}; {f(b['ci_high'])}]{mark}"


def by_key(rows, *keys):
    out = {}
    for r in rows:
        out.setdefault(tuple(r[k] for k in keys), []).append(r)
    return out


def chrf_stats(row):
    from sacrebleu.metrics import CHRF
    return CHRF(word_order=C.CHRF_WORD_ORDER)._extract_corpus_statistics(
        [row["hypothesis"]], [[row["reference_translation"]]])[0]


def chrf_corpus(stat_matrix):
    from sacrebleu.metrics import CHRF
    return CHRF(word_order=C.CHRF_WORD_ORDER)._compute_score_from_stats(list(np.sum(stat_matrix, axis=0))).score


# ------------------------------------------------------------------------------------------------ ASR
def asr_table(asr_rows):
    """{(dataset, model): {n, words, wer, cer, ...}}"""
    table = {}
    for (dataset, model), rows in by_key(asr_rows, "dataset_id", "model").items():
        words = [r["ref_words"] for r in rows]
        entry = {"n": len(rows), "ref_words": sum(words), "wer": C.pooled_rate([r["errors"] for r in rows], words),
                 "cer": C.pooled_rate([r["char_errors"] for r in rows], [r["ref_chars"] for r in rows]),
                 "language": rows[0]["language"], "decode_median_s": statistics.median(r["decode_seconds"] for r in rows)}
        if dataset == C.DISFLUENT_DATASET:
            entry["wer_no_fillers"] = C.pooled_rate([r["errors_no_fillers"] for r in rows], words)
            entry["cer_no_fillers"] = C.pooled_rate([r["char_errors_no_fillers"] for r in rows],
                                                    [r["ref_chars"] for r in rows])
        table[(dataset, model)] = entry
    return table


def wer_of(rows, indices):
    return C.pooled_rate([rows[i]["errors"] for i in indices], [rows[i]["ref_words"] for i in indices])


def asr_own_ci(rows):
    rows = sorted(rows, key=lambda r: r["clip_id"])
    return C.paired_bootstrap(len(rows), lambda idx: wer_of(rows, idx))


def asr_compare(asr_rows, language):
    """default - alternative on ds-clean; paired by clip_id."""
    out = {}
    clean = [r for r in asr_rows if r["dataset_id"] == C.MAIN_DATASET and r["language"] == language]
    per_model = {m: {r["clip_id"]: r for r in clean if r["model"] == m} for m in ASR_MODELS[language]}
    default = ASR_DEFAULT[language]
    for other in ASR_MODELS[language]:
        if other == default or not per_model.get(other) or not per_model.get(default):
            continue
        ids = sorted(set(per_model[default]) & set(per_model[other]))
        a = [per_model[default][i] for i in ids]
        b = [per_model[other][i] for i in ids]
        out[other] = C.paired_bootstrap(len(ids), lambda idx: wer_of(a, idx) - wer_of(b, idx))
        out[other]["clips"] = len(ids)
    return out


# ------------------------------------------------------------------------------------------------ MT
def mt_table(mt_rows):
    table = {}
    for (dataset, direction, model, form), rows in by_key(mt_rows, "dataset_id", "direction", "model",
                                                          "source_form").items():
        stats = np.array([chrf_stats(r) for r in rows])
        table[(dataset, direction, model, form)] = {
            "n": len(rows), "chrf_corpus": chrf_corpus(stats), "chrf_sentence_mean": statistics.mean(r["chrf"] for r in rows),
            "comet_mean": statistics.mean(r["comet"] for r in rows)}
    return table


def own_mt_ci(mt_rows, dataset, direction, model, form):
    """Bootstrap interval of one system's COMET mean and chrF++ corpus (resampling clips)."""
    rows = sorted((r for r in mt_rows if (r["dataset_id"], r["direction"], r["model"], r["source_form"])
                   == (dataset, direction, model, form)), key=lambda r: r["clip_id"])
    if not rows:
        return None
    comet = np.array([r["comet"] for r in rows])
    stats = np.array([chrf_stats(r) for r in rows])
    return {"comet": C.paired_bootstrap(len(rows), lambda idx: float(comet[idx].mean())),
            "chrf": C.paired_bootstrap(len(rows), lambda idx: chrf_corpus(stats[idx]))}


def paired_mt(mt_rows, dataset, direction, spec_a, spec_b, metric):
    """spec = (model, form). Returns bootstrap of metric(A) - metric(B) on the clips both have."""
    def pick(spec):
        return {r["clip_id"]: r for r in mt_rows if (r["dataset_id"], r["direction"], r["model"], r["source_form"])
                == (dataset, direction, spec[0], spec[1])}
    a_rows, b_rows = pick(spec_a), pick(spec_b)
    ids = sorted(set(a_rows) & set(b_rows))
    if not ids:
        return None
    a = [a_rows[i] for i in ids]
    b = [b_rows[i] for i in ids]
    if metric == "comet":
        av, bv = np.array([r["comet"] for r in a]), np.array([r["comet"] for r in b])
        result = C.paired_bootstrap(len(ids), lambda idx: float(av[idx].mean() - bv[idx].mean()))
    else:
        sa, sb = np.array([chrf_stats(r) for r in a]), np.array([chrf_stats(r) for r in b])
        result = C.paired_bootstrap(len(ids), lambda idx: chrf_corpus(sa[idx]) - chrf_corpus(sb[idx]))
    result["clips"] = len(ids)
    return result


# ------------------------------------------------------------------------------------------------ speed and memory (S-001)
def s001_speed():
    """Median RTF (10 s clip) and peak RSS per ASR model; median seconds per sentence and peak RSS per MT model.
    Source: S-001 files, set P4, 2 threads. Quoted, not re-measured."""
    out = {"asr": {}, "mt": {}}
    for r in C.read_jsonl(S001_ASR):
        if r.get("status") != "ok" or r.get("affinity_set") != SPEED_SET or r.get("num_threads") != SPEED_THREADS:
            continue
        entry = out["asr"].setdefault(r["model"], {})
        if r["kind"] == "decode" and r.get("audio_seconds") == SPEED_AUDIO_S:
            entry["rtf_median"] = r["rtf_stats"]["median"]
        if r["kind"] == "load":
            entry["rss_peak_mb"] = r.get("rss_peak_mb")
    for r in C.read_jsonl(S001_MT):
        if r.get("status") != "ok" or r.get("affinity_set") != SPEED_SET or r.get("num_threads") != SPEED_THREADS:
            continue
        out["mt"].setdefault(r["model"], {})[r["direction"]] = {
            "sentence_s_median": r["per_sentence_seconds_stats"]["median"], "rss_peak_mb": r["rss_peak_mb"]}
    return out


# ------------------------------------------------------------------------------------------------ rule 7.1 steps 3-5
def decide(stage, default, alternative, metric_name, diff, lower_is_better, speed_default, speed_alt, mem_default, mem_alt):
    """diff = default - alternative with its bootstrap. Returns (choice, step, reason)."""
    if diff is None:
        return None, None, "không đủ số liệu"
    if diff["excludes_zero"]:
        default_better = (diff["point"] < 0) if lower_is_better else (diff["point"] > 0)
        return (default if default_better else alternative), 3, \
            f"khoảng tin cậy của hiệu {metric_name} không chứa 0 ({num(diff['point'], 4)}), chọn bên tốt hơn"
    if speed_default is not None and speed_alt is not None and speed_default != speed_alt:
        faster = default if speed_default < speed_alt else alternative
        return faster, 4, (f"khoảng tin cậy chứa 0; chọn bên nhanh hơn theo S-001 (mặc định {num(speed_default, 4)} "
                           f"so với {num(speed_alt, 4)})")
    if mem_default is not None and mem_alt is not None:
        return (default if mem_default <= mem_alt else alternative), 5, \
            f"vẫn hòa; chọn bên dùng ít bộ nhớ hơn ({num(mem_default, 0)} MB so với {num(mem_alt, 0)} MB)"
    return None, None, "không đủ số liệu để áp bước 4-5"


# ------------------------------------------------------------------------------------------------ report
def build_report():
    asr_all = [r for r in C.read_jsonl(C.ASR_OUT) if r.get("kind") == "clip"]
    asr_rows = [r for r in asr_all if r["dataset_id"] != C.SILENCE_DATASET]
    silence = [r for r in asr_all if r["dataset_id"] == C.SILENCE_DATASET]
    mt_all = C.read_jsonl(C.MT_OUT)
    mt_rows = [r for r in mt_all if r.get("kind") == "clip"]
    assert all(r["split"] == C.SELECTION for r in asr_rows + mt_rows), "a non-selection row reached the analysis"
    run_log = C.read_jsonl(C.RUN_LOG)
    norm_check = json.loads(C.NORM_CHECK_OUT.read_text(encoding="utf-8")) if C.NORM_CHECK_OUT.exists() else None
    speed = s001_speed()
    table = asr_table(asr_rows)
    mt_t = mt_table(mt_rows)
    summary = {"asr_table": {f"{k[0]}|{k[1]}": v for k, v in table.items()},
               "mt_table": {"|".join(k): v for k, v in mt_t.items()}, "comparisons": {}}
    lines = []
    w = lines.append

    # --- header
    datasets_present = sorted({r["dataset_id"] for r in asr_rows})
    counts = by_key([r for r in asr_rows if r["model"] == ASR_DEFAULT["vi"] or r["model"] == ASR_DEFAULT["en"]],
                    "dataset_id", "language")
    w("# Báo cáo S-002 — chất lượng mô hình trên dữ liệu thật D-1a")
    w("")
    w("> **CẢNH BÁO — đọc trước khi dùng số.** (1) **Một người nói** (`spk01`), một micro laptop `Microphone Array (Realtek)` "
      "(44,1 kHz mono 16 bit), ngồi cách khoảng 30 cm, âm lượng thu Windows 85%, phòng yên tĩnh, đỉnh khi nói bình thường "
      "khoảng -15 đến -9 dBFS: kết luận chỉ đúng cho **một giọng, một micro laptop**. (2) **Chỉ phần `selection`**; phần "
      "`test` không được nạp (dùng một lần ở cuối dự án). (3) Các bộ thử khó (`ds-quiet`, `ds-loud`, `ds-fast`, `ds-slow`, "
      "`ds-disfluent`, `ds-mispron`) là **chịu lỗi**, báo riêng, không gộp vào điểm chọn; **ngọng/cà lăm là mô phỏng** do người nói "
      "cố ý. (4) Máy bận (P-000 chạy cùng lúc): `decode_seconds` trong `s002_asr.jsonl` chỉ để tham khảo, **không phải số đo tốc độ**; "
      "tốc độ và bộ nhớ trích từ S-001 (nguồn ghi ở từng bảng).")
    w("")
    w("## 1. Số đoạn nạp (Việc 1)")
    w("")
    w("| Bộ | vi (selection) | en (selection) | Ghi chú |")
    w("|---|---|---|---|")
    for d in list(C.QUALITY_DATASETS):
        n_vi = len(counts.get((d, "vi"), [])) if counts else 0
        n_en = len(counts.get((d, "en"), [])) if counts else 0
        w(f"| `{d}` | {n_vi if (d in datasets_present) else 'chưa có'} | {n_en if (d in datasets_present) else 'chưa có'} | "
          f"{DATASET_NOTES.get(d, 'bộ chính, dùng để chọn')} |")
    w(f"| `{C.SILENCE_DATASET}` | 3 đoạn 60 s (nhiễu, không có chữ) | — | chỉ mô tả (mục 6) |")
    w("")
    dropped_lines = []
    for log in run_log:
        if log.get("step") == "asr" and log.get("status") == "ok":
            dropped = sum(v.get("dropped_by_split", {}).get(C.FORBIDDEN_SPLIT, 0) for v in log["datasets"].values()
                          if isinstance(v, dict))
            dropped_lines.append((log["model"], dropped, log["test_clips_loaded"]))
    mt_summary = next((r for r in mt_all if r.get("kind") == "run_summary"), None)
    w("**Đoạn `test` bị bỏ và số đoạn `test` được nạp** (đếm từ nhật ký chạy `s002_run_log.jsonl` và dòng `run_summary` của `s002_mt.jsonl`):")
    w("")
    w("| Bước | Đoạn `test` bị bỏ ở bộ đọc manifest | Đoạn `test` được nạp |")
    w("|---|---|---|")
    for model, dropped, loaded in dropped_lines:
        w(f"| nhận dạng `{model}` | {dropped} | **{loaded}** |")
    if mt_summary:
        w(f"| dịch | {mt_summary['test_clips_dropped']} | **{mt_summary['test_clips_loaded']}** |")
    w("")
    w("`ds-terms` (dẫn xuất từ `ds-clean`) không đưa vào để khỏi đếm trùng đoạn; thuật ngữ cần chuỗi xử lý nên thuộc bench.")
    w("")

    # --- ASR main
    w("## 2. Nhận dạng — bộ chính `ds-clean` (60 đoạn mỗi tiếng)")
    w("")
    w("WER/CER gộp (tổng lỗi / tổng từ). Khoảng tin cậy 95%: bootstrap lấy mẫu lại đoạn (1000 vòng, seed cố định). "
      "Tiếng Việt: mỗi tiếng một đơn vị. Chuẩn hóa chữ: rule S3 của B-003.")
    w("")
    w("| Tiếng | Mô hình | Số đoạn | Số từ | WER [95%] | CER | Tốc độ S-001 (RTF 10 s, P4, 2 luồng) | RAM đỉnh S-001 (MB) |")
    w("|---|---|---|---|---|---|---|---|")
    own = {}
    for language in ("vi", "en"):
        for model in ASR_MODELS[language]:
            entry = table.get((C.MAIN_DATASET, model))
            if not entry:
                w(f"| {language} | `{model}` | chưa có | | | | | |")
                continue
            rows = [r for r in asr_rows if r["dataset_id"] == C.MAIN_DATASET and r["model"] == model]
            b = asr_own_ci(rows)
            own[model] = b
            sp = speed["asr"].get(model, {})
            w(f"| {language} | `{model}` | {entry['n']} | {entry['ref_words']} | {pct(entry['wer'])} [{pct(b['ci_low'])}; "
              f"{pct(b['ci_high'])}] | {pct(entry['cer'])} | {num(sp.get('rtf_median'), 4)} | {num(sp.get('rss_peak_mb'), 0)} |")
    w("")
    w("### So sánh cặp (mặc định − thay thế), `ds-clean`, bootstrap ghép cặp theo đoạn")
    w("")
    w("Hiệu WER âm = mặc định tốt hơn. Một người nói nên không phân tầng theo người nói.")
    w("")
    w("| Tiếng | Mặc định − thay thế | Số đoạn | Hiệu WER (điểm phần trăm) [95%] |")
    w("|---|---|---|---|")
    asr_cmp = {}
    for language in ("vi", "en"):
        asr_cmp[language] = asr_compare(asr_rows, language)
        for other, b in asr_cmp[language].items():
            w(f"| {language} | `{ASR_DEFAULT[language]}` − `{other}` | {b['clips']} | {ci_text(b, 100, 2)} |")
    summary["comparisons"]["asr"] = asr_cmp
    w("")

    # --- MT main
    w("## 3. Dịch — bộ chính `ds-clean`, nguồn là chữ đúng (cô lập lỗi nhận dạng)")
    w("")
    w("chrF++ corpus (`sacrebleu`, word_order 2) và COMET trung bình (`wmt22-comet-da`, CPU). Dạng nguồn (a) = chữ đúng nguyên dạng. "
      "Khoảng tin cậy 95% của từng mô hình: bootstrap lấy mẫu lại đoạn.")
    w("")
    w("| Chiều | Mô hình | Số đoạn | chrF++ corpus [95%] | COMET [95%] | Tốc độ S-001 (s/câu, P4, 2 luồng) | RAM đỉnh S-001 (MB) |")
    w("|---|---|---|---|---|---|---|")
    for direction in DIRECTIONS:
        for model in MT_MODELS:
            entry = mt_t.get((C.MAIN_DATASET, direction, model, "a"))
            if not entry:
                w(f"| {direction} | `{model}` | chưa có | | | | |")
                continue
            sp = speed["mt"].get(model, {}).get(direction, {})
            ci = own_mt_ci(mt_rows, C.MAIN_DATASET, direction, model, "a")
            w(f"| {direction} | `{model}` | {entry['n']} | {num(entry['chrf_corpus'])} [{num(ci['chrf']['ci_low'])}; "
              f"{num(ci['chrf']['ci_high'])}] | {num(entry['comet_mean'], 4)} [{num(ci['comet']['ci_low'], 4)}; "
              f"{num(ci['comet']['ci_high'], 4)}] | {num(sp.get('sentence_s_median'), 4)} | {num(sp.get('rss_peak_mb'), 0)} |")
    w("")
    w("### So sánh cặp envit5 (mặc định) − OPUS-MT, dạng (a)")
    w("")
    w("| Chiều | Chỉ số | Số đoạn | Hiệu [95%] |")
    w("|---|---|---|---|")
    mt_cmp = {}
    for direction in DIRECTIONS:
        for metric, scale, digits, unit in (("comet", 1, 4, ""), ("chrf", 1, 2, " điểm")):
            b = paired_mt(mt_rows, C.MAIN_DATASET, direction, ("envit5", "a"), ("opus_mt", "a"), metric)
            mt_cmp[f"{direction}|{metric}"] = b
            w(f"| {direction} | {'COMET' if metric == 'comet' else 'chrF++ corpus'} | {b['clips'] if b else '—'} | "
              f"{ci_text(b, scale, digits, unit) if b else '—'} |")
    summary["comparisons"]["mt"] = mt_cmp
    w("")

    # --- punctuation
    w("## 4. Dấu câu (tài liệu 02 mục 4.5) — envit5, `ds-clean`")
    w("")
    w("(a) chữ đúng có dấu câu; (b) chữ đúng bỏ dấu câu, viết thường rồi qua quy tắc R10 của engine (viết hoa chữ đầu, thêm `.`); "
      "(c) bỏ hết dấu câu, viết thường. Ngưỡng thêm mô hình dấu câu: kém từ 3 điểm chrF++ trở lên. **COMET tính với nguồn gốc** (`src` = chữ đúng).")
    w("")
    w("| Chiều | Dạng | Số đoạn | chrF++ corpus | COMET | Hiệu chrF++ so với (a) [95%] (a − dạng) | Kém ≥ 3 điểm? |")
    w("|---|---|---|---|---|---|---|")
    punct = {}
    for direction, forms in (("vi-en", ("a", "b", "c")), ("en-vi", ("a", "c"))):
        for form in forms:
            entry = mt_t.get((C.MAIN_DATASET, direction, "envit5", form))
            if not entry:
                w(f"| {direction} | ({form}) | chưa có | | | | |")
                continue
            if form == "a":
                w(f"| {direction} | (a) | {entry['n']} | {num(entry['chrf_corpus'])} | {num(entry['comet_mean'], 4)} | — | — |")
                continue
            b = paired_mt(mt_rows, C.MAIN_DATASET, direction, ("envit5", "a"), ("envit5", form), "chrf")
            punct[f"{direction}|{form}"] = b
            verdict = "có" if b["point"] >= PUNCTUATION_LOSS_POINTS else "không"
            w(f"| {direction} | ({form}) | {entry['n']} | {num(entry['chrf_corpus'])} | {num(entry['comet_mean'], 4)} | "
              f"{ci_text(b, 1, 2, ' điểm')} | {verdict} (điểm: {num(b['point'])}) |")
    summary["comparisons"]["punctuation"] = punct
    w("")

    # --- hard sets
    w("## 5. Bộ thử khó — chịu lỗi (chỉ mô tả, không so sánh thống kê; 24 đoạn selection mỗi bộ, 12 mỗi tiếng)")
    w("")
    w("### 5.1 Nhận dạng: WER gộp / CER gộp")
    w("")
    models_all = ASR_MODELS["vi"] + ASR_MODELS["en"]
    w("| Bộ | " + " | ".join(f"`{m}`" for m in models_all) + " |")
    w("|---|" + "---|" * len(models_all))
    for dataset in (C.MAIN_DATASET,) + C.HARD_DATASETS:
        cells = []
        for m in models_all:
            e = table.get((dataset, m))
            cells.append("chưa có" if not e else f"{pct(e['wer'])} / {pct(e['cer'])} (n={e['n']})")
        w(f"| `{dataset}` | " + " | ".join(cells) + " |")
    w("")
    w("### 5.2 `ds-disfluent`: hai cách tính (từ đệm chỉ bỏ khỏi bản nhận dạng, đáp án giữ nguyên)")
    w("")
    w(f"Từ đệm tiếng Việt: {', '.join(C.FILLERS['vi'])}. Tiếng Anh: {', '.join(C.FILLERS['en'])}. Chỉ áp cho bộ này.")
    w("")
    w("| Mô hình | WER / CER như mọi bộ | WER / CER sau khi bỏ từ đệm khỏi bản nhận dạng |")
    w("|---|---|---|")
    for m in models_all:
        e = table.get((C.DISFLUENT_DATASET, m))
        if e:
            w(f"| `{m}` | {pct(e['wer'])} / {pct(e['cer'])} | {pct(e['wer_no_fillers'])} / {pct(e['cer_no_fillers'])} |")
    w("")
    w("### 5.3 Dịch trên chữ đúng của bộ thử khó: COMET / chrF++ corpus, dạng (a)")
    w("")
    groups = {}
    for dataset in C.HARD_DATASETS:
        key = frozenset((r["clip_id"], r["reference_text"], r["direction"]) for r in mt_rows
                        if r["dataset_id"] == dataset and r["source_form"] == "a" and r["model"] == "envit5")
        groups.setdefault(key, []).append(dataset)
    w("Bộ thử khó dùng chữ đúng làm nguồn dịch, nên chỉ khác nhau về NỘI DUNG câu, không về âm thanh. Các nhóm bộ dưới đây dùng "
      "cùng một tập câu nên kết quả dịch giống hệt (ảnh hưởng của âm thanh khó lên dịch cần chuỗi xử lý đầy đủ, việc của bench):")
    w("")
    w("| Nhóm bộ (cùng tập câu) | Chiều | " + " | ".join(f"`{m}`" for m in MT_MODELS) + " |")
    w("|---|---|" + "---|" * len(MT_MODELS))
    for datasets_in_group in [[C.MAIN_DATASET]] + list(groups.values()):
        label = ", ".join(f"`{d}`" for d in datasets_in_group)
        first = datasets_in_group[0]
        for direction in DIRECTIONS:
            cells = []
            for model in MT_MODELS:
                e = mt_t.get((first, direction, model, "a"))
                cells.append("chưa có" if not e else f"{num(e['comet_mean'], 4)} / {num(e['chrf_corpus'])} (n={e['n']})")
            w(f"| {label} | {direction} | " + " | ".join(cells) + " |")
    w("")
    clean_ids = {r["clip_id"] for r in mt_rows if r["dataset_id"] == C.MAIN_DATASET}
    hard_ids = {r["clip_id"] for r in mt_rows if r["dataset_id"] in C.HARD_DATASETS}
    w(f"Số mã đoạn của các bộ thử khó nằm trong `ds-clean`: {len(hard_ids & clean_ids)}/{len(hard_ids)}. "
      "Nhờ vậy bảng 5.1 so sánh được cùng một tập câu giữa các điều kiện thu.")
    w("")

    # --- silence
    w("## 6. `ds-silence` — nhiễu 60 s, mô tả (lý tưởng: 0 từ)")
    w("")
    w("| Mô hình | Đoạn | Số từ sinh ra | Vài chữ đầu (đã chuẩn hóa) | Số cửa sổ Whisper |")
    w("|---|---|---|---|---|")
    for r in sorted(silence, key=lambda r: (r["model"], r["clip_id"])):
        w(f"| `{r['model']}` | `{r['clip_id']}` | {r['hyp_words']} | {r['hyp_head'] or '(rỗng)'} | {r.get('whisper_windows') or 1} |")
    if not silence:
        w("| (chưa có dữ liệu) | | | | |")
    w("")

    # --- punctuation of fillers / norm check
    w("## 7. Đối chiếu chuẩn hóa với bench (bắt buộc)")
    w("")
    if norm_check:
        w(f"Hàm chuẩn hóa của bench chạy trong tiến trình con `bench\\.venv`; so với `s002_common.normalize_text` trên "
          f"{norm_check['references_checked']} câu tham chiếu `selection` của `ds-clean`, {norm_check['hypotheses_checked']} "
          f"giả thuyết nhận dạng và {norm_check['edge_cases_checked']} ca biên: **{norm_check['differing']} văn bản khác nhau** "
          f"(phải là 0). Nguồn: `s002_norm_check.json`.")
    else:
        w("**Chưa chạy** `s002_check_norm.py`.")
    w("")

    # --- decisions
    w("## 8. Đề xuất theo quy tắc 7.1, bước 3-5")
    w("")
    w("Bước 1 (giấy phép) và bước 2 (ngưỡng tài nguyên/độ trễ của mức máy) **để Orchestrator và chủ dự án**. Đề xuất dưới đây chỉ là bước 3-5, "
      "một giọng, một micro; tốc độ và bộ nhớ trích từ S-001 (P4, 2 luồng), chưa kiểm bằng S-002.")
    w("")
    w("| Khâu | Mặc định | Thay thế | Đề xuất | Bước | Lý do |")
    w("|---|---|---|---|---|---|")
    decisions = []
    for language in ("vi", "en"):
        default = ASR_DEFAULT[language]
        for other, b in asr_cmp[language].items():
            sd, so = speed["asr"].get(default, {}), speed["asr"].get(other, {})
            choice, step, reason = decide("asr", default, other, "WER", b, True, sd.get("rtf_median"), so.get("rtf_median"),
                                          sd.get("rss_peak_mb"), so.get("rss_peak_mb"))
            decisions.append({"stage": f"asr-{language}", "default": default, "alternative": other, "choice": choice,
                              "step": step, "reason": reason})
            w(f"| Nhận dạng {language} | `{default}` | `{other}` | `{choice}` | {step} | {reason} |")
    for direction in DIRECTIONS:
        b = mt_cmp.get(f"{direction}|comet")
        sd = speed["mt"].get("envit5", {}).get(direction, {})
        so = speed["mt"].get("opus_mt", {}).get(direction, {})
        choice, step, reason = decide("mt", "envit5", "opus_mt", "COMET", b, False, sd.get("sentence_s_median"),
                                      so.get("sentence_s_median"), sd.get("rss_peak_mb"), so.get("rss_peak_mb"))
        decisions.append({"stage": f"mt-{direction}", "default": "envit5", "alternative": "opus_mt", "choice": choice,
                          "step": step, "reason": reason})
        w(f"| Dịch {direction} | `envit5` | `opus_mt` | `{choice}` | {step} | {reason} |")
    summary["decisions"] = decisions
    w("")
    for key, label in (("vi-en|b", "vi→en dạng (b), nguồn qua quy tắc R10 của engine"), ("vi-en|c", "vi→en dạng (c), không dấu câu"),
                       ("en-vi|c", "en→vi dạng (c), không dấu câu")):
        b = punct.get(key)
        if b:
            below = b["ci_high"] < PUNCTUATION_LOSS_POINTS
            w(f"- Dấu câu, {label}: mất {num(b['point'])} điểm chrF++ [{num(b['ci_low'])}; {num(b['ci_high'])}]; "
              f"{'cả khoảng dưới ngưỡng 3 điểm' if below else 'khoảng chạm hoặc vượt ngưỡng 3 điểm'}.")
    w("- Cách đọc: Zipformer-vi không sinh dấu câu nên nguồn vi→en thực tế giống dạng (b)/(c); các mô hình tiếng Anh trong S-002 "
      "(Parakeet, Moonshine) có sinh dấu câu trong bản nhận dạng (xem `s002_asr.jsonl`). Quyết định thêm mô hình dấu câu là việc của Orchestrator.")
    w("")
    w("## 9. Giới hạn")
    w("")
    w("- Một người nói, một micro, một phòng; phần chọn lựa (`selection`) 60 đoạn mỗi tiếng ở bộ chính: khoảng tin cậy rộng.")
    w("- WER của mô hình có dấu câu/hoa thường (Parakeet) được chuẩn hóa trước khi chấm; số được đọc thành chữ theo rule S3.")
    w("- COMET chạy bằng venv COMET riêng của bench (`unbabel-comet` cần numpy 1.26, xung đột với venv khảo sát); "
      "dùng `bench\\comet\\score_comet.py` làm tiến trình con, không sửa bench.")
    w("- WER tiếng Anh cao hơn tiếng Việt ở mô hình mặc định (Parakeet 14,2% so với Zipformer-vi 3,5%); nguyên nhân (giọng, micro, chuẩn hóa) chưa tách được. "
      "Trong `s002_asr.jsonl` có ca mô hình mở rộng dạng rút gọn (\"I'll\" → \"I will\") và bị tính là lỗi vì chuẩn hóa không mở rộng dạng rút gọn; "
      "chưa phân loại từng lỗi nên không tách được phần này.")
    w("- `phowhisper_small_ct2` sinh 36-39 từ trên mỗi đoạn nhiễu 60 s (mục 6); S-002 giải mã cả đoạn không qua VAD, nên đây là hành vi của mô hình "
      "trên đoạn dài không có lời, chưa nói được gì về chuỗi xử lý có VAD của engine.")
    w("- Ngọng/cà lăm (`ds-mispron`, `ds-disfluent`) là mô phỏng.")
    w("")
    return "\n".join(lines) + "\n", summary


def main():
    report, summary = build_report()
    C.REPORT_OUT.write_text(report, encoding="utf-8")
    C.SUMMARY_OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")
    print("wrote", C.REPORT_OUT, C.SUMMARY_OUT)


if __name__ == "__main__":
    main()
