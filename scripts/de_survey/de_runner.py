# ===WCA-CHECKPOINT-START===
# workflow: de_survey
# clause: none
# component: de_runner
# last_updated_by: coding-agent-survey@2026-11-20#S-021
# last_updated_at: 2026-11-20T00:00:00+07:00
#
# EXPERIENCES:
#   - id: de_survey-EXP-001
#     content: >
#       Cách làm chép từ ru_survey (S-018), không import chéo; chỉ đọc lại s002_common (chuẩn hóa, đếm lỗi).
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       Test de_survey qua hết, 3 lần, 3 phép cắn đỏ.
#     how: >
#       scripts/survey/.venv/Scripts/python -m pytest scripts/de_survey/tests -q
#     result: >
#       6 passed x3; 3 phép cắn đỏ (20/11/2026)
#     recorded_at: 2026-11-20T00:00:00+07:00
#
# NOTES: []
# ===WCA-CHECKPOINT-END===
"""S-021 runner (B0-de German gate). Never imports torch in a measuring process (torch only in the converter child).

  python de_runner.py convert                 # HF -> CTranslate2 int8
  python de_runner.py asr D1|D2               # one process per ASR model: FLEURS de subset, 3 repeats
  python de_runner.py mt                      # FLORES-200 devtest: en<->de, vi<->de (direct and via en), punctuation probe
  python de_runner.py ram vi_en_de|de_ru_en <de_asr_key>   # one child loads a whole 3-lane case (G7)
  python de_runner.py size <scratch_dir>      # estimated zip sizes of the German packs (G9)
  python de_runner.py tables                  # markdown tables -> results/survey/s021_tables.md

Raw output: results/survey/s021_*.json (never overwritten). No verdicts here.
"""
import csv
import datetime
import json
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import psutil
import soundfile as sf
import soxr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import de_core as K  # noqa: E402

CFG = K.load_config()
RESULTS = K.ROOT / CFG["paths"]["results_dir"]
MODELS = Path(CFG["paths"]["models_dir"])
SR = CFG["audio"]["sample_rate_hz"]
EXIT_FAILED = 3
STORED_SUFFIXES = (".onnx", ".bin")      # same rule as bench build_pack (configs.toml stored_suffixes)


def now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat()


def refuse_overwrite(path: Path) -> None:
    if path.exists():
        raise SystemExit(f"{path} exists: never overwrite a raw result")


def peak_wset_bytes() -> int:
    info = psutil.Process().memory_info()
    return getattr(info, "peak_wset", info.rss)


def wait_for_quiet_machine() -> dict:
    limit, max_wait = CFG["asr"]["quiet_cpu_limit_pct"], CFG["asr"]["quiet_wait_max_s"]
    waited = 0
    while True:
        samples = [psutil.cpu_percent(interval=1) for _ in range(10)]
        mean = sum(samples) / len(samples)
        if mean <= limit or waited >= max_wait:
            return {"baseline_cpu_pct": round(mean, 2), "noisy_baseline": mean > limit, "waited_s": waited}
        time.sleep(10)
        waited += 20


def environment() -> dict:
    import ctranslate2
    import sherpa_onnx
    return {"python": sys.version.split()[0], "sherpa_onnx": sherpa_onnx.__version__,
            "ctranslate2": ctranslate2.__version__, "numpy": np.__version__, "psutil": psutil.__version__,
            "cpu": "i5-12450HX (8 cores / 12 threads, per CLAUDE.md)", "logical_cpus": psutil.cpu_count(),
            "ram_gb": round(psutil.virtual_memory().total / 2**30, 1), "device": "cpu", "core_limit_simulated": False}


