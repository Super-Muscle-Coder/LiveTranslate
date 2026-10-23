"""Đầu-cuối thật: `engine replay` trong tiến trình con trên test_wavs của nhà phát hành (không có âm thanh mô phỏng).

Bật bằng:  $env:LT_PACKS_DIR="E:\\LiveTranslate_models\\packs"; $env:LT_MODELS_DIR="E:\\LiveTranslate_models"
           engine\\.venv\\Scripts\\python -m pytest engine\\tests\\e2e -m e2e -s -q
WAV ghép nằm trong thư mục tạm của pytest và bị xóa sau mỗi test.
"""
from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import wave
from pathlib import Path

import pytest

pytestmark = pytest.mark.e2e

ENGINE_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = ENGINE_DIR / "main.py"
PACKS = ("vad-silero", "asr-vi-zipformer", "asr-en-parakeet", "mt-envit5")
VI_WAVS = "zipformer_vi_int8_2025_04_20/sherpa-onnx-zipformer-vi-int8-2025-04-20/test_wavs"
EN_WAVS = "parakeet_tdt_0.6b_v2_int8/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8/test_wavs"
VI_SENTENCES = [
    "Rồi cũng hỗ trợ cho lâu lâu cũng cho gạo cho này kia.",
    "Những nơi đã khống chế được căn bệnh.",
    "Âm lượng tivi giảm.",
]
TUNING = {"asr_threads": 1, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500}
LEAD_SILENCE_S, GAP_SILENCE_S = 1, 2


def run_engine(data_root: Path, *args: str, timeout: float = 900) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    return subprocess.run(
        [sys.executable, str(MAIN_PY), "--mode", "cli", "--data-root", str(data_root), *args],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=timeout,
    )


def one_json_line(result: subprocess.CompletedProcess) -> dict:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"stdout={result.stdout!r} stderr={result.stderr[-2000:]!r}"
    return json.loads(lines[0])


@pytest.fixture(scope="module")
def data_root(e2e_dirs, tmp_path_factory) -> Path:
    packs_dir, _ = e2e_dirs
    root = tmp_path_factory.mktemp("e2e") / "data_root"
    for pack in PACKS:
        archive = Path(packs_dir) / f"{pack}-1.0.0.zip"
        assert archive.is_file(), archive
        result = run_engine(root, "import-pack", "--archive_path", str(archive))
        assert result.returncode == 0, result.stdout + result.stderr[-2000:]
    return root


def splice(sources: list[Path], out: Path) -> Path:
    """1 s lặng + từng tệp cách nhau 2 s lặng (lặng bằng số 0); mọi tệp cùng tần số, 1 kênh, 16 bit."""
    with wave.open(str(sources[0])) as first:
        rate, channels, width = first.getframerate(), first.getnchannels(), first.getsampwidth()
    assert (channels, width) == (1, 2)
    silence = lambda seconds: bytes(int(rate * seconds) * channels * width)  # noqa: E731
    frames = silence(LEAD_SILENCE_S)
    for source in sources:
        with wave.open(str(source)) as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (rate, channels, width)
            frames += w.readframes(w.getnframes()) + silence(GAP_SILENCE_S)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(frames)
    return out


def replay(data_root: Path, wav: Path, tmp_path: Path, direction: dict, log_text: bool, realtime_factor: float = 1.0):
    request = {
        "source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(wav), "realtime_factor": realtime_factor},
        "direction": direction, "log_text": log_text, "tuning": TUNING,
    }
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    try:
        result = run_engine(data_root, "replay", "--input", str(path))
    finally:
        wav.unlink(missing_ok=True)
    assert result.returncode == 0, result.stdout + result.stderr[-3000:]
    summary = one_json_line(result)
    events = [json.loads(line) for line in Path(summary["log_path"]).read_text(encoding="utf-8").splitlines()]
    print("\nsession_summary:", json.dumps(summary, ensure_ascii=True))
    return summary, events


def vi_wavs(models: str) -> list[Path]:
    return [Path(models) / VI_WAVS / f"{n}.wav" for n in (0, 1, 2)]


def of(events: list[dict], event: str) -> list[dict]:
    return [e for e in events if e["event"] == event]


