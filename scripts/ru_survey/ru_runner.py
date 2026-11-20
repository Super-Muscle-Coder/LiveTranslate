# ===WCA-CHECKPOINT-START===
# workflow: ru_survey
# clause: none
# component: ru_runner
# last_updated_by: coding-agent@2026-11-20#C-005
# last_updated_at: 2026-11-20T00:00:00+07:00
#
# EXPERIENCES:
#   - id: ru_survey-EXP-001
#     content: >
#       Chứng chỉ của CDN Golos đã hết hạn: bỏ G2.
#   - id: ru_survey-EXP-002
#     content: >
#       GitHub chỉ khoảng 10 KB/s mỗi kết nối, nhưng tải song song theo đoạn thì nhanh (xem ru_fetch_ranges.py).
#   - id: ru_survey-EXP-003
#     content: >
#       tc-big nhận ra tiếng Nga cả khi thiếu thẻ >>rus<<.
#   - id: ru_survey-EXP-004
#     content: >
#       sherpa-onnx nạp được GigaAM (decoder/joiner fp32) và Vosk ru.
#   - id: ru_survey-EXP-005
#     content: >
#       Hàm kiểm ngôn ngữ en phải loại chữ Kirin; không dùng is_non_cyrillic_output.
#
# UNSOLVED_PROBLEMS:
#   - id: ru_survey-PROB-001
#     description: >
#       Golos chưa đo.
#     attempts:
#       - attempt: 1
#         agent: coding-agent-survey@2026-11-17#S-018
#         tried: Ghi nhận trong phiên khảo sát; chưa thử cách khác.
#         result: Chưa giải quyết.
#     next_suggested: >
#       Khối gốc không ghi đề xuất; Orchestrator quyết định có đo tiếp hay không.
#   - id: ru_survey-PROB-002
#     description: >
#       Chưa có người đọc tiếng Nga.
#     attempts:
#       - attempt: 1
#         agent: coding-agent-survey@2026-11-17#S-018
#         tried: Ghi nhận trong phiên khảo sát; chưa thử cách khác.
#         result: Chưa giải quyết.
#     next_suggested: >
#       Khối gốc không ghi đề xuất; Orchestrator quyết định có đo tiếp hay không.
#   - id: ru_survey-PROB-003
#     description: >
#       Chưa đo giải mã theo đoạn VAD; chưa đo thời gian dịch một lượt.
#     attempts:
#       - attempt: 1
#         agent: coding-agent-survey@2026-11-17#S-018
#         tried: Ghi nhận trong phiên khảo sát; chưa thử cách khác.
#         result: Chưa giải quyết.
#     next_suggested: >
#       Khối gốc không ghi đề xuất; Orchestrator quyết định có đo tiếp hay không.
#
# EVIDENCE:
#   - claim: >
#       Test của ru_survey qua hết (S-018: 6 passed x3, 3 phép cắn đỏ; chạy lại 20/11/2026: 6 passed).
#     how: >
#       scripts/survey/.venv/Scripts/python -m pytest scripts/ru_survey/tests -q
#     result: >
#       6 passed
#     recorded_at: 2026-11-20T00:00:00+07:00
#   - claim: >
#       Số đo thô và hồ sơ mô hình của S-018 nằm ở results/survey (s018_asr_R1-R3, s018_mt, s018_ram, s018_tables, s018_models, s018_convert, licenses).
#     how: >
#       ls results/survey | grep s018_
#     result: >
#       Các tệp có mặt (kiểm 20/11/2026); số trong chúng không được kiểm lại ở C-005.
#     recorded_at: 2026-11-20T00:00:00+07:00
#
# NOTES:
#   - content: >
#       Tóm tắt từ khối checkpoint S-018 ở results/survey/s018_report.md (phiên coding-agent-survey@2026-11-17#S-018); bản gốc trong results/ giữ nguyên, không sửa.
#     written_at: 2026-11-20
#   - content: >
#       Từ khối gốc: Orchestrator đối chiếu lock_b0.md và kết luận; không đổi ngưỡng.
#     written_at: 2026-11-20
# ===WCA-CHECKPOINT-END===
"""S-018 runner (B0 Russian gate). Never imports torch in a measuring process (torch only in the converter child).

  python ru_runner.py convert                 # HF -> CTranslate2 int8 (converter exe of scripts\\survey\\.venv)
  python ru_runner.py asr R1|R2|R3            # one process per ASR model: FLEURS ru + Golos subsets, 3 repeats
  python ru_runner.py mt                      # FLORES-200 devtest: 6 directions + two vi<->ru paths + punctuation probe
  python ru_runner.py ram                     # one child process loads everything (G7)
  python ru_runner.py tables                  # markdown tables from the raw files -> results/survey/s018_tables.md

Raw output: results/survey/s018_*.json. No verdicts here (Orchestrator compares with .plans/v4/lock_b0.md).
"""
import csv
import datetime
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import psutil
import soundfile as sf
import soxr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ru_core as K  # noqa: E402

