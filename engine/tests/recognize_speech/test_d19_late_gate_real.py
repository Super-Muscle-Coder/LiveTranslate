"""E-033 phần B (D19): bao nhiêu từ mất khi cổng làn mở MUỘN, tức lệnh `set_lane_gate` đến Δ ms sau khi người nói đã bắt đầu (VAD + nhận dạng THẬT).

Làn đang đóng cổng bỏ khối khi xử lý (`_process`: `if not self.gate_open: return`), nên mọi âm thanh trước lệnh mở bị bỏ, VAD và bộ đệm bắt đầu mới ở khối đầu sau khi mở.
Chỉ đo, không sửa mã sản phẩm. Chỉ chạy khi đặt cả hai biến:

    $env:LT_MODELS_DIR="E:\\LiveTranslate_models"; $env:LT_D19_MEASURE="1"
    engine\\.venv\\Scripts\\python -m pytest engine\\tests\\recognize_speech\\test_d19_late_gate_real.py -m models -s -q -p no:cacheprovider

Kiểu tham chiếu: cổng mở trước khi câu bắt đầu LEAD_MS (600 ms). Kiểu thử: cổng đóng, mở sau khi câu bắt đầu Δ ms (làm tròn tới khối 30 ms; ghi Δ thật).
Mốc "câu bắt đầu" là mẫu đầu tiên của tệp wav, ngay sau đoạn im LEAD_MS đệm. Câu thật lấy từ test_wavs (vi: 3 tệp zipformer; en: 5 tệp parakeet và moonshine).
Không ghi chữ ra đĩa: chỉ số từ, số câu chốt và mốc thời gian. Kết quả vào results/engine/e033_d19_measure.json (không ghi đè: có rồi thì test thất bại).
"""
from __future__ import annotations

import json
import os
import platform
import statistics
from datetime import datetime
from importlib import metadata
from pathlib import Path

import numpy as np
import pytest

from rs_support import CHUNK_MS, CHUNK_SAMPLES, SESSION_ID, chunk_payload
from test_gate_close_real import sentence_files
from test_real_models import MODELS_DIR, RealRun, begin_payload_real, packs, read_wav  # noqa: F401

pytestmark = [
    pytest.mark.models,
    pytest.mark.skipif(not MODELS_DIR or not Path(MODELS_DIR).is_dir(), reason="LT_MODELS_DIR is not set"),
    pytest.mark.skipif(os.environ.get("LT_D19_MEASURE") != "1", reason="opt-in measurement: set LT_D19_MEASURE=1"),
]

SPM = 16  # mẫu trên mili giây (16 kHz)
LEAD_MS = 600
TAIL_MS = 1500
DELTAS_MS = (100, 200, 300, 500, 800, 1200)
HALF_SENTENCE = 0.5
RESULT_PATH = Path(__file__).resolve().parents[3] / "results" / "engine" / "e033_d19_measure.json"
PLANS = (("vi", "zipformer", True), ("en", "parakeet", False))


def build_audio(wav: np.ndarray) -> np.ndarray:
    """LEAD_MS im lặng + câu + TAIL_MS im lặng, đệm số 0 cuối tới bội số khối."""
    body = np.concatenate([np.zeros(LEAD_MS * SPM, np.int16), wav, np.zeros(TAIL_MS * SPM, np.int16)])
    return np.concatenate([body, np.zeros(-len(body) % CHUNK_SAMPLES, np.int16)])