def read_audio(path: Path) -> np.ndarray:
    data, rate = sf.read(str(path), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    if rate != SR:
        data = soxr.resample(data, rate, SR, quality="HQ")
    return np.ascontiguousarray(data, dtype=np.float32)


# ------------------------------------------------------------------------------------------------ data
def fleurs_items() -> list:
    """FLEURS de_de test: (utt_id, wav path, reference raw transcription); 300 ids, seed 20261120."""
    base = Path(CFG["data"]["fleurs_dir"])
    rows = {}
    with open(base / "data" / "de_de" / "test.tsv", encoding="utf-8", newline="") as handle:
        for row in csv.reader(handle, delimiter="\t"):
            rows[row[1]] = row[2]                          # file_name -> raw_transcription
    wavs = {p.name: p for p in (base / "audio_test").rglob("*.wav")}
    keys = [k for k in rows if k in wavs]
    chosen = K.select_ids(keys, CFG["selection"]["subset_size"], CFG["selection"]["seed"])
    return [(k, wavs[k], rows[k]) for k in chosen]


def flores_lines(code: str) -> list:
    base = Path(CFG["data"]["flores_dir"])
    path = next(base.rglob(f"{CFG['data']['flores_split']}/{code}.{CFG['data']['flores_split']}"))
    return path.read_text(encoding="utf-8").splitlines()


# ------------------------------------------------------------------------------------------------ ASR
def load_sherpa(directory: Path, files: dict, model_type: str):
    import sherpa_onnx as so
    found = {k: str(directory / v) for k, v in files.items()}
    kwargs = dict(num_threads=CFG["asr"]["threads"], sample_rate=SR, decoding_method=CFG["asr"]["decoding_method"])
    if model_type:
        kwargs["model_type"] = model_type
    return so.OfflineRecognizer.from_transducer(found["encoder"], found["decoder"], found["joiner"], found["tokens"], **kwargs)


def load_sherpa_online(directory: Path, files: dict):
    import sherpa_onnx as so
    found = {k: str(directory / v) for k, v in files.items()}
    return so.OnlineRecognizer.from_transducer(found["encoder"], found["decoder"], found["joiner"], found["tokens"],
                                               num_threads=CFG["asr"]["threads"], sample_rate=SR,
                                               decoding_method=CFG["asr"]["decoding_method"])


def build_recognizer(spec: dict):
    if spec.get("streaming"):
        return load_sherpa_online(MODELS / spec["dir"], spec["files"])
    return load_sherpa(MODELS / spec["dir"], spec["files"], spec["model_type"])


def decode(recognizer, samples: np.ndarray) -> tuple:
    started = time.perf_counter()
    stream = recognizer.create_stream()
    stream.accept_waveform(SR, samples)
    recognizer.decode_stream(stream)
    return stream.result.text, (time.perf_counter() - started) * 1000


def decode_streaming(recognizer, samples: np.ndarray, chunk_s: float) -> tuple:
    """Streaming decode. Audio is fed in chunks without real-time pacing (decoding kept up after each chunk);
    the time returned is the S-021b measure: from the end of the audio (last chunk fed) to the final result."""
    stream = recognizer.create_stream()
    step = int(chunk_s * SR)
    body, offset = K.split_for_streaming(len(samples), step)
    for start in body:
        stream.accept_waveform(SR, samples[start:start + step])
        while recognizer.is_ready(stream):
            recognizer.decode_stream(stream)
    started = time.perf_counter()
    stream.accept_waveform(SR, samples[offset:])
    stream.accept_waveform(SR, np.zeros(int(0.66 * SR), dtype=np.float32))   # tail padding as sherpa examples do
    stream.input_finished()
    while recognizer.is_ready(stream):
        recognizer.decode_stream(stream)
    return recognizer.get_result(stream), (time.perf_counter() - started) * 1000


def make_decoder(spec: dict):
    if spec.get("streaming"):
        return lambda rec, samples: decode_streaming(rec, samples, spec["chunk_s"])
    return decode


def asr_child(key: str, tag: str = "") -> int:
    spec = CFG["asr_models"][key]
    out_path = RESULTS / (f"s021b_asr_{key}{'_' + tag if tag else ''}.json")
    refuse_overwrite(out_path)
    decode_fn = make_decoder(spec)
    record = {"session": "S-021b", "model_key": key, "model_name": spec["name"], "recorded_at": now_iso(),
              "num_threads": CFG["asr"]["threads"], "decoding_method": CFG["asr"]["decoding_method"],
              "env": environment(), "quiet_check": wait_for_quiet_machine(), "datasets": {}}
    started = time.perf_counter()
    try:
        recognizer = build_recognizer(spec)
    except Exception as error:  # noqa: BLE001  (record the verbatim error, do not fix)
        record.update(status="load_failed", error=repr(error)[:2000])
        out_path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"model": key, "status": "load_failed", "error": record["error"][:300]}))
        return EXIT_FAILED
    record["load_s"] = round(time.perf_counter() - started, 3)
    record["ram_after_load_mb"] = K.to_mb(psutil.Process().memory_info().rss)
    decode_fn(recognizer, np.zeros(SR, dtype=np.float32))         # warm-up on silence (not scored)
    items = fleurs_items()
    utts = []
    for index, (uid, path, reference) in enumerate(items):
        samples = read_audio(path)
        times, text = [], ""
        for repeat in range(CFG["asr"]["repeats"]):
            text_r, ms = decode_fn(recognizer, samples)
            times.append(ms)
            if repeat == 0:
                text = text_r
        utts.append({"id": uid, "audio_s": round(len(samples) / SR, 3), "reference": reference, "text": text,
                     "decode_ms_repeats": [round(t, 2) for t in times]})
        if index % 50 == 0:
            print(f"{key} fleurs_de {index}/{len(items)}", flush=True)
    record["datasets"]["fleurs_de"] = {"status": "ok", "n": len(utts), "utterances": utts}
    record.update(status="ok", torch_imported="torch" in sys.modules, peak_ram_mb=K.to_mb(peak_wset_bytes()))
    out_path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"model": key, "status": "ok"}))
    return 0