def test_vi_to_en_realtime_with_text_logged(e2e_dirs, data_root, tmp_path):
    summary, events = replay(data_root, splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav"), tmp_path, {"source_lang": "vi", "target_lang": "en"}, True)
    assert (summary["ended_reason"], summary["error_code"]) == ("source_ended", None)
    assert summary["final_segment_count"] == 3 and summary["translated_segment_count"] == 3
    assert summary["chunks_dropped"] == 0 and summary["audio_duration_ms"] > 0
    start = of(events, "session_start")
    assert len(start) == 1 and start[0]["detail"].startswith("engine_version=")
    finals, dones = of(events, "final_emitted"), of(events, "translate_done")
    assert len(finals) == 3 and len(dones) == 3
    assert [e["text"] for e in finals] == VI_SENTENCES
    assert all(e["text"] for e in dones)
    sent = of(events, "message_sent")
    assert sorted(e["count"] for e in sent) == list(range(1, len(sent) + 1))   # seq liên tục
    kinds = [e["detail"] for e in sent]
    assert kinds.count("source_final") == 3 and kinds.count("translation") == 3
    assert kinds.count("source_partial") == len(of(events, "partial_emitted"))
    assert "notice:session_ready" in kinds and "notice:source_ended" in kinds
    assert all(e["text"] for e in sent if e["detail"] in ("source_final", "translation"))
    assert [e["event"] for e in events][-1] == "session_end"
    assert of(events, "session_end")[0]["detail"] == "ended_reason=source_ended"

    # Số tham khảo (máy phát triển, không giới hạn nhân, không tải nền): KHÔNG phải số đo chính thức.
    finalize = [e["value_ms"] for e in finals]
    translate = [e["value_ms"] for e in dones]
    sent_translation = {e["segment_id"]: e["mono_ms"] for e in sent if e["detail"] == "translation"}
    end_to_end = [sent_translation[f["segment_id"]] - f["mono_ms"] + f["value_ms"] for f in finals]
    print("final_emitted.value_ms  median/max:", statistics.median(finalize), max(finalize))
    print("translate_done.value_ms median/max:", statistics.median(translate), max(translate))
    print("dứt câu -> bản dịch trong engine median/max:", statistics.median(end_to_end), max(end_to_end))
    print("per-sentence:", [(round(a), round(b), round(c)) for a, b, c in zip(finalize, translate, end_to_end)])


def test_vi_to_vi_is_subtitle_only(e2e_dirs, data_root, tmp_path):
    summary, events = replay(data_root, splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav"), tmp_path, {"source_lang": "vi", "target_lang": "vi"}, True, 2.0)
    assert (summary["ended_reason"], summary["translated_segment_count"], summary["final_segment_count"]) == ("source_ended", 0, 3)
    assert of(events, "translate_done") == [] and not [e for e in events if e["stage"] == "mt"]
    assert "mt=none" in of(events, "session_start")[0]["detail"]
    assert "translation" not in [e["detail"] for e in of(events, "message_sent")]
    assert [e["text"] for e in of(events, "final_emitted")] == VI_SENTENCES


def test_text_is_not_logged_when_log_text_is_false(e2e_dirs, data_root, tmp_path):
    summary, events = replay(data_root, splice(vi_wavs(e2e_dirs[1]), tmp_path / "in.wav"), tmp_path, {"source_lang": "vi", "target_lang": "en"}, False, 2.0)
    assert summary["final_segment_count"] == 3 and summary["translated_segment_count"] == 3
    assert events and all(e["text"] is None for e in events)
    assert len(of(events, "message_sent")) > 6


def test_en_to_vi_with_parakeet(e2e_dirs, data_root, tmp_path):
    wav = splice([Path(e2e_dirs[1]) / EN_WAVS / "0.wav"], tmp_path / "in.wav")
    summary, events = replay(data_root, wav, tmp_path, {"source_lang": "en", "target_lang": "vi"}, True, 2.0)
    # Plan E-006 viết "một câu chốt"; 0.wav của Parakeet có hai câu (E-004 cũng ghi hai câu): đo được 2 câu chốt, 2 bản dịch.
    assert summary["ended_reason"] == "source_ended" and summary["final_segment_count"] >= 1
    assert summary["translated_segment_count"] == summary["final_segment_count"]
    finals = of(events, "final_emitted")
    assert finals[0]["text"].startswith("Well, I don't wish to see it any more")
    assert len(of(events, "translate_done")) == len(finals) and all(e["text"] for e in of(events, "translate_done"))