CFG = K.load_config()
RESULTS = K.ROOT / CFG["paths"]["results_dir"]
MODELS = Path(CFG["paths"]["models_dir"])
SR = CFG["audio"]["sample_rate_hz"]
EXIT_FAILED = 3


def now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat()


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
    """FLEURS ru_ru test: (utt_id, wav path, reference raw transcription)."""
    base = Path(CFG["data"]["fleurs_dir"])
    rows = {}
    with open(base / "data" / "ru_ru" / "test.tsv", encoding="utf-8", newline="") as handle:
        for row in csv.reader(handle, delimiter="\t"):
            rows[row[1]] = row[2]                          # file_name -> raw_transcription
    wavs = {p.name: p for p in (base / "audio_test").rglob("*.wav")}
    keys = [k for k in rows if k in wavs]
    chosen = K.select_ids(keys, CFG["selection"]["subset_size"], CFG["selection"]["seed"])
    return [(k, wavs[k], rows[k]) for k in chosen]


def golos_items() -> list:
    """Golos test, crowd domain: (utt_id, audio path, reference text) from the manifest of the official tar."""
    base = Path(CFG["data"]["golos_dir"])
    manifest = next(base.rglob("crowd/manifest.jsonl"))
    entries = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        entries[row["id"]] = (base / row["audio_filepath"] if not Path(row["audio_filepath"]).is_absolute()
                              else Path(row["audio_filepath"]), row["text"])
    # audio_filepath is relative to the tar root (the folder that holds crowd/)
    root = manifest.parent.parent
    fixed = {k: (root / v[0].relative_to(base) if not v[0].exists() else v[0], v[1]) for k, v in entries.items()}
    chosen = K.select_ids(list(fixed), CFG["selection"]["subset_size"], CFG["selection"]["seed"])
    return [(k, fixed[k][0], fixed[k][1]) for k in chosen]


def flores_lines(code: str) -> list:
    base = Path(CFG["data"]["flores_dir"])
    path = next(base.rglob(f"{CFG['data']['flores_split']}/{code}.{CFG['data']['flores_split']}"))
    return path.read_text(encoding="utf-8").splitlines()


# ------------------------------------------------------------------------------------------------ ASR
def build_recognizer(spec: dict):
    import sherpa_onnx as so
    directory = MODELS / spec["dir"]
    files = {k: str(directory / v) for k, v in spec["files"].items()}
    kwargs = dict(num_threads=CFG["asr"]["threads"], sample_rate=SR, decoding_method=CFG["asr"]["decoding_method"])
    if spec["model_type"]:
        kwargs["model_type"] = spec["model_type"]
    return so.OfflineRecognizer.from_transducer(files["encoder"], files["decoder"], files["joiner"], files["tokens"],
                                                **kwargs)


def decode(recognizer, samples: np.ndarray) -> tuple:
    started = time.perf_counter()
    stream = recognizer.create_stream()
    stream.accept_waveform(SR, samples)
    recognizer.decode_stream(stream)
    return stream.result.text, (time.perf_counter() - started) * 1000


def asr_child(key: str) -> int:
    spec = CFG["asr_models"][key]
    out_path = RESULTS / f"s018_asr_{key}.json"
    record = {"session": "S-018", "model_key": key, "model_name": spec["name"], "recorded_at": now_iso(),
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
    decode(recognizer, np.zeros(SR, dtype=np.float32))            # warm-up on silence (not scored)
    for name, loader in (("fleurs", fleurs_items), ("golos", golos_items)):
        try:
            items = loader()
        except Exception as error:  # noqa: BLE001
            record["datasets"][name] = {"status": "unavailable", "error": repr(error)[:500]}
            continue
        utts = []
        for index, (uid, path, reference) in enumerate(items):
            samples = read_audio(path)
            times, text = [], ""
            for repeat in range(CFG["asr"]["repeats"]):
                text_r, ms = decode(recognizer, samples)
                times.append(ms)
                if repeat == 0:
                    text = text_r
            utts.append({"id": uid, "audio_s": round(len(samples) / SR, 3), "reference": reference, "text": text,
                         "decode_ms_repeats": [round(t, 2) for t in times]})
            if index % 50 == 0:
                print(f"{key} {name} {index}/{len(items)}", flush=True)
        record["datasets"][name] = {"status": "ok", "n": len(utts), "utterances": utts}
    record.update(status="ok", torch_imported="torch" in sys.modules, peak_ram_mb=K.to_mb(peak_wset_bytes()))
    out_path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"model": key, "status": "ok"}))
    return 0


