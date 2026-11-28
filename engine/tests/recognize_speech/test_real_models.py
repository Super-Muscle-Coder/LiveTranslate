"""Test với mô hình thật (sherpa-onnx + Silero). Bỏ qua mặc định.

Bật: $env:LT_MODELS_DIR="E:\\LiveTranslate_models"; engine\\.venv\\Scripts\\python -m pytest engine\\tests\\recognize_speech\\test_real_models.py -m models -s
Thư mục gói dựng trong thư mục tạm của pytest theo bố cục chuẩn (liên kết cứng nếu cùng ổ, không thì chép); mô hình gốc chỉ đọc.
"""
from __future__ import annotations

import difflib
import os
import re
import shutil
import statistics
import wave
from pathlib import Path

import numpy as np
import pytest

from rs_support import (
    CHUNK_SAMPLES,
    SESSION_ID,
    FakeEventLog,
    chunk_payload,
    make_config,
    pack_info,
)
from workflows.recognize_speech.routers import RecognizeSpeechRouter

MODELS_DIR = os.environ.get("LT_MODELS_DIR")
pytestmark = [
    pytest.mark.models,
    pytest.mark.skipif(not MODELS_DIR or not Path(MODELS_DIR).is_dir(), reason="LT_MODELS_DIR is not set"),
]

SILERO_SRC = "silero_vad/silero_vad.onnx"
ZIP_DIR = "zipformer_vi_int8_2025_04_20/sherpa-onnx-zipformer-vi-int8-2025-04-20"
ZIP_FILES = {
    "encoder.onnx": "encoder-epoch-12-avg-8.int8.onnx",
    "decoder.onnx": "decoder-epoch-12-avg-8.onnx",
    "joiner.onnx": "joiner-epoch-12-avg-8.int8.onnx",
    "tokens.txt": "tokens.txt",
}
PARA_DIR = "parakeet_tdt_0.6b_v2_int8/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
PARA_FILES = {
    "encoder.onnx": "encoder.int8.onnx",
    "decoder.onnx": "decoder.int8.onnx",
    "joiner.onnx": "joiner.int8.onnx",
    "tokens.txt": "tokens.txt",
}
EXPECTED_ZIPFORMER = [
    "Rồi cũng hỗ trợ cho lâu lâu cũng cho gạo cho này kia.",
    "Những nơi đã khống chế được căn bệnh.",
    "Âm lượng tivi giảm.",
]
TOLERANCE_MS = 400
decode_times: dict[str, list[float]] = {}