def asr_scores(record: dict) -> dict:
    discard = CFG["asr"]["discard_first_repeats"]
    out = {}
    for name, block in record["datasets"].items():
        if block.get("status") != "ok":
            out[name] = {"status": block.get("status")}
            continue
        utts = block["utterances"]
        rates = K.pooled_error_rates([(K.normalize_de(u["reference"]), K.normalize_de(u["text"])) for u in utts])
        times = [K.utterance_time(u["decode_ms_repeats"], discard) for u in utts]
        audio_ms = sum(u["audio_s"] for u in utts) * 1000
        lang = K.language_check([u["text"] for u in utts], "de")
        out[name] = {"n": len(utts), "wer": rates["wer"], "cer": rates["cer"], "ref_words": rates["ref_words"],
                     "decode_ms_median": K.median(times), "decode_ms_p95": K.percentile_95(times),
                     "rtf": sum(times) / audio_ms, "ref_with_digits": sum(K.has_digit(u["reference"]) for u in utts),
                     "hyp_with_digits": sum(K.has_digit(u["text"]) for u in utts),
                     "wrong_language_outputs": lang["n_wrong"], "undetermined_language_outputs": lang["n_undetermined"],
                     "language_counts": lang["counts"],
                     "empty_outputs": sum(not u["text"].strip() for u in utts),
                     "punctuated_outputs": sum(K.has_punctuation(u["text"]) for u in utts),
                     "audio_s_median": K.median([u["audio_s"] for u in utts])}
    return out


# ------------------------------------------------------------------------------------------------ conversion
def convert() -> int:
    converter = Path(sys.executable).parent / "ct2-transformers-converter.exe"
    log = RESULTS / "s021_convert.jsonl"
    for key, spec in CFG["mt_models"].items():
        src, dst = MODELS / spec["hf"], MODELS / spec["ct2"]
        if (dst / "model.bin").exists():
            continue
        if not any(src.glob("*.safetensors")) and not any(src.glob("*.bin")):
            print(key, "source weights not ready", flush=True)
            continue
        cmd = [str(converter), "--model", str(src), "--output_dir", str(dst), "--quantization", "int8"]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        rec = {"key": key, "cmd": cmd, "returncode": proc.returncode, "stderr_tail": (proc.stderr or "")[-1500:],
               "out_bytes": sum(p.stat().st_size for p in dst.rglob("*") if p.is_file()) if dst.exists() else None,
               "recorded_at": now_iso()}
        with log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(key, proc.returncode, flush=True)
    return 0


