# ===WCA-CHECKPOINT-START===
# workflow: asr_survey
# clause: none
# component: asr_runner
# last_updated_by: coding-agent@2026-11-20#C-005
# last_updated_at: 2026-11-20T00:00:00+07:00
#
# EXPERIENCES:
#   - id: asr_survey-EXP-001
#     content: >
#       Mẫu check_scope `results/survey/s017_*` không khớp thư mục con; dùng tệp phẳng trong results/survey.
#   - id: asr_survey-EXP-002
#     content: >
#       sherpa-onnx 1.13.8 nạp hotwords cho NeMo transducer mà không báo lỗi.
#   - id: asr_survey-EXP-003
#     content: >
#       Mô hình E3 nạp bằng from_moonshine_v2 (.ort).
#
# UNSOLVED_PROBLEMS:
#   - id: asr_survey-PROB-001
#     description: >
#       Hotwords: chưa rõ đơn vị mã hóa.
#     attempts:
#       - attempt: 1
#         agent: coding-agent-survey@2026-11-15#S-017
#         tried: Ghi nhận trong phiên khảo sát; chưa thử cách khác.
#         result: Chưa giải quyết.
#     next_suggested: >
#       Khối gốc không ghi đề xuất; Orchestrator quyết định có đo tiếp hay không.
#   - id: asr_survey-PROB-002
#     description: >
#       Chưa có khoảng tin cậy cho số đo S-017.
#     attempts:
#       - attempt: 1
#         agent: coding-agent-survey@2026-11-15#S-017
#         tried: Ghi nhận trong phiên khảo sát; chưa thử cách khác.
#         result: Chưa giải quyết.
#     next_suggested: >
#       Khối gốc không ghi đề xuất; Orchestrator quyết định có đo tiếp hay không.
#   - id: asr_survey-PROB-003
#     description: >
#       Máy đo chưa yên hoàn toàn trong lúc chạy S-017.
#     attempts:
#       - attempt: 1
#         agent: coding-agent-survey@2026-11-15#S-017
#         tried: Ghi nhận trong phiên khảo sát; chưa thử cách khác.
#         result: Chưa giải quyết.
#     next_suggested: >
#       Khối gốc không ghi đề xuất; Orchestrator quyết định có đo tiếp hay không.
#
# EVIDENCE:
#   - claim: >
#       Test của asr_survey qua hết (S-017: 25 passed x3; chạy lại 20/11/2026: 25 passed).
#     how: >
#       scripts/survey/.venv/Scripts/python -m pytest scripts/asr_survey/tests -q
#     result: >
#       25 passed
#     recorded_at: 2026-11-20T00:00:00+07:00
#   - claim: >
#       Số đo thô và hồ sơ mô hình của S-017 nằm ở results/survey (summary, raw, models, env).
#     how: >
#       ls results/survey | grep s017_ (s017_summary.csv, s017_raw_*.json, s017_models.jsonl, s017_env.txt)
#     result: >
#       Các tệp có mặt (kiểm 20/11/2026); số trong chúng không được kiểm lại ở C-005.
#     recorded_at: 2026-11-20T00:00:00+07:00
#
# NOTES:
#   - content: >
#       Tóm tắt từ khối checkpoint S-017 ở results/survey/s017_report.md (phiên coding-agent-survey@2026-11-15#S-017); bản gốc trong results/ giữ nguyên, không sửa.
#     written_at: 2026-11-20
#   - content: >
#       Từ khối gốc: Orchestrator chạy lại một cấu hình trước khi khóa ngưỡng A.
#     written_at: 2026-11-20
# ===WCA-CHECKPOINT-END===
"""S-017 runner: Silero VAD (engine parameters) cuts each development clip, a sherpa-onnx offline recognizer decodes
each segment (num_threads = 1, greedy), segment texts are joined per turn and scored against `reference_text`.

  python asr_runner.py child LABEL        # one config in this process (a fresh process per config; never imports torch)
  python asr_runner.py run LABEL [LABEL]  # parent: one child per label, resumable (skips labels with a raw file)
  python asr_runner.py matrix             # the full plan matrix (stage 1, then the sweep for E0 and the best of E1-E3)
  python asr_runner.py summary            # rebuild results/survey/s017_summary.csv from the raw files

LABEL = E<0-3>@<min silence ms>ms[+hotwords], e.g. E1@450ms, E0@250ms, E2@450ms+hotwords.
Raw output per config: results/survey/s017_raw/<LABEL>.json (config, clips, segments, timing, memory).
Only `selection` English clips of the development sets listed in asr_config.toml are ever loaded.
"""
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
import asr_core as K  # noqa: E402