def asr_scores(record: dict) -> dict:
    """Per dataset: WER, CER, decode median / p95 (ms) of per-utterance time, RTF, digit and non-Cyrillic counts."""
    discard = CFG["asr"]["discard_first_repeats"]
    out = {}
    for name, block in record["datasets"].items():
        if block.get("status") != "ok":
            out[name] = {"status": block.get("status")}
            continue
        utts = block["utterances"]
        rates = K.pooled_error_rates([(K.normalize_ru(u["reference"]), K.normalize_ru(u["text"])) for u in utts])
        times = [K.utterance_time(u["decode_ms_repeats"], discard) for u in utts]
        audio_ms = sum(u["audio_s"] for u in utts) * 1000
        out[name] = {"n": len(utts), "wer": rates["wer"], "cer": rates["cer"], "ref_words": rates["ref_words"],
                     "decode_ms_median": K.median(times), "decode_ms_p95": K.percentile_95(times),
                     "rtf": sum(times) / audio_ms, "ref_with_digits": sum(K.has_digit(u["reference"]) for u in utts),
                     "hyp_with_digits": sum(K.has_digit(u["text"]) for u in utts),
                     "non_cyrillic_outputs": sum(K.is_non_cyrillic_output(u["text"]) for u in utts),
                     "empty_outputs": sum(not u["text"].strip() for u in utts),
                     "punctuated_outputs": sum(K.has_punctuation(u["text"]) for u in utts),
                     "audio_s_median": K.median([u["audio_s"] for u in utts])}
    return out


# ------------------------------------------------------------------------------------------------ conversion
def convert() -> int:
    converter = Path(sys.executable).parent / "ct2-transformers-converter.exe"
    log = RESULTS / "s018_convert.jsonl"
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

    def translate(self, text: str, use_tag: bool = True) -> tuple:
        started = time.perf_counter()
        tokens = self.src.encode(self.prefix + text, out_type=str) + ["</s>"]
        if self.tag and use_tag:
            tokens = [self.tag] + tokens
        result = self.tr.translate_batch([tokens], beam_size=CFG["mt"]["beam_size"],
                                         max_decoding_length=CFG["mt"]["max_decoding_length"])
        out = self.tgt.decode_pieces(result[0].hypotheses[0])
        for prefix in self.strip_prefixes:
            if out.startswith(prefix):
                out = out[len(prefix):]
        return out, time.perf_counter() - started


def make_marian(key: str, tag: str | None = None) -> Translator:
    spec = CFG["mt_models"][key]
    hf = MODELS / spec["hf"]
    return Translator(MODELS / spec["ct2"], hf / "source.spm", hf / "target.spm", tag=tag)


def make_envit5() -> Translator:
    directory = Path(CFG["mt"]["envit5_dir"])
    return Translator(directory, directory / "spiece.model", directory / "spiece.model", strip_prefixes=("en: ", "vi: "))


class Envit5Direction:
    def __init__(self, shared: Translator, source: str):
        self.shared, self.source = shared, source

    def translate(self, text: str, use_tag: bool = True) -> tuple:
        self.shared.prefix = f"{self.source}: "
        return self.shared.translate(text, use_tag)


def run_translation(translator, sources: list, use_tag: bool = True) -> tuple:
    translator.translate(sources[0], use_tag)                      # warm-up (not scored)
    hyps, times = [], []
    for sentence in sources:
        hyp, seconds = translator.translate(sentence, use_tag)
        hyps.append(hyp)
        times.append(seconds)
    return hyps, times


def chrf(hyps: list, refs: list) -> float:
    from sacrebleu.metrics import CHRF
    return CHRF(word_order=CFG["mt"]["chrf_word_order"]).corpus_score(hyps, [refs]).score