# ------------------------------------------------------------------------------------------------ MT
class Translator:
    """CTranslate2 int8 + SentencePiece, engine-like greedy decoding (beam_size 1)."""

    def __init__(self, ct2_dir: Path, spm_src: Path, spm_tgt: Path, tag: str | None = None, prefix: str = "",
                 strip_prefixes: tuple = ()):
        import ctranslate2
        import sentencepiece as spm
        mt = CFG["mt"]
        self.tr = ctranslate2.Translator(str(ct2_dir), device="cpu", compute_type="int8",
                                         inter_threads=mt["inter_threads"], intra_threads=mt["intra_threads"])
        self.src, self.tgt = spm.SentencePieceProcessor(model_file=str(spm_src)), spm.SentencePieceProcessor(model_file=str(spm_tgt))
        self.tag, self.prefix, self.strip_prefixes = tag, prefix, strip_prefixes

    def translate(self, text: str) -> tuple:
        started = time.perf_counter()
        tokens = self.src.encode(self.prefix + text, out_type=str) + ["</s>"]
        if self.tag:
            tokens = [self.tag] + tokens
        result = self.tr.translate_batch([tokens], beam_size=CFG["mt"]["beam_size"],
                                         max_decoding_length=CFG["mt"]["max_decoding_length"])
        out = self.tgt.decode_pieces(result[0].hypotheses[0])
        for prefix in self.strip_prefixes:
            if out.startswith(prefix):
                out = out[len(prefix):]
        return out, time.perf_counter() - started


def make_marian(key: str) -> Translator:
    spec = CFG["mt_models"][key]
    hf = MODELS / spec["hf"]
    return Translator(MODELS / spec["ct2"], hf / "source.spm", hf / "target.spm", tag=CFG["mt_tags"].get(key))


def make_envit5() -> Translator:
    directory = Path(CFG["mt"]["envit5_dir"])
    return Translator(directory, directory / "spiece.model", directory / "spiece.model", strip_prefixes=("en: ", "vi: "))


class Envit5Direction:
    def __init__(self, shared: Translator, source: str):
        self.shared, self.source = shared, source

    def translate(self, text: str) -> tuple:
        self.shared.prefix = f"{self.source}: "
        return self.shared.translate(text)


def run_translation(translator, sources: list) -> tuple:
    translator.translate(sources[0])                               # warm-up (not scored)
    hyps, times = [], []
    for sentence in sources:
        hyp, seconds = translator.translate(sentence)
        hyps.append(hyp)
        times.append(seconds)
    return hyps, times


def chrf(hyps: list, refs: list) -> float:
    from sacrebleu.metrics import CHRF
    return CHRF(word_order=CFG["mt"]["chrf_word_order"]).corpus_score(hyps, [refs]).score


def mt_main() -> int:
    out_path = RESULTS / "s021_mt.json"
    refuse_overwrite(out_path)
    ref = {"en": flores_lines("eng_Latn"), "vi": flores_lines("vie_Latn"), "de": flores_lines("deu_Latn")}
    assert len(ref["en"]) == len(ref["vi"]) == len(ref["de"])
    jobs = {}
    envit5 = make_envit5()
    vi_en, en_vi = Envit5Direction(envit5, "vi"), Envit5Direction(envit5, "en")
    m = {k: make_marian(k) for k in ("en_de", "de_en", "vi_de", "de_vi")}

    def record(name, direction, tgt_lang, hyps, times):
        jobs[name] = {"direction": direction, "n": len(hyps), "chrf_pp": chrf(hyps, ref[tgt_lang]),
                      "time_s_median": K.median(times), "time_s_p95": K.percentile_95(times),
                      "language_check": K.language_check(hyps, tgt_lang), "hyps": hyps, "times_s": times}
        print(name, round(jobs[name]["chrf_pp"], 2), flush=True)

    h, t = run_translation(m["en_de"], ref["en"]);          record("en_de", "en->de", "de", h, t)
    h, t = run_translation(m["de_en"], ref["de"]);          record("de_en", "de->en", "en", h, t)
    de_en_h, de_en_t = jobs["de_en"]["hyps"], jobs["de_en"]["times_s"]
    h, t = run_translation(m["vi_de"], ref["vi"]);          record("vi_de_direct", "vi->de direct", "de", h, t)
    h, t = run_translation(m["de_vi"], ref["de"]);          record("de_vi_direct", "de->vi direct", "vi", h, t)
    vi_en_h, vi_en_t = run_translation(vi_en, ref["vi"])
    record("vi_en_envit5", "vi->en envit5 (leg 1)", "en", vi_en_h, vi_en_t)
    h, t = run_translation(m["en_de"], vi_en_h)
    record("vi_de_pivot", "vi->en->de pivot", "de", h, [a + b for a, b in zip(vi_en_t, t)])
    h, t = run_translation(en_vi, ref["en"]);               record("en_vi_envit5", "en->vi envit5", "vi", h, t)
    h, t = run_translation(en_vi, de_en_h)                  # leg 2: envit5 en->vi on the de->en hypotheses
    record("de_vi_pivot", "de->en->vi pivot", "vi", h, [a + b for a, b in zip(de_en_t, t)])
    # G6: de->en with the source stripped of punctuation and lower-cased (simulated ASR without punctuation)
    stripped = [K.strip_to_asr_style(s) for s in ref["de"]]
    h, t = run_translation(m["de_en"], stripped);           record("de_en_nopunct", "de->en (source without punctuation, lower case)", "en", h, t)
    out = {"session": "S-021", "env": environment(), "recorded_at": now_iso(), "peak_ram_mb": K.to_mb(peak_wset_bytes()),
           "torch_imported": "torch" in sys.modules, "flores_n": len(ref["en"]), "jobs": jobs}
    out_path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return 0


