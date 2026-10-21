"""S-001 Viec 4: ASR speed. Parent loops configs, each config runs in its own child process.

  python bench_asr.py all [model ...]            # parent: all configs, appends to s001_asr_speed.jsonl
  python bench_asr.py child MODEL SET THREADS    # one config (prints JSON rows on stdout)

Audio = vendor test_wavs only (looped with 0.3 s true silence); NOT for quality conclusions.
Child must never import torch (flag `torch_imported` is recorded in every row).
"""
import gc
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import survey_common as C  # noqa: E402

OUT = C.RESULTS / "s001_asr_speed.jsonl"
M = C.MODELS
ZV = M / "zipformer_vi_int8_2025_04_20" / "sherpa-onnx-zipformer-vi-int8-2025-04-20"
PK = M / "parakeet_tdt_0.6b_v2_int8" / "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
MT = M / "moonshine_tiny_en_int8" / "sherpa-onnx-moonshine-tiny-en-int8"
MB = M / "moonshine_base_en_int8" / "sherpa-onnx-moonshine-base-en-int8"
PW = M / "phowhisper_small_ct2_int8"
MODELS = {
    "zipformer_vi": {"kind": "sherpa_transducer", "dir": ZV, "lang": "vi", "incremental": True,
                     "files": ["encoder-epoch-12-avg-8.int8.onnx", "decoder-epoch-12-avg-8.onnx",
                               "joiner-epoch-12-avg-8.int8.onnx", "tokens.txt"], "model_type": "transducer"},
    "parakeet_tdt_0.6b_v2": {"kind": "sherpa_transducer", "dir": PK, "lang": "en", "incremental": True,
                             "files": ["encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"],
                             "model_type": "nemo_transducer"},
    "moonshine_tiny_en": {"kind": "sherpa_moonshine", "dir": MT, "lang": "en", "incremental": False},
    "moonshine_base_en": {"kind": "sherpa_moonshine", "dir": MB, "lang": "en", "incremental": False},
    "phowhisper_small_ct2": {"kind": "ct2_whisper", "dir": PW, "lang": "vi", "incremental": False,
                             "wav_dir": ZV},
}
BIG = {"parakeet_tdt_0.6b_v2", "phowhisper_small_ct2"}
THREADS = [1, 2, 3, 4]
SETS = ["E4", "P4", "full"]
DURATIONS = [10, 30]
INC_WINDOWS = [1, 2, 4, 6, 8]
RUNS, WARMUP = 10, 1


def build(spec, threads):
    import sherpa_onnx as so
    d = spec["dir"]
    if spec["kind"] == "sherpa_transducer":
        f = [str(d / n) for n in spec["files"]]
        return so.OfflineRecognizer.from_transducer(f[0], f[1], f[2], f[3], num_threads=threads,
                                                    sample_rate=16000, feature_dim=80,
                                                    decoding_method="greedy_search",
                                                    model_type=spec["model_type"])
    if spec["kind"] == "sherpa_moonshine":
        return so.OfflineRecognizer.from_moonshine(
            str(d / "preprocess.onnx"), str(d / "encode.int8.onnx"), str(d / "uncached_decode.int8.onnx"),
            str(d / "cached_decode.int8.onnx"), str(d / "tokens.txt"), num_threads=threads)
    if spec["kind"] == "ct2_whisper":
        import ctranslate2
        from tokenizers import Tokenizer
        model = ctranslate2.models.Whisper(str(d), device="cpu", compute_type="int8",
                                           intra_threads=threads, inter_threads=1)
        return model, Tokenizer.from_file(str(d / "tokenizer.json"))
    raise ValueError(spec["kind"])


def decode_fn(spec, rec):
    """Return f(samples) -> (seconds, text_chars, extra dict)."""
    if spec["kind"] == "ct2_whisper":
        import ctranslate2
        from whisper_logmel import log_mel
        model, tok = rec
        prompt = [tok.token_to_id(t) for t in ("<|startoftranscript|>", "<|vi|>", "<|transcribe|>", "<|notimestamps|>")]

        def f(x):
            t0 = time.perf_counter()
            feats = log_mel(x)
            t1 = time.perf_counter()
            res = model.generate(ctranslate2.StorageView.from_array(feats), [prompt], beam_size=1, max_length=224)
            t2 = time.perf_counter()
            text = tok.decode(res[0].sequences_ids[0])
            return t2 - t0, len(text), {"feature_seconds": round(t1 - t0, 4), "generate_seconds": round(t2 - t1, 4)}
        return f

    def g(x):
        t0 = time.perf_counter()
        s = rec.create_stream()
        s.accept_waveform(C.SR, x)
        rec.decode_stream(s)
        dt = time.perf_counter() - t0
        return dt, len(s.result.text), {}
    return g