def _place(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def _build_pack(root: Path, name: str, source_dir: Path, files: dict[str, str]) -> Path:
    directory = root / name
    for standard, original in files.items():
        _place(source_dir / original, directory / standard)
    return directory


@pytest.fixture(scope="session")
def packs(tmp_path_factory):
    root = tmp_path_factory.mktemp("real_packs")
    models = Path(MODELS_DIR)
    vad = root / "vad"
    _place(models / SILERO_SRC, vad / "silero_vad.onnx")
    return {
        "vad": vad,
        "zipformer": _build_pack(root, "zipformer", models / ZIP_DIR, ZIP_FILES),
        "parakeet": _build_pack(root, "parakeet", models / PARA_DIR, PARA_FILES),
        "zipformer_wavs": models / ZIP_DIR / "test_wavs",
        "parakeet_wavs": models / PARA_DIR / "test_wavs",
    }


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")


def begin_payload_real(packs, which: str, *, language, needs_punctuation, partials=False, pmin=300, pmax=800,
                       threads=2) -> dict:
    return {
        "session_id": SESSION_ID,
        "lane_id": 1,
        "language": language,
        "vad_pack": pack_info(packs["vad"], kind="vad", engine_type="silero_vad", pack_id="vad"),
        "asr_pack": pack_info(packs[which], kind="asr", engine_type="sherpa_offline_transducer",
                              commit_mode="segment_redecode", needs_punctuation=needs_punctuation,
                              languages=(language,), pack_id=which),
        "punct_pack": None,
        "tuning": {"asr_threads": threads, "mt_threads": 1, "partials_enabled": partials,
                   "partial_interval_min_ms": pmin, "partial_interval_max_ms": pmax},
        "log_text": False,
    }


class RealRun:
    def __init__(self, cache_max=2, **cfg):
        self.log = FakeEventLog()
        self.partials, self.finals, self.failures = [], [], []
        config = make_config(accept_block_timeout_ms=120_000, model_cache_max=cache_max, **cfg)
        self.router = RecognizeSpeechRouter(config, self.log, self.partials.append, self.finals.append, self.failures.append)

    def run(self, payload: dict, samples: np.ndarray) -> None:
        assert self.router.begin_recognition(payload) == (200, None)
        try:
            for seq in range(len(samples) // CHUNK_SAMPLES):
                code, body = self.router.accept_audio(
                    chunk_payload(seq, samples[seq * CHUNK_SAMPLES:(seq + 1) * CHUNK_SAMPLES]))
                assert code == 200, body
        finally:
            assert self.router.end_recognition({"session_id": SESSION_ID, "lane_id": 1}) == (200, None)
        assert self.failures == []

    def decode_ms(self) -> list[float]:
        # contract 2.0.0: detail = 'decode_ms=<x.y>;lane=<n>'
        pattern = re.compile(r"^decode_ms=(\d+(?:\.\d+)?);lane=(\d+)$")
        matches = [pattern.match(e["detail"]) for e in self.log.of("final_emitted")]
        assert all(matches), [e["detail"] for e in self.log.of("final_emitted")]
        return [float(m.group(1)) for m in matches]


def join_with_silence(wavs: list[np.ndarray]) -> tuple[np.ndarray, list[tuple[int, int]]]:
    silence = np.zeros(16000, np.int16)
    parts, spans, position = [], [], 0
    for wav in wavs:
        parts += [wav, silence]
        spans.append((position * 1000 // 16000, (position + len(wav)) * 1000 // 16000))
        position += len(wav) + len(silence)
    samples = np.concatenate(parts)
    padded = -len(samples) % CHUNK_SAMPLES
    return np.concatenate([samples, np.zeros(padded, np.int16)]), spans


def test_zipformer_three_sentences(packs):
    wavs = [read_wav(packs["zipformer_wavs"] / f"{i}.wav") for i in range(3)]
    samples, spans = join_with_silence(wavs)
    run = RealRun()
    run.run(begin_payload_real(packs, "zipformer", language="vi", needs_punctuation=True), samples)
    texts = [f["text"] for f in run.finals]
    print("ZIPFORMER FINALS:", [(f["segment_id"], f["start_stream_ms"], f["end_stream_ms"], f["text"]) for f in run.finals])
    assert texts == EXPECTED_ZIPFORMER
    assert [f["segment_id"] for f in run.finals] == [1, 2, 3] and not any(f["forced_cut"] for f in run.finals)
    for final, (start, end) in zip(run.finals, spans):
        assert abs(final["start_stream_ms"] - start) <= TOLERANCE_MS, (final, start)
        assert abs(final["end_stream_ms"] - end) <= TOLERANCE_MS, (final, end)
    assert run.partials == []
    decode_times["zipformer"] = run.decode_ms()


def test_zipformer_partials_on_the_longest_sentence(packs):
    wav = read_wav(packs["zipformer_wavs"] / "0.wav")
    samples, _ = join_with_silence([wav])
    run = RealRun()
    run.run(begin_payload_real(packs, "zipformer", language="vi", needs_punctuation=True, partials=True,
                               pmin=300, pmax=800), samples)
    print("ZIPFORMER PARTIALS:", [(p["update_index"], p["stable_prefix_chars"], p["text"]) for p in run.partials])
    assert len(run.finals) == 1 and run.partials
    assert {p["segment_id"] for p in run.partials} == {run.finals[0]["segment_id"]}
    assert [p["update_index"] for p in run.partials] == list(range(1, len(run.partials) + 1))
    last = run.partials[-1]["text"]
    final = run.finals[0]["text"]
    ratio = difflib.SequenceMatcher(None, last.lower(), final.lower()[:len(last)]).ratio()
    assert ratio >= 0.7, (last, final, ratio)
    assert all(not p["text"].endswith(".") for p in run.partials)


def test_parakeet_one_sentence_keeps_model_punctuation(packs):
    wav = read_wav(packs["parakeet_wavs"] / "0.wav")
    samples, _ = join_with_silence([wav])
    run = RealRun()
    run.run(begin_payload_real(packs, "parakeet", language="en", needs_punctuation=False), samples)
    print("PARAKEET FINALS:", [(f["start_stream_ms"], f["end_stream_ms"], f["text"]) for f in run.finals])
    assert run.finals and run.finals[0]["text"].startswith("Well, I don't wish to see it any more")
    assert any("," in f["text"] for f in run.finals)
    decode_times["parakeet"] = run.decode_ms()


def test_loading_zipformer_parakeet_zipformer_in_one_process_survives(packs):
    run = RealRun(cache_max=1)  # cache 1 mô hình: mỗi lần đổi gói là nạp lại thật
    silence = np.zeros(CHUNK_SAMPLES * 10, np.int16)
    for which, language in (("zipformer", "vi"), ("parakeet", "en"), ("zipformer", "vi")):
        run.run(begin_payload_real(packs, which, language=language, needs_punctuation=False), silence)
    loaded = run.log.of("pack_loaded")
    assert [e["detail"] for e in loaded] == ["zipformer@1", "parakeet@1", "zipformer@1"]


def test_report_reference_decode_times():
    for name, values in sorted(decode_times.items()):
        if values:
            print(f"REFERENCE decode_ms median {name}: {statistics.median(values):.1f} over {len(values)} sentences "
                  f"(not an official measurement: no core limit, no background load)")
