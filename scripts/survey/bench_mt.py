"""S-001 Viec 5: MT speed (envit5 vs OPUS-MT, CT2 int8, greedy). One child process per config.

  python bench_mt.py all [model ...]
  python bench_mt.py child MODEL DIRECTION SET THREADS     (DIRECTION: vi-en | en-vi)

Sentences are agent-written (sentences.py), speed only. No torch in the measuring process.
"""
import gc
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import survey_common as C  # noqa: E402
from sentences import EN, TEXT_SOURCE, VI  # noqa: E402

OUT = C.RESULTS / "s001_mt_speed.jsonl"
M = C.MODELS
MODELS = ["envit5", "opus_mt"]
DIRECTIONS = ["vi-en", "en-vi"]
SETS = ["E4", "P4", "full"]
THREADS = [1, 2]
RUNS, WARMUP = 10, 1


def paths(model, direction):
    if model == "envit5":
        return {"ct2": M / "envit5_ct2_int8", "spm_src": M / "envit5_ct2_int8" / "spiece.model",
                "spm_tgt": M / "envit5_ct2_int8" / "spiece.model"}
    tag = direction.replace("-", "_")
    return {"ct2": M / f"opus_mt_{tag}_ct2_int8", "spm_src": M / f"opus_mt_{tag}_hf" / "source.spm",
            "spm_tgt": M / f"opus_mt_{tag}_hf" / "target.spm"}


class Engine:
    def __init__(self, model, direction, threads):
        import ctranslate2
        import sentencepiece as spm
        p = paths(model, direction)
        self.model, self.direction = model, direction
        self.tr = ctranslate2.Translator(str(p["ct2"]), device="cpu", compute_type="int8",
                                         intra_threads=threads, inter_threads=1)
        self.sp_src = spm.SentencePieceProcessor(model_file=str(p["spm_src"]))
        self.sp_tgt = spm.SentencePieceProcessor(model_file=str(p["spm_tgt"]))

    def translate(self, text):
        src_lang = self.direction.split("-")[0]
        if self.model == "envit5":
            text = f"{src_lang}: {text}"
        toks = self.sp_src.encode(text, out_type=str) + ["</s>"]
        res = self.tr.translate_batch([toks], beam_size=1, max_decoding_length=256)
        hyp = res[0].hypotheses[0]
        out = self.sp_tgt.decode_pieces(hyp)
        if self.model == "envit5":
            for pre in ("en: ", "vi: "):
                if out.startswith(pre):
                    out = out[len(pre):]
        return out, len(hyp)


def child(model, direction, set_name, threads):
    cpus = C.apply_affinity(set_name)
    baseline, noisy = C.baseline_cpu()
    base = C.common_fields(set_name, cpus, threads, baseline, noisy)
    base.update(model=model, direction=direction, text_source=TEXT_SOURCE, decoding="greedy beam_size=1",
                cooldown_seconds=C.COOLDOWN_S)
    sents = VI if direction.startswith("vi") else EN
    t0 = time.perf_counter()
    try:
        eng = Engine(model, direction, threads)
        eng.translate(sents[0])  # first call included in cold load (lazy init)
    except Exception as e:  # noqa: BLE001
        return {**base, "status": "load_failed", "error": repr(e)[:500]}
    cold = time.perf_counter() - t0
    rss_load = C.rss_mb()
    per_sentence, pass_totals, out_tokens, empties, errors = [], [], [], 0, 0
    sample = None
    for rep in range(WARMUP + RUNS):
        tot0 = time.perf_counter()
        times = []
        for s in sents:
            t = time.perf_counter()
            try:
                out, ntok = eng.translate(s)
            except Exception:  # noqa: BLE001
                errors += 1 if rep >= WARMUP else 0
                continue
            dt = time.perf_counter() - t
            if rep >= WARMUP:
                times.append(dt)
                out_tokens.append(ntok)
                if not out.strip():
                    empties += 1
            sample = sample or out
        if rep >= WARMUP:
            per_sentence.extend(times)
            pass_totals.append(time.perf_counter() - tot0)
    peak = C.peak_rss_mb()
    del eng
    gc.collect()
    t1 = time.perf_counter()
    eng2 = Engine(model, direction, threads)
    eng2.translate(sents[0])
    warm = time.perf_counter() - t1
    del eng2
    return {**base, "status": "ok", "sentences": len(sents), "warmup_passes": WARMUP, "passes": RUNS,
            "per_sentence_seconds_stats": C.stats(per_sentence),
            "pass_total_seconds": [round(x, 4) for x in pass_totals],
            "pass_total_stats": C.stats(pass_totals),
            "per_sentence_seconds": [round(x, 4) for x in per_sentence],
            "out_tokens_median": sorted(out_tokens)[len(out_tokens) // 2] if out_tokens else None,
            "out_tokens_total": sum(out_tokens), "empty_outputs": empties, "errors": errors,
            "load_cold_seconds": round(cold, 3), "load_warm_seconds": round(warm, 3),
            "load_cold_definition": "first load in a fresh process incl. first translate; OS file cache NOT dropped",
            "rss_after_load_mb": rss_load, "rss_peak_mb": peak,
            "av_present": bool(C.av_processes()), "av_processes": C.av_processes(),
            "first_output_sample_len_chars": len(sample or "")}


def done_keys():
    keys = set()
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("status") == "ok":
                keys.add((r["model"], r["direction"], r["affinity_set"], r["num_threads"]))
    return keys


def parent(only):
    done = done_keys()  # resume: configs already recorded with status ok are skipped
    first = True
    for model in MODELS:
        if only and model not in only:
            continue
        for d in DIRECTIONS:
            for s in SETS:
                for th in THREADS:
                    if (model, d, s, th) in done:
                        print("skip (already recorded)", model, d, s, th, flush=True)
                        continue
                    if not first:
                        time.sleep(C.COOLDOWN_S)
                    first = False
                    row = C.run_child([__file__, "child", model, d, s, str(th)])
                    C.append_jsonl(OUT, [row])
                    print(model, d, s, th, row["status"], flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "child":
        print(json.dumps(child(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])), ensure_ascii=False))
    else:
        parent(set(sys.argv[2:]))