CFG = K.load_config()
RESULTS = K.ROOT / CFG["paths"]["results_dir"]
RAW = RESULTS
SR = CFG["audio"]["sample_rate_hz"]
PREFIX = CFG["paths"]["raw_prefix"]
SESSION = "S-017"
HOTWORDS_FILE = RESULTS / "s017_hotwords.txt"
EXIT_FAILED = 3


# ------------------------------------------------------------------------------------------------ small helpers
def now_iso() -> str:
    import datetime
    return datetime.datetime.now().astimezone().isoformat()


def peak_wset_bytes() -> int:
    info = psutil.Process().memory_info()
    return getattr(info, "peak_wset", info.rss)


def wait_for_quiet_machine() -> dict:
    limit, max_wait = CFG["timing"]["quiet_cpu_limit_pct"], CFG["timing"]["quiet_wait_max_s"]
    waited = 0
    while True:
        samples = [psutil.cpu_percent(interval=1) for _ in range(10)]
        mean = sum(samples) / len(samples)
        if mean <= limit or waited >= max_wait:
            return {"baseline_cpu_pct": round(mean, 2), "noisy_baseline": mean > limit, "waited_s": waited}
        time.sleep(10)
        waited += 20


def read_audio(clip) -> np.ndarray:
    if clip.split != CFG["data"]["allowed_split"]:
        raise K.ForbiddenData(clip.clip_id)
    data, rate = sf.read(clip.audio_path, dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    if rate != SR:
        data = soxr.resample(data, rate, SR, quality="HQ")
    return np.ascontiguousarray(data, dtype=np.float32)


# ------------------------------------------------------------------------------------------------ models and VAD
def model_files(spec: dict) -> dict:
    directory = Path(CFG["paths"]["models_dir"]) / spec["dir"]
    if spec["kind"] == "nemo_transducer":
        return {"encoder": directory / "encoder.int8.onnx", "decoder": directory / "decoder.int8.onnx",
                "joiner": directory / "joiner.int8.onnx", "tokens": directory / "tokens.txt"}
    if spec["kind"] == "moonshine_v2":
        found = {p.name: p for p in directory.iterdir()}
        pick = lambda prefix: next(p for n, p in sorted(found.items()) if n.startswith(prefix))  # noqa: E731
        return {"encoder": pick("encoder_model"), "decoder": pick("decoder_model_merged"),
                "tokens": directory / "tokens.txt"}
    raise ValueError(spec["kind"])


def build_recognizer(spec: dict, hotwords: bool):
    import sherpa_onnx as so
    rec = CFG["recognizer"]
    files = model_files(spec)
    if spec["kind"] == "nemo_transducer":
        kwargs = dict(num_threads=rec["threads"], sample_rate=SR, feature_dim=rec["feature_dim"],
                      decoding_method=rec["decoding_method"], model_type="nemo_transducer")
        if hotwords:
            kwargs.update(decoding_method=rec["hotwords_decoding_method"], max_active_paths=rec["hotwords_max_active_paths"],
                          hotwords_file=str(HOTWORDS_FILE), hotwords_score=rec["hotwords_score"])
        return so.OfflineRecognizer.from_transducer(str(files["encoder"]), str(files["decoder"]), str(files["joiner"]),
                                                    str(files["tokens"]), **kwargs)
    if hotwords:
        raise RuntimeError("hotwords trial applies to transducer models only")
    return so.OfflineRecognizer.from_moonshine_v2(str(files["encoder"]), str(files["decoder"]), str(files["tokens"]),
                                                  num_threads=rec["threads"], decoding_method=rec["decoding_method"])


def segment_clip(samples: np.ndarray, silence_ms: int) -> list:
    """Run the engine's Silero VAD over one clip (fresh detector, 30 ms blocks, flush at the end).
    Returns [(start_sample, samples)] in time order."""
    import sherpa_onnx as so
    vad = CFG["vad"]
    silero = so.SileroVadModelConfig(model=vad["model_path"], threshold=vad["threshold"],
                                     min_silence_duration=silence_ms / 1000, min_speech_duration=vad["min_speech_ms"] / 1000,
                                     max_speech_duration=vad["max_speech_ms"] / 1000, window_size=vad["window_size"])
    detector = so.VoiceActivityDetector(so.VadModelConfig(silero_vad=silero, sample_rate=SR, num_threads=vad["threads"]),
                                        buffer_size_in_seconds=vad["buffer_seconds"])
    block = SR * CFG["audio"]["feed_chunk_ms"] // 1000
    for offset in range(0, len(samples), block):
        detector.accept_waveform(samples[offset:offset + block])
    detector.flush()
    segments = []
    while not detector.empty():
        front = detector.front
        segments.append((front.start, np.asarray(front.samples, dtype=np.float32)))
        detector.pop()
    return segments


def decode_segment(recognizer, samples: np.ndarray) -> tuple:
    started = time.perf_counter()
    stream = recognizer.create_stream()
    stream.accept_waveform(SR, samples)
    recognizer.decode_stream(stream)
    elapsed_ms = (time.perf_counter() - started) * 1000
    return stream.result.text, elapsed_ms


# ------------------------------------------------------------------------------------------------ hotwords list
def write_hotwords(clips: list) -> int:
    """One line per distinct English term of the development clips (normalised, upper case as BPE vocabularies of
    sherpa hotwords examples use); returns the number of lines."""
    seen = []
    for clip in clips:
        for term in clip.terms:
            norm = K.normalize_text(term, "en")
            if norm and norm not in seen:
                seen.append(norm)
    HOTWORDS_FILE.parent.mkdir(parents=True, exist_ok=True)
    HOTWORDS_FILE.write_text("\n".join(t.upper() for t in seen) + "\n", encoding="utf-8")
    return len(seen)


# ------------------------------------------------------------------------------------------------ child
def child(label: str) -> int:
    parsed = K.parse_label(label)
    spec = CFG["models"][parsed["model"]]
    silence_ms, hotwords = parsed["silence_ms"], parsed["hotwords"]
    timing = CFG["timing"]
    RAW.mkdir(parents=True, exist_ok=True)
    out_path = RAW / f"{PREFIX}{label}.json"
    record = {"session": SESSION, "label": label, "model_key": parsed["model"], "model_name": spec["name"],
              "min_silence_ms": silence_ms, "hotwords": hotwords, "num_threads": CFG["recognizer"]["threads"],
              "decoding_method": CFG["recognizer"]["hotwords_decoding_method" if hotwords else "decoding_method"],
              "core_limit_simulated": False, "recorded_at": now_iso()}

    def finish(status: str, **extra) -> int:
        record.update(status=status, torch_imported="torch" in sys.modules, peak_ram_mb_end=K.peak_ram_mb(peak_wset_bytes()),
                      **extra)
        out_path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({k: record[k] for k in ("label", "status")} | {"error": record.get("error")}), flush=True)
        return 0 if status == "ok" else EXIT_FAILED

    clips = []
    for dataset in CFG["data"]["dev_datasets"]:
        clips += K.load_clips(dataset, CFG)
    if hotwords:
        record["hotwords_count"] = write_hotwords(clips)
    record["quiet_check"] = wait_for_quiet_machine()
    record["sherpa_onnx"] = __import__("sherpa_onnx").__version__

    started = time.perf_counter()
    try:
        recognizer = build_recognizer(spec, hotwords)
    except Exception as error:  # noqa: BLE001  (plan: record the verbatim error, do not fix)
        return finish("load_failed", error=repr(error)[:2000])
    record["load_s"] = round(time.perf_counter() - started, 3)
    record["ram_after_load_mb"] = K.peak_ram_mb(psutil.Process().memory_info().rss)
    record["peak_ram_after_load_mb"] = K.peak_ram_mb(peak_wset_bytes())

    audio = [(clip, read_audio(clip)) for clip in clips]
    total_audio_s = sum(len(s) for _, s in audio) / SR
    segmented = [(clip, segment_clip(samples, silence_ms)) for clip, samples in audio]
    seg_total = sum(len(segs) for _, segs in segmented)
    record.update(clips_n=len(clips), audio_s=round(total_audio_s, 2), segments_n=seg_total,
                  test_clips_loaded=sum(c.split == "test" for c in clips))

    repeats = timing["repeats"]
    decode_ms = {}            # (clip_index, segment_index) -> [ms per repeat]
    texts = {}                # (clip_index, segment_index) -> text of repeat 1
    text_stable = True
    ram_stopped = False
    for repeat in range(repeats):
        done_segments = done_audio = done_ms = 0.0
        for ci, (clip, segs) in enumerate(segmented):
            for si, (start, samples) in enumerate(segs):
                text, ms = decode_segment(recognizer, samples)
                decode_ms.setdefault((ci, si), []).append(ms)
                if repeat == 0:
                    texts[(ci, si)] = text
                elif texts[(ci, si)] != text:
                    text_stable = False
                done_segments += 1
                done_audio += len(samples) / SR
                done_ms += ms
                if repeat == 0 and done_segments == timing["slow_estimate_first_segments"]:
                    estimate_s = done_ms / 1000 / done_audio * total_audio_s * repeats
                    record["slow_estimate_s"] = round(estimate_s, 1)
                    if estimate_s > timing["slow_limit_s"]:
                        return finish("too_slow", error=f"estimated {estimate_s:.0f} s > {timing['slow_limit_s']} s")
            if K.peak_ram_mb(psutil.Process().memory_info().rss) > timing["ram_limit_mb"]:
                ram_stopped = True
                break
        if ram_stopped:
            return finish("ram_limit", error=f"working set above {timing['ram_limit_mb']} MB")

    clip_rows, seg_rows = [], []
    for ci, (clip, segs) in enumerate(segmented):
        seg_texts = [texts[(ci, si)] for si in range(len(segs))]
        hypothesis = K.join_segment_texts(seg_texts)
        ref_n, hyp_n = K.normalize_text(clip.reference_text, "en"), K.normalize_text(hypothesis, "en")
        counts = K.count_errors(ref_n, hyp_n)
        found, total = K.term_hits(clip.terms, hypothesis)
        clip_rows.append({"dataset": clip.dataset_id, "clip": clip.clip_id, "audio_s": clip.duration_ms / 1000,
                          "segments": len(segs), "hypothesis": hypothesis, "reference": clip.reference_text,
                          "terms_found": found, "terms_total": total, **counts})
        for si, (start, samples) in enumerate(segs):
            kept = K.kept_repeats(decode_ms[(ci, si)], timing["discard_first_repeats"])
            seg_rows.append({"dataset": clip.dataset_id, "clip": clip.clip_id, "index": si,
                             "start_s": round(start / SR, 3), "end_s": round((start + len(samples)) / SR, 3),
                             "dur_s": round(len(samples) / SR, 3), "decode_ms_all": [round(v, 2) for v in decode_ms[(ci, si)]],
                             "decode_ms": round(sum(kept) / len(kept), 2), "text": texts[(ci, si)],
                             "empty_or_odd": K.is_odd_one_word(texts[(ci, si)]), "alphabet_flag": K.alphabet_flag(texts[(ci, si)])})
    return finish("ok", text_stable=text_stable, clip_rows=clip_rows, segment_rows=seg_rows,
                  timing_definition=f"decode_ms = mean of repeats {timing['discard_first_repeats'] + 1}..{repeats} per segment (first repeat dropped)")