def child(model, set_name, threads):
    spec = MODELS[model]
    cpus = C.apply_affinity(set_name)
    baseline, noisy = C.baseline_cpu()
    base = C.common_fields(set_name, cpus, threads, baseline, noisy)
    base.update(model=model, audio_source="vendor_test_wavs", language=spec["lang"],
                cooldown_seconds=C.COOLDOWN_BIG_S if model in BIG else C.COOLDOWN_S)
    rows = []
    t0 = time.perf_counter()
    try:
        rec = build(spec, threads)
    except Exception as e:  # noqa: BLE001
        return [{**base, "kind": "load", "status": "load_failed", "error": repr(e)[:500]}]
    cold = time.perf_counter() - t0
    rss_after_load = C.rss_mb()
    wav_dir = spec.get("wav_dir", spec["dir"])
    wavs = C.load_wavs([p for p in sorted((wav_dir / "test_wavs").glob("*.wav")) if "8k" not in p.name])
    f = decode_fn(spec, rec)
    nchar = 0
    for dur in DURATIONS:
        clip, loops = C.build_clip(wavs, dur)
        for _ in range(WARMUP):
            f(clip)
        secs, extras = [], []
        for _ in range(RUNS):
            dt, nchar, ex = f(clip)
            secs.append(dt)
            extras.append(ex)
        rows.append({**base, "kind": "decode", "status": "ok", "audio_seconds": dur, "audio_loop_count": loops,
                     "n_wavs_in_pack": len(wavs), "warmup_runs": WARMUP, "runs": RUNS,
                     "decode_seconds": [round(x, 4) for x in secs],
                     "rtf": [round(x / dur, 4) for x in secs], "rtf_stats": C.stats([x / dur for x in secs]),
                     "decode_seconds_stats": C.stats(secs), "text_chars_last": nchar,
                     "extras": extras if extras and extras[0] else None})
    if spec["incremental"]:
        clip10, _ = C.build_clip(wavs, 10)
        for w in INC_WINDOWS:
            x = clip10[: w * C.SR]
            for _ in range(WARMUP):
                f(x)
            secs = [f(x)[0] for _ in range(RUNS)]
            rows.append({**base, "kind": "incremental", "status": "ok", "audio_seconds": w,
                         "warmup_runs": WARMUP, "runs": RUNS, "decode_seconds": [round(v, 4) for v in secs],
                         "rtf": [round(v / w, 4) for v in secs], "rtf_stats": C.stats([v / w for v in secs]),
                         "decode_seconds_stats": C.stats(secs)})
    peak = C.peak_rss_mb()  # taken before the warm reload below
    del f, rec
    gc.collect()
    t1 = time.perf_counter()
    rec2 = build(spec, threads)
    warm = time.perf_counter() - t1
    del rec2
    rows.append({**base, "kind": "load", "status": "ok", "load_cold_seconds": round(cold, 3),
                 "load_warm_seconds": round(warm, 3),
                 "load_cold_definition": "first load in a fresh process; OS file cache NOT dropped (needs admin)",
                 "rss_after_load_mb": rss_after_load, "rss_peak_mb": peak,
                 "av_present": bool(C.av_processes()), "av_processes": C.av_processes()})
    return rows


def parent(only):
    prev_big = None
    for model in MODELS:
        if only and model not in only:
            continue
        for set_name in SETS:
            for th in THREADS:
                if prev_big is not None:
                    time.sleep(C.COOLDOWN_BIG_S if prev_big else C.COOLDOWN_S)
                prev_big = model in BIG
                rows = C.run_child([__file__, "child", model, set_name, str(th)])
                C.append_jsonl(OUT, rows)
                print(model, set_name, th, [r["kind"] + ":" + r["status"] for r in rows], flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "child":
        print(json.dumps(child(sys.argv[2], sys.argv[3], int(sys.argv[4])), ensure_ascii=False))
    else:
        parent(set(sys.argv[2:]))
