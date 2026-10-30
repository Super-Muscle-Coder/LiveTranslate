"""S-002 Viec 2: ASR quality on D-1a `selection` clips. One child process per model (as in S-001).

  python s002_asr.py all [model ...]     # parent: one child per model, resumable (skips rows already recorded)
  python s002_asr.py child MODEL         # one model; appends rows to results/survey/s002_asr.jsonl

Whole clip decoded once (final-sentence mode, no partial text), greedy, num_threads=2, no core limit.
`test` clips are never loaded (s002_common.load_clips). ds-silence clips are described, not scored.
"""
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

sys.path.insert(0, str(Path(__file__).parent))
import s002_common as C  # noqa: E402

M = C.MODELS_DIR
ZV = M / "zipformer_vi_int8_2025_04_20" / "sherpa-onnx-zipformer-vi-int8-2025-04-20"
PK = M / "parakeet_tdt_0.6b_v2_int8" / "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
MT = M / "moonshine_tiny_en_int8" / "sherpa-onnx-moonshine-tiny-en-int8"
MB = M / "moonshine_base_en_int8" / "sherpa-onnx-moonshine-base-en-int8"
PW = M / "phowhisper_small_ct2_int8"
MODELS = {
    "zipformer_vi": {"kind": "sherpa_transducer", "dir": ZV, "language": "vi",
                     "files": ["encoder-epoch-12-avg-8.int8.onnx", "decoder-epoch-12-avg-8.onnx",
                               "joiner-epoch-12-avg-8.int8.onnx", "tokens.txt"]},
    "parakeet_tdt_0.6b_v2": {"kind": "sherpa_transducer", "dir": PK, "language": "en",
                             "files": ["encoder.int8.onnx", "decoder.int8.onnx", "joiner.int8.onnx", "tokens.txt"]},
    "moonshine_tiny_en": {"kind": "sherpa_moonshine", "dir": MT, "language": "en"},
    "moonshine_base_en": {"kind": "sherpa_moonshine", "dir": MB, "language": "en"},
    "phowhisper_small_ct2": {"kind": "ct2_whisper", "dir": PW, "language": "vi"},
}
SPECIAL_TOKENS = ("<|startoftranscript|>", "<|vi|>", "<|transcribe|>", "<|notimestamps|>")
LIB_PACKAGES = {"sherpa_transducer": "sherpa-onnx", "sherpa_moonshine": "sherpa-onnx", "ct2_whisper": "ctranslate2"}


def build(spec):
    d = spec["dir"]
    if spec["kind"] == "sherpa_transducer":
        import sherpa_onnx as so
        f = [str(d / n) for n in spec["files"]]
        # model_type="" : the library default 'transducer' aborts the process for Parakeet (lesson of E-004)
        return so.OfflineRecognizer.from_transducer(f[0], f[1], f[2], f[3], num_threads=C.ASR_THREADS,
                                                    sample_rate=C.SAMPLE_RATE, feature_dim=80,
                                                    decoding_method="greedy_search", model_type="")
    if spec["kind"] == "sherpa_moonshine":
        import sherpa_onnx as so
        return so.OfflineRecognizer.from_moonshine(
            str(d / "preprocess.onnx"), str(d / "encode.int8.onnx"), str(d / "uncached_decode.int8.onnx"),
            str(d / "cached_decode.int8.onnx"), str(d / "tokens.txt"), num_threads=C.ASR_THREADS)
    if spec["kind"] == "ct2_whisper":
        import ctranslate2
        from tokenizers import Tokenizer
        model = ctranslate2.models.Whisper(str(d), device="cpu", compute_type="int8",
                                           intra_threads=C.ASR_THREADS, inter_threads=1)
        return model, Tokenizer.from_file(str(d / "tokenizer.json"))
    raise ValueError(spec["kind"])


def decode_function(spec, recognizer):
    """Return f(samples_16k) -> (text, windows_used)."""
    if spec["kind"] == "ct2_whisper":
        import ctranslate2
        from whisper_logmel import log_mel
        model, tok = recognizer
        prompt = [tok.token_to_id(t) for t in SPECIAL_TOKENS]
        window = C.WHISPER_WINDOW_S * C.SAMPLE_RATE

        def whisper(x):
            pieces = []
            starts = list(range(0, max(len(x), 1), window))
            for start in starts:
                feats = log_mel(x[start:start + window])
                res = model.generate(ctranslate2.StorageView.from_array(feats), [prompt], beam_size=C.BEAM_SIZE,
                                     max_length=C.WHISPER_MAX_LENGTH)
                pieces.append(tok.decode(res[0].sequences_ids[0]).strip())
            return " ".join(p for p in pieces if p), len(starts)
        return whisper

    def sherpa(x):
        stream = recognizer.create_stream()
        stream.accept_waveform(C.SAMPLE_RATE, x)
        recognizer.decode_stream(stream)
        return stream.result.text, 1
    return sherpa


