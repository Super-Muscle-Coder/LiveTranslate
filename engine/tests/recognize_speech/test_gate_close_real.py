"""E-016: đóng cổng làn ở mọi khoảng im lặng d sau cuối tiếng nói phải chốt đúng một lần câu dở (VAD + nhận dạng THẬT).

Bật: $env:LT_MODELS_DIR="E:\\LiveTranslate_models"; engine\\.venv\\Scripts\\python -m pytest engine\\tests\\recognize_speech\\test_gate_close_real.py -m models -s
Câu thật lấy từ test_wavs của các mô hình (vi: 3 tệp zipformer; en: parakeet 0, moonshine-base 0 và 1, moonshine-tiny 0 và 1).
Không ghi chữ ra đĩa: chỉ in số lượng.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import numpy as np
import pytest

from rs_support import CHUNK_SAMPLES, SESSION_ID, chunk_payload, make_config
from test_real_models import (MODELS_DIR, PARA_DIR, ZIP_DIR, RealRun, begin_payload_real, packs,  # noqa: F401
                              read_wav)
from workflows.recognize_speech.adapters import SileroVad

pytestmark = [
    pytest.mark.models,
    pytest.mark.skipif(not MODELS_DIR or not Path(MODELS_DIR).is_dir(), reason="LT_MODELS_DIR is not set"),
]

SPM = 16
SWEEP_MS = tuple(int(x) for x in os.environ.get("E016_SWEEP", ",".join(str(v) for v in range(0, 301, 10))).split(","))
LEAD_MS = int(os.environ.get("E016_LEAD_MS", "600"))


def sentence_files() -> dict[str, list[Path]]:
    models = Path(MODELS_DIR)
    en = [models / PARA_DIR / "test_wavs" / "0.wav"]
    for name in ("moonshine_base_en_int8/sherpa-onnx-moonshine-base-en-int8", "moonshine_tiny_en_int8/sherpa-onnx-moonshine-tiny-en-int8"):
        en += [models / name / "test_wavs" / "0.wav", models / name / "test_wavs" / "1.wav"]
    vi = [models / ZIP_DIR / "test_wavs" / f"{i}.wav" for i in range(3)]
    return {"en": en, "vi": vi}


def build_audio(wav: np.ndarray, d_ms: int) -> np.ndarray:
    """LEAD_MS im lặng + câu + d_ms im lặng; số 0 đệm đặt ở đầu để d đúng chính xác ở cuối (bội số khối)."""
    tail = np.zeros(d_ms * SPM, np.int16)
    lead_len = LEAD_MS * SPM
    lead_len += -(lead_len + len(wav) + len(tail)) % CHUNK_SAMPLES
    return np.concatenate([np.zeros(lead_len, np.int16), wav, tail])


def run_with_close(packs, which: str, language: str, needs_punct: bool, audio: np.ndarray):
    """Đưa audio vào một làn, đóng cổng (không làn nào mở), kết thúc; trả (số câu chốt, danh sách final)."""
    run = RealRun()
    payload = begin_payload_real(packs, which, language=language, needs_punctuation=needs_punct,
                                 partials=os.environ.get("E016_PARTIALS") == "1")
    assert run.router.begin_recognition(payload) == (200, None)
    try:
        for seq in range(len(audio) // CHUNK_SAMPLES):
            code, body = run.router.accept_audio(chunk_payload(seq, audio[seq * CHUNK_SAMPLES:(seq + 1) * CHUNK_SAMPLES]))
            assert code == 200, body
        if os.environ.get("E016_PACED") == "1":
            time.sleep(float(os.environ.get("E016_PACE_S", "2.0")))  # luồng nền theo kịp trước khi lệnh đến (như thời gian thực)
        assert run.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": None}) == (200, None)
    finally:
        assert run.router.end_recognition({"session_id": SESSION_ID, "lane_id": 1}) == (200, None)
    assert run.failures == []
    return run.finals


def vad_state(packs, audio: np.ndarray) -> tuple[bool, int]:
    """Trạng thái VAD thật ngay sau audio: (is_speech, số đoạn hoàn tất chờ lấy). Chẩn đoán nguyên nhân."""
    config = make_config()
    vad = SileroVad.create(_pack_runtime(packs), ["silero_vad.onnx"], config)
    completed = 0
    for seq in range(len(audio) // CHUNK_SAMPLES):
        vad.accept(audio[seq * CHUNK_SAMPLES:(seq + 1) * CHUNK_SAMPLES].astype(np.float32) / 32768.0)
        # giống _advance: lấy đoạn hoàn tất trước rồi mới xét is_speech
        completed += len(vad.pop_completed())
    return vad.is_speech(), completed


def _pack_runtime(packs):
    from rs_support import pack_info
    from workflows.recognize_speech.entities import PackRuntimeInfo
    info = pack_info(packs["vad"], kind="vad", engine_type="silero_vad", pack_id="vad")
    info["directions"], info["languages"] = tuple(info["directions"]), tuple(info["languages"])
    return PackRuntimeInfo(**info)


def sweep(packs):
    """{(lang, file, d): (số câu chốt, cuối câu chót ms, cuối âm thanh thật ms)}; d = 1500 là đối chứng (im lặng đủ dài, đóng cổng muộn)."""
    files = sentence_files()
    plans = [("en", "parakeet", False), ("vi", "zipformer", True)]
    plans = [p for p in plans if p[0] in os.environ.get("E016_LANGS", "en,vi").split(",")]
    table: dict[tuple[str, int, int], tuple[int, int, int]] = {}
    for language, which, punct in plans:
        for index, path in enumerate(files[language]):
            wav = read_wav(path)
            for d in sorted(set(SWEEP_MS) | {1500}):
                audio_in = build_audio(wav, d)
                finals = run_with_close(packs, which, language, punct, audio_in)
                table[(language, index, d)] = (len(finals), max((f["end_stream_ms"] for f in finals), default=-1), len(audio_in) // SPM)
    return table


def test_gate_close_settles_the_open_sentence_at_every_silence(packs):
    table = sweep(packs)
    for (lang, i), _ in sorted({(l, i): 0 for (l, i, _d) in table}.items()):
        print(f"ROW {lang}{i}:", " ".join(f"{d}:{table[(lang, i, d)][0]}" for d in sorted(d for (l, ii, d) in table if l == lang and ii == i)))
    reference = {(l, i): n for (l, i, d), (n, _e, _r) in table.items() if d == 1500}
    wrong_count = sorted((l, i, d, n, reference[(l, i)]) for (l, i, d), (n, _e, _r) in table.items() if n != reference[(l, i)])
    past_audio = sorted((l, i, d, e - r) for (l, i, d), (_n, e, r) in table.items() if e > r)
    print("WRONG COUNT (lang, file, d, got, expected):", wrong_count)
    print("END PAST REAL AUDIO (lang, file, d, ms):", past_audio)
    assert wrong_count == [] and past_audio == []