# ------------------------------------------------------------------------------------------------ RAM (G7)
def ram_child(case: str, de_key: str) -> int:
    import sherpa_onnx as so
    cfg = CFG["ram"]
    out_path = RESULTS / f"s021b_ram_{case}_{de_key}.json"
    refuse_overwrite(out_path)
    proc = psutil.Process()
    steps = []

    def mark(name):
        steps.append({"step": name, "working_set_mb": K.to_mb(proc.memory_info().rss), "peak_wset_mb": K.to_mb(peak_wset_bytes())})
        print(steps[-1], flush=True)

    clips = [read_audio(p) for _, p, _ in fleurs_items()[:cfg["asr_sentences"]]]
    n = cfg["mt_sentences"]
    text = {"en": flores_lines("eng_Latn")[:n], "vi": flores_lines("vie_Latn")[:n], "de": flores_lines("deu_Latn")[:n],
            "ru": flores_lines("rus_Cyrl")[:n]}
    mark("baseline (audio and text loaded)")
    vad = so.VoiceActivityDetector(so.VadModelConfig(silero_vad=so.SileroVadModelConfig(
        model=cfg["silero"], threshold=0.5, min_silence_duration=0.45, min_speech_duration=0.25, max_speech_duration=30.0,
        window_size=512), sample_rate=SR, num_threads=1), buffer_size_in_seconds=60)
    for clip in clips:
        for offset in range(0, len(clip), 480):
            vad.accept_waveform(clip[offset:offset + 480])
        vad.flush()
        while not vad.empty():
            vad.pop()
    mark("silero vad")
    std = {"encoder": "encoder.int8.onnx", "decoder": "decoder.int8.onnx", "joiner": "joiner.int8.onnx", "tokens": "tokens.txt"}
    vi_dir = Path(cfg["vi_zipformer_dir"])
    names = sorted(p.name for p in vi_dir.iterdir())

    def pick(stem):  # the vi pack ships the decoder only as fp32
        return next(x for x in names if x.startswith(stem) and x.endswith(".onnx"))

    vi_files = {"encoder": pick("encoder"), "decoder": pick("decoder"), "joiner": pick("joiner"), "tokens": "tokens.txt"}
    de_spec = CFG["asr_models"][de_key]
    asr = {"de": (f"asr de {de_key}", MODELS / de_spec["dir"], de_spec["files"], de_spec["model_type"]),
           "en": ("parakeet v2 en", Path(cfg["en_parakeet_dir"]), std, "nemo_transducer"),
           "vi": ("zipformer vi", vi_dir, vi_files, ""),
           "ru": ("gigaam v2 ru", Path(cfg["ru_dir"]), {"encoder": "encoder.int8.onnx", "decoder": "decoder.onnx",
                                                        "joiner": "joiner.onnx", "tokens": "tokens.txt"}, "nemo_transducer")}
    cases = {"vi_en_de": (["vi", "en", "de"], ["envit5", "en_de", "de_en", "vi_de", "de_vi"]),
             "de_ru_en": (["de", "ru", "en"], ["en_de", "de_en", "en_ru", "ru_en"])}
    langs, mts = cases[case]
    keep = []
    for lang in langs:
        name, directory, files, mtype = asr[lang]
        recognizer = load_sherpa(directory, files, mtype)
        keep.append(recognizer)
        mark(f"{name} loaded")
        for clip in clips:
            decode(recognizer, clip)
        mark(f"{name} after {len(clips)} utterances (clips are German speech: memory only, not accuracy)")
    sources = {"en_de": "en", "de_en": "de", "vi_de": "vi", "de_vi": "de", "en_ru": "en", "ru_en": "ru"}
    for key in mts:
        if key == "envit5":
            model = make_envit5()
            keep.append(model)
            mark("envit5 loaded")
            for source in ("vi", "en"):
                engine = Envit5Direction(model, source)
                for sentence in text[source]:
                    engine.translate(sentence)
            mark(f"envit5 after {2 * n} sentences (both directions)")
        else:
            model = make_marian(key)
            keep.append(model)
            mark(f"opus {key} loaded")
            for sentence in text[sources[key]]:
                model.translate(sentence)
            mark(f"opus {key} after {n} sentences")
    out = {"session": "S-021b", "case": case, "asr_de": de_key, "mt_models": mts, "steps": steps,
           "peak_wset_mb": K.to_mb(peak_wset_bytes()), "limit_mb": cfg["limit_mb"], "torch_imported": "torch" in sys.modules,
           "note": "de<->ru has no direct model: via English, so no extra model; envit5 is one model for both vi<->en directions",
           "recorded_at": now_iso()}
    out_path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"peak_wset_mb": out["peak_wset_mb"]}))
    return 0