def read_audio(clip):
    """Read the clip, mono float32, 16 kHz in memory (nothing written to disk)."""
    if clip.split == C.FORBIDDEN_SPLIT:
        raise C.TestSplitRefused(clip.clip_id)
    data, rate = sf.read(clip.audio_path, dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    if rate != C.SAMPLE_RATE:
        data = soxr.resample(data, rate, C.SAMPLE_RATE, quality="HQ")
    return np.ascontiguousarray(data, dtype=np.float32), rate


def done_keys():
    return {(r["dataset_id"], r["clip_id"], r["model"]) for r in C.read_jsonl(C.ASR_OUT) if r.get("kind") == "clip"}


def child(model):
    spec = MODELS[model]
    language = spec["language"]
    t0 = time.perf_counter()
    try:
        recognizer = build(spec)
    except Exception as error:  # noqa: BLE001
        C.append_jsonl(C.RUN_LOG, [{"session": C.SESSION, "step": "asr", "model": model, "status": "load_failed",
                                    "error": repr(error)[:500], "recorded_at": C.now_iso()}])
        print("load_failed", model, repr(error)[:200], flush=True)
        return 3
    load_seconds = time.perf_counter() - t0
    decode = decode_function(spec, recognizer)
    done = done_keys()
    lib = C.lib_version(LIB_PACKAGES[spec["kind"]])
    audio_loaded = {"test": 0}
    summary = {}
    for dataset in C.QUALITY_DATASETS + (C.SILENCE_DATASET,):
        splits = (C.SPLIT_NONE,) if dataset == C.SILENCE_DATASET else (C.SELECTION,)
        try:
            clips, dropped = C.load_clips(dataset, splits)
        except FileNotFoundError:
            summary[dataset] = {"status": "not_available"}
            print("dataset not available:", dataset, flush=True)
            continue
        if dataset != C.SILENCE_DATASET:
            clips = [c for c in clips if c.language == language]
        summary[dataset] = {"selection_clips_for_model": len(clips), "dropped_by_split": dropped}
        for clip in clips:
            if (dataset, clip.clip_id, model) in done:
                continue
            samples, source_rate = read_audio(clip)
            audio_loaded["test"] += int(clip.split == C.FORBIDDEN_SPLIT)
            started = time.perf_counter()
            text, windows = decode(samples)
            seconds = time.perf_counter() - started
            row = {"session": C.SESSION, "kind": "clip", "dataset_id": dataset, "clip_id": clip.clip_id,
                   "speaker_id": clip.speaker_id, "language": language, "clip_language": clip.language,
                   "split": clip.split, "model": model, "hypothesis": text, "decode_seconds": round(seconds, 4),
                   "audio_seconds": round(len(samples) / C.SAMPLE_RATE, 3), "source_sample_rate": source_rate,
                   "whisper_windows": windows if spec["kind"] == "ct2_whisper" else None,
                   "num_threads": C.ASR_THREADS, "core_limit_simulated": False,
                   "library": LIB_PACKAGES[spec["kind"]], "library_version": lib,
                   "machine_note": C.MACHINE_BUSY_NOTE, "recorded_at": C.now_iso()}
            if dataset == C.SILENCE_DATASET:
                normalized = C.normalize_text(text, language)
                words = normalized.split()
                row.update(reference=None, hyp_words=len(words), hyp_head=" ".join(words[:C.SILENCE_HEAD_WORDS]))
            else:
                ref = C.normalize_text(clip.reference_text, language)
                hyp = C.normalize_text(text, language)
                row.update(reference=clip.reference_text, **C.count_errors(ref, hyp))
                if dataset == C.DISFLUENT_DATASET:
                    hyp2 = C.remove_fillers(hyp, language)
                    counts2 = C.count_errors(ref, hyp2)
                    row.update(errors_no_fillers=counts2["errors"], char_errors_no_fillers=counts2["char_errors"],
                               hyp_words_removed=len(hyp.split()) - len(hyp2.split()))
            C.append_jsonl(C.ASR_OUT, [row])
    C.append_jsonl(C.RUN_LOG, [{"session": C.SESSION, "step": "asr", "model": model, "status": "ok",
                                "load_seconds": round(load_seconds, 3), "datasets": summary,
                                "test_clips_loaded": audio_loaded["test"], "recorded_at": C.now_iso()}])
    print("done", model, "test_clips_loaded =", audio_loaded["test"], flush=True)
    return 0


def parent(only):
    for model in MODELS:
        if only and model not in only:
            continue
        print("model", model, flush=True)
        result = subprocess.run([sys.executable, __file__, "child", model])
        print(model, "exit", result.returncode, flush=True)
        if result.returncode != 0 and model in ("zipformer_vi", "parakeet_tdt_0.6b_v2"):
            print("default model failed to run: stopping (plan: stop and report)", flush=True)
            return 3
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "child":
        sys.exit(child(sys.argv[2]))
    sys.exit(parent(set(sys.argv[2:]) - {"all"}))