def run_case(packs, which: str, language: str, needs_punct: bool, audio: np.ndarray, open_chunk: int) -> dict:
    """Đưa audio vào một làn; cổng mở ở khối open_chunk (0 = mở từ đầu). Trả số từ, số câu chốt và mốc của câu chốt đầu so với lúc mở."""
    run = RealRun()
    assert run.router.begin_recognition(begin_payload_real(packs, which, language=language, needs_punctuation=needs_punct)) == (200, None)
    try:
        if open_chunk > 0:
            assert run.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": None}) == (200, None)
        for seq in range(len(audio) // CHUNK_SAMPLES):
            if seq == open_chunk and open_chunk > 0:
                assert run.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": 1}) == (200, None)
            code, body = run.router.accept_audio(chunk_payload(seq, audio[seq * CHUNK_SAMPLES:(seq + 1) * CHUNK_SAMPLES]))
            assert code == 200, body
    finally:
        assert run.router.end_recognition({"session_id": SESSION_ID, "lane_id": 1}) == (200, None)
    assert run.failures == []
    finals = run.finals
    open_ms = open_chunk * CHUNK_MS
    first = finals[0] if finals else None
    return {
        "words": sum(len(f["text"].split()) for f in finals),
        "finals": len(finals),
        "first_final_start_rel_open_ms": None if first is None else first["start_stream_ms"] - open_ms,
        "first_final_end_rel_open_ms": None if first is None else first["end_stream_ms"] - open_ms,
        "first_final_start_rel_speech_ms": None if first is None else first["start_stream_ms"] - LEAD_MS,
    }


def environment() -> dict:
    def version(name: str) -> str | None:
        try:
            return metadata.version(name)
        except metadata.PackageNotFoundError:
            return None

    return {
        "cpu": platform.processor(), "machine": platform.machine(), "os": platform.platform(), "python": platform.python_version(),
        "logical_cpus": os.cpu_count(), "sherpa_onnx": version("sherpa-onnx"), "numpy": version("numpy"),
        "onnxruntime": version("onnxruntime"), "note": "CPU only; dev machine, quiet; not a throttled simulation",
    }


def summarise(rows: list[dict]) -> list[dict]:
    out = []
    for language in sorted({r["language"] for r in rows}):
        for delta in sorted({r["delta_ms_requested"] for r in rows}):
            sel = [r for r in rows if r["language"] == language and r["delta_ms_requested"] == delta]
            lost = [r["words_lost"] for r in sel]
            frac = [r["words_lost"] / r["words_reference"] for r in sel if r["words_reference"] > 0]
            out.append({
                "language": language, "delta_ms_requested": delta, "n_sentences": len(sel),
                "words_lost_median": statistics.median(lost), "words_lost_max": max(lost),
                "lost_fraction_median": round(statistics.median(frac), 3), "lost_fraction_max": round(max(frac), 3),
                "finals_differs_from_reference": sum(1 for r in sel if r["finals"] != r["finals_reference"]),
            })
    return out


def test_late_gate_open_word_loss(packs):
    assert not RESULT_PATH.exists(), f"{RESULT_PATH} already exists: never overwrite a measurement"
    files = sentence_files()
    rows: list[dict] = []
    for language, which, punct in PLANS:
        for index, path in enumerate(files[language]):
            audio = build_audio(read_wav(path))
            reference = run_case(packs, which, language, punct, audio, 0)
            assert reference["finals"] >= 1 and reference["words"] >= 1, f"reference run produced no sentence for {language}{index}"
            for delta in DELTAS_MS:
                open_chunk = round((LEAD_MS + delta) / CHUNK_MS)
                test = run_case(packs, which, language, punct, audio, open_chunk)
                rows.append({
                    "language": language, "sentence_index": index, "speech_ms": len(read_wav(path)) // SPM,
                    "delta_ms_requested": delta, "delta_ms_actual": open_chunk * CHUNK_MS - LEAD_MS,
                    "words_reference": reference["words"], "words": test["words"], "words_lost": max(0, reference["words"] - test["words"]),
                    "finals_reference": reference["finals"], "finals": test["finals"],
                    "first_final_start_rel_open_ms": test["first_final_start_rel_open_ms"],
                    "first_final_end_rel_open_ms": test["first_final_end_rel_open_ms"],
                    "first_final_start_rel_speech_ms": test["first_final_start_rel_speech_ms"],
                    "reference_first_final_start_rel_speech_ms": reference["first_final_start_rel_speech_ms"],
                })
    summary = summarise(rows)
    at_300 = {s["language"]: s for s in summary if s["delta_ms_requested"] == 300}
    stop_rule = all(s["lost_fraction_median"] >= HALF_SENTENCE for s in at_300.values()) and len(at_300) == len({p[0] for p in PLANS})
    result = {
        "measured_at": datetime.now().astimezone().isoformat(timespec="seconds"), "lead_ms": LEAD_MS, "tail_ms": TAIL_MS,
        "deltas_ms": list(DELTAS_MS), "chunk_ms": CHUNK_MS, "environment": environment(), "rows": rows, "summary": summary,
        "stop_rule_delta_300_half_sentence_both_languages": stop_rule,
        "stop_rule_definition": "median lost fraction of words at delta 300 ms >= 0.5 in BOTH languages",
    }
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(RESULT_PATH, "x", encoding="utf-8") as handle:  # "x": không bao giờ ghi đè
        json.dump(result, handle, ensure_ascii=False, indent=1)
    for s in summary:
        print("D19", s)
    print("D19 stop rule (delta 300 loses half a sentence or more in both languages):", stop_rule)