# ------------------------------------------------------------------------------------------------ size (G9)
def zip_size(files: list, base: Path, work: Path) -> dict:
    """Zip size with the bench build_pack rule: .onnx/.bin STORED, the rest DEFLATED; scratch file, then removed."""
    total_in = 0
    with zipfile.ZipFile(work, "w") as archive:
        for p in files:
            info = zipfile.ZipInfo(str(p.relative_to(base)).replace("\\", "/"))
            info.compress_type = zipfile.ZIP_STORED if p.name.lower().endswith(STORED_SUFFIXES) else zipfile.ZIP_DEFLATED
            total_in += p.stat().st_size
            with open(p, "rb") as src, archive.open(info, "w", force_zip64=True) as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
    size = work.stat().st_size
    work.unlink()
    return {"files": len(files), "raw_bytes": total_in, "zip_bytes": size, "zip_mb": round(size / 2**20, 1)}


def size_main(scratch: str) -> int:
    out_path = RESULTS / "s021_size.json"
    refuse_overwrite(out_path)
    work = Path(scratch) / "size_probe.zip"
    res = {}
    for key, spec in CFG["asr_models"].items():
        d = MODELS / spec["dir"]
        res[f"asr_{key}"] = zip_size([d / v for v in spec["files"].values()], d, work)
    for key in ("en_de", "de_en", "vi_de", "de_vi"):
        ct2 = MODELS / CFG["mt_models"][key]["ct2"]
        hf = MODELS / CFG["mt_models"][key]["hf"]
        files = sorted(p for p in ct2.iterdir() if p.is_file()) + [hf / "source.spm", hf / "target.spm"]
        res[f"mt_{key}"] = zip_size(files, MODELS, work)
    res["total_asr_plus_mt_en_de_and_de_en"] = {
        k: round(res["asr_" + k]["zip_mb"] + res["mt_en_de"]["zip_mb"] + res["mt_de_en"]["zip_mb"], 1) for k in CFG["asr_models"]}
    out = {"session": "S-021", "rule": "zipfile; .onnx and .bin stored, the rest deflated (as bench build_pack); manifest and "
           "licence files (a few KB) not included", "sizes": res, "recorded_at": now_iso()}
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res["total_asr_plus_mt_en_de_and_de_en"]))
    return 0


def main(argv: list) -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    command = argv[0]
    if command == "convert":
        return convert()
    if command == "asr":
        return asr_child(argv[1], argv[2] if len(argv) > 2 else "")
    if command == "mt":
        return mt_main()
    if command == "ram":
        return ram_child(argv[1], argv[2])
    if command == "size":
        return size_main(argv[1])
    if command == "tables":
        from de_tables import write_tables
        return write_tables()
    raise SystemExit(f"unknown command {command}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