# ------------------------------------------------------------------------------------------------ parent
def run_child(label: str) -> dict:
    result = subprocess.run([sys.executable, str(Path(__file__)), "child", label], capture_output=True, text=True,
                            env={**__import__("os").environ, "PYTHONUTF8": "1"})
    raw = RAW / f"{PREFIX}{label}.json"
    if not raw.exists():                       # hard crash (e.g. native abort): record what the process printed
        RAW.mkdir(parents=True, exist_ok=True)
        raw.write_text(json.dumps({"session": SESSION, "label": label, "status": "crashed", "returncode": result.returncode,
                                   "stdout_tail": result.stdout[-1500:], "stderr_tail": result.stderr[-1500:],
                                   "recorded_at": now_iso()}, ensure_ascii=False), encoding="utf-8")
    return json.loads(raw.read_text(encoding="utf-8"))


def run_labels(labels: list, force: bool = False) -> None:
    for label in labels:
        raw = RAW / f"{PREFIX}{label}.json"
        if raw.exists() and not force:
            print("skip (raw exists):", label, flush=True)
            continue
        print("run", label, now_iso(), flush=True)
        outcome = run_child(label)
        print("  ->", outcome["status"], outcome.get("error", "") or "", flush=True)


def pooled_wer(label: str) -> float | None:
    path = RAW / f"{PREFIX}{label}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("status") != "ok":
        return None
    rows = data["clip_rows"]
    return sum(r["errors"] for r in rows) / sum(r["ref_words"] for r in rows)


def matrix() -> None:
    default = CFG["vad"]["default_min_silence_ms"]
    models = ["E0", "E1", "E2", "E3"]
    run_labels([K.make_label(m, default) for m in models])
    candidates = {m: pooled_wer(K.make_label(m, default)) for m in ("E1", "E2", "E3")}
    ok = {m: w for m, w in candidates.items() if w is not None}
    best = min(ok, key=ok.get) if ok else None
    print("pooled WER at default silence:", {m: pooled_wer(K.make_label(m, default)) for m in models}, "best of E1-E3:", best, flush=True)
    sweep_models = ["E0"] + ([best] if best else [])
    run_labels([K.make_label(m, ms) for m in sweep_models for ms in CFG["vad"]["min_silence_sweep_ms"]])
    run_labels([K.make_label(m, default, hotwords=True) for m in sweep_models if m in ("E0", "E1", "E2")])


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "child":
        sys.exit(child(sys.argv[2]))
    elif command == "run":
        run_labels(sys.argv[2:])
    elif command == "matrix":
        matrix()
    elif command == "summary":
        import asr_summary
        asr_summary.main()
    else:
        raise SystemExit(__doc__)
