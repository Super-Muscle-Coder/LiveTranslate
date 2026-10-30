"""Dụng cụ chung của test run_replay: bộ dữ liệu tổng hợp (sóng sin, KHÔNG phải giọng nói), engine giả, dựng Services."""
from __future__ import annotations

import dataclasses
import json
import math
import sys
import tomllib
import wave
from pathlib import Path

import numpy as np

BENCH_DIR = Path(__file__).resolve().parents[2]
FAKE_ENGINE = Path(__file__).resolve().parent / "fakes" / "fake_engine.py"

from workflows.run_replay.adapters import ClipAudioStore, Clock, EngineRunner, RunFiles  # noqa: E402
from workflows.run_replay.entities import RunReplayConfig  # noqa: E402
from workflows.run_replay.routers import RunReplayRouter  # noqa: E402
from workflows.run_replay.services import RunReplayService  # noqa: E402

CLIP_KEYS = ("clip_id", "speaker_id", "split", "language", "audio_file", "duration_ms", "reference_text",
             "reference_translation", "translation_target_lang", "terms", "expect_silence", "mic_label")
TONE_AMPLITUDE = 0.5
DIRECTION = {"source_lang": "vi", "target_lang": "en"}
TUNING = {"asr_threads": 1, "mt_threads": 1, "partials_enabled": True, "partial_interval_min_ms": 300,
          "partial_interval_max_ms": 1500}
# Cấu hình test: rút ngắn khoảng lặng và chu kỳ lấy mẫu để test nhanh; mọi giá trị khác là của configs.toml.
FAST = {"lead_silence_ms": 200, "gap_ms": 400, "sample_interval_ms": 100, "affinity_settle_ms": 300}


def load_config(**overrides) -> RunReplayConfig:
    with open(BENCH_DIR / "workflows" / "run_replay" / "configs.toml", "rb") as handle:
        raw = tomllib.load(handle)
    with open(BENCH_DIR / "configs" / "shared_values.toml", "rb") as handle:
        audio_format = tomllib.load(handle)["audio_pcm_format"]
    return dataclasses.replace(RunReplayConfig.from_toml(raw, audio_format), **overrides)


def write_tone_wav(path: Path, rate_hz: int, duration_ms: int, freq_hz: float = 440.0) -> None:
    """Âm thanh TỔNG HỢP chỉ để kiểm mã (độ dài, vị trí, định dạng); không phải giọng nói."""
    t = np.arange(rate_hz * duration_ms // 1000) / rate_hz
    samples = (TONE_AMPLITUDE * 32767 * np.sin(2 * math.pi * freq_hz * t)).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate_hz)
        handle.writeframes(samples.tobytes())


def clip_entry(clip_id: str, audio_file: str, duration_ms: int, **overrides) -> dict:
    entry = {
        "clip_id": clip_id, "speaker_id": "synthetic-speaker", "split": "selection", "language": "vi",
        "audio_file": audio_file, "duration_ms": duration_ms, "reference_text": None, "reference_translation": None,
        "translation_target_lang": None, "terms": [], "expect_silence": False, "mic_label": None,
    }
    entry.update(overrides)
    assert tuple(entry) == CLIP_KEYS
    return entry


def make_dataset(root: Path, specs: list[tuple[str, int, int]] | None = None, dataset_id: str = "synthetic-set") -> Path:
    """`specs`: (clip_id, tần số lấy mẫu, độ dài ms). Mặc định hai đoạn: 16 kHz 600 ms và 8 kHz 500 ms."""
    specs = specs or [("synthetic-a", 16000, 600), ("synthetic-b", 8000, 500)]
    directory = root / "dataset"
    clips = []
    for number, (clip_id, rate, duration) in enumerate(specs):
        write_tone_wav(directory / "audio" / f"{clip_id}.wav", rate, duration, 440.0 + 220.0 * number)
        clips.append(clip_entry(clip_id, f"audio/{clip_id}.wav", duration))
    manifest = {"dataset_id": dataset_id, "kind": "calibration", "consent_ref": "synthetic-consent", "clips": clips}
    (directory / "dataset_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return directory


class ListNotifier:
    def __init__(self) -> None:
        self.notes: list[str] = []

    def note(self, message: str) -> None:
        self.notes.append(message)


class Stack:
    def __init__(self, service: RunReplayService, router: RunReplayRouter, notifier: ListNotifier,
                 config: RunReplayConfig, root: Path) -> None:
        self.service, self.router, self.notifier, self.config, self.root = service, router, notifier, config, root

    def order(self, dataset: Path, **overrides) -> dict:
        order = {
            "dataset_dir": str(dataset), "clip_ids": [], "direction": dict(DIRECTION), "tuning": dict(TUNING),
            "engine_data_root": str(self.root / "engine_data"), "pack_archives": [], "cpu_core_limit": None,
            "repeat_count": 1, "out_dir": str(self.root / "out"), "label": "synthetic-cfg",
        }
        order.update(overrides)
        return order


def make_stack(root: Path, command: list[str] | None = None, browsers=None, **config_overrides) -> Stack:
    config = load_config(**{**FAST, **config_overrides})
    clock = Clock()
    runner = EngineRunner(command or [sys.executable, str(FAKE_ENGINE)], clock)
    notifier = ListNotifier()
    service = RunReplayService(config, RunFiles(), ClipAudioStore(), runner, clock, notifier, browsers)
    return Stack(service, RunReplayRouter(service, config), notifier, config, root)


def read_calls(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def argument_after(argv: list[str], flag: str) -> str:
    return argv[argv.index(flag) + 1]


def wav_spans(path: Path, threshold: int = 1000, merge_gap_ms: int = 200) -> list[tuple[float, float]]:
    """Các khoảng (ms) có biên độ vượt ngưỡng trong WAV, đọc lại độc lập với mã bench."""
    with wave.open(str(path), "rb") as handle:
        rate = handle.getframerate()
        samples = np.frombuffer(handle.readframes(handle.getnframes()), dtype="<i2")
    loud = np.nonzero(np.abs(samples) > threshold)[0]
    spans: list[list[float]] = []
    for index in loud:
        ms = index * 1000 / rate
        if spans and ms - spans[-1][1] <= merge_gap_ms:
            spans[-1][1] = ms
        else:
            spans.append([ms, ms])
    return [(a, b) for a, b in spans]