def language_check(hyps: list, language: str) -> dict:
    if language == "ru":
        hits = sum(K.is_cyrillic_text(h) for h in hyps)
        return {"expected": "ru", "n_ok": hits, "n": len(hyps), "n_wrong": len(hyps) - hits}
    if language == "vi":
        hits = sum(K.has_vietnamese_marks(h) for h in hyps)
        return {"expected": "vi", "n_ok": hits, "n": len(hyps), "n_wrong": len(hyps) - hits}
    hits = sum(not K.cyrillic_ratio(h) and not K.has_vietnamese_marks(h) for h in hyps)   # no Cyrillic letter, no Vietnamese marks
    return {"expected": "en", "n_ok": hits, "n": len(hyps), "n_wrong": len(hyps) - hits}


def mt_main() -> int:
    ref = {"en": flores_lines("eng_Latn"), "vi": flores_lines("vie_Latn"), "ru": flores_lines("rus_Cyrl")}
    assert len(ref["en"]) == len(ref["vi"]) == len(ref["ru"])
    tag = CFG["mt"]["rus_tag"]
    jobs = {}
    envit5 = make_envit5()
    en_ru = make_marian("en_ru", tag=tag)
    ru_en = make_marian("ru_en")
    vi_ru = make_marian("vi_ru")
    ru_vi = make_marian("ru_vi")

    def record(name, direction, src_lang, tgt_lang, hyps, times, extra=None):
        jobs[name] = {"direction": direction, "n": len(hyps), "chrf_pp": chrf(hyps, ref[tgt_lang]),
                      "time_s_median": K.median(times), "time_s_p95": K.percentile_95(times),
                      "language_check": language_check(hyps, tgt_lang), "hyps": hyps, "times_s": times, **(extra or {})}
        print(name, round(jobs[name]["chrf_pp"], 2), flush=True)

    h, t = run_translation(en_ru, ref["en"]);                          record("en_ru", "en->ru", "en", "ru", h, t)
    h, t = run_translation(en_ru, ref["en"], use_tag=False);           record("en_ru_notag", "en->ru (no >>rus<< tag)", "en", "ru", h, t)
    h, t = run_translation(ru_en, ref["ru"]);                          record("ru_en", "ru->en", "ru", "en", h, t)
    ru_en_hyps, ru_en_times = jobs["ru_en"]["hyps"], jobs["ru_en"]["times_s"]
    h, t = run_translation(vi_ru, ref["vi"]);                          record("vi_ru_direct", "vi->ru direct", "vi", "ru", h, t)
    h, t = run_translation(ru_vi, ref["ru"]);                          record("ru_vi_direct", "ru->vi direct", "ru", "vi", h, t)
    vi_en = Envit5Direction(envit5, "vi")
    en_vi = Envit5Direction(envit5, "en")
    vi_en_h, vi_en_t = run_translation(vi_en, ref["vi"])
    record("vi_en_envit5", "vi->en envit5 (leg 1)", "vi", "en", vi_en_h, vi_en_t)
    ru_h, ru_t = run_translation(en_ru, vi_en_h)                       # leg 2: tc-big en->ru
    record("vi_ru_pivot", "vi->en->ru pivot", "vi", "ru", ru_h, [a + b for a, b in zip(vi_en_t, ru_t)])
    h, t = run_translation(en_vi, ref["en"]);                          record("en_vi_envit5", "en->vi envit5", "en", "vi", h, t)
    vi_h, vi_t = run_translation(en_vi, ru_en_hyps)                    # leg 2: envit5 en->vi on the ru->en hypotheses
    record("ru_vi_pivot", "ru->en->vi pivot", "ru", "vi", vi_h, [a + b for a, b in zip(ru_en_times, vi_t)])
    # G6: ru->en with the source stripped of punctuation and lower-cased (simulated ASR without punctuation)
    stripped = [K.strip_to_asr_style(s) for s in ref["ru"]]
    h, t = run_translation(ru_en, stripped);                           record("ru_en_nopunct", "ru->en (source without punctuation, lower case)", "ru", "en", h, t)
    out = {"session": "S-018", "env": environment(), "recorded_at": now_iso(), "peak_ram_mb": K.to_mb(peak_wset_bytes()),
           "torch_imported": "torch" in sys.modules, "flores_n": len(ref["en"]), "jobs": jobs}
    (RESULTS / "s018_mt.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return 0


# ------------------------------------------------------------------------------------------------ RAM (G7)
def ram_child(best_asr_key: str, include_direct: bool) -> int:
    import sherpa_onnx as so
    cfg = CFG["ram"]
    proc = psutil.Process()
    steps = []

    def mark(name):
        steps.append({"step": name, "working_set_mb": K.to_mb(proc.memory_info().rss), "peak_wset_mb": K.to_mb(peak_wset_bytes())})
        print(steps[-1], flush=True)

    clips = [read_audio(p) for _, p, _ in fleurs_items()[:cfg["asr_sentences"]]]
    sentences = flores_lines("eng_Latn")[:cfg["mt_sentences"]]
    ru_sentences = flores_lines("rus_Cyrl")[:cfg["mt_sentences"]]
    vi_sentences = flores_lines("vie_Latn")[:cfg["mt_sentences"]]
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
    asr_specs = [("zipformer vi", {"dir": None, "files": {
        "encoder": "encoder-epoch-12-avg-8.int8.onnx", "decoder": "decoder-epoch-12-avg-8.int8.onnx",
        "joiner": "joiner-epoch-12-avg-8.int8.onnx", "tokens": "tokens.txt"}, "model_type": "", "abs": cfg["vi_zipformer_dir"]}),
                 ("parakeet v2 en", {"dir": None, "files": {"encoder": "encoder.int8.onnx", "decoder": "decoder.int8.onnx",
                                                              "joiner": "joiner.int8.onnx", "tokens": "tokens.txt"},
                                     "model_type": "nemo_transducer", "abs": cfg["en_parakeet_dir"]}),
                 (f"asr ru {best_asr_key}", CFG["asr_models"][best_asr_key])]
    keep = []
    for name, spec in asr_specs:
        if "abs" in spec:
            directory = Path(spec["abs"])
            found = {k: str(directory / v) for k, v in spec["files"].items()}
            if name == "zipformer vi":
                names = {p.name for p in directory.iterdir()}
                pick = lambda stem: next(str(directory / n) for n in sorted(names) if n.startswith(stem) and n.endswith(".onnx"))  # noqa: E731  (decoder ships only as fp32 in this pack)
                found = {"encoder": pick("encoder"), "decoder": pick("decoder"), "joiner": pick("joiner"),
                         "tokens": str(directory / "tokens.txt")}
            kwargs = dict(num_threads=1, sample_rate=SR, decoding_method="greedy_search")
            if spec["model_type"]:
                kwargs["model_type"] = spec["model_type"]
            recognizer = so.OfflineRecognizer.from_transducer(found["encoder"], found["decoder"], found["joiner"],
                                                              found["tokens"], **kwargs)
        else:
            recognizer = build_recognizer(spec)
        keep.append(recognizer)
        mark(f"{name} loaded")
        for clip in clips:
            decode(recognizer, clip)
        mark(f"{name} after {len(clips)} utterances")
    models = [("envit5", make_envit5(), "en", sentences), ("tc-big en-ru", make_marian("en_ru", CFG["mt"]["rus_tag"]), None, sentences),
              ("tc-big ru-en", make_marian("ru_en"), None, ru_sentences)]
    if include_direct:
        models += [("opus-mt vi-ru", make_marian("vi_ru"), None, vi_sentences), ("opus-mt ru-vi", make_marian("ru_vi"), None, ru_sentences)]
    for name, model, source, texts in models:
        keep.append(model)
        mark(f"{name} loaded")
        engine = Envit5Direction(model, source) if source else model
        for text in texts:
            engine.translate(text)
        mark(f"{name} after {len(texts)} sentences")
    out = {"session": "S-018", "asr_ru": best_asr_key, "direct_vi_ru_models_included": include_direct, "steps": steps,
           "peak_wset_mb": K.to_mb(peak_wset_bytes()), "limit_mb": cfg["limit_mb"], "torch_imported": "torch" in sys.modules,
           "note": "vi and en recognisers decode Russian clips here: only memory is measured, not accuracy",
           "recorded_at": now_iso()}
    (RESULTS / "s018_ram.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"peak_wset_mb": out["peak_wset_mb"]}))
    return 0


def main(argv: list) -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    command = argv[0]
    if command == "convert":
        return convert()
    if command == "asr":
        return asr_child(argv[1])
    if command == "mt":
        return mt_main()
    if command == "ram":
        return ram_child(argv[1], argv[2] == "direct")
    if command == "tables":
        from ru_tables import write_tables
        return write_tables()
    raise SystemExit(f"unknown command {command}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
