"""Dụng cụ chung của test validate_dataset. Âm thanh là sóng sin TỔNG HỢP chỉ để kiểm mã, không phải giọng nói."""
from __future__ import annotations

import hashlib
import json
import math
import tomllib
import wave
from pathlib import Path

import numpy as np

from workflows.validate_dataset.adapters import DatasetFiles
from workflows.validate_dataset.entities import ValidateConfig
from workflows.validate_dataset.routers import ValidateDatasetRouter
from workflows.validate_dataset.services import ValidateDatasetService

BENCH_DIR = Path(__file__).resolve().parents[2]
SAMPLE_RATE = 8000
CLIP_MS = 200
# Chép từ scripts/dataset_tools/dt.py (CLIP_KEYS, MANIFEST_KEYS): test KHÔNG import dt.py.
DT_CLIP_KEYS = ("clip_id", "speaker_id", "split", "language", "audio_file", "duration_ms",
                "reference_text", "reference_translation", "translation_target_lang", "terms",
                "expect_silence", "mic_label")
DT_MANIFEST_KEYS = ("dataset_id", "kind", "consent_ref", "clips")


def load_config() -> ValidateConfig:
    with open(BENCH_DIR / "workflows" / "validate_dataset" / "configs.toml", "rb") as handle:
        return ValidateConfig.from_toml(tomllib.load(handle))


def make_router() -> ValidateDatasetRouter:
    return ValidateDatasetRouter(ValidateDatasetService(load_config(), DatasetFiles()))


def write_wav(path: Path, rate: int = SAMPLE_RATE, duration_ms: int = CLIP_MS, channels: int = 1, width: int = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = rate * duration_ms // 1000
    t = np.arange(count) / rate
    mono = (0.3 * 32767 * np.sin(2 * math.pi * 440 * t)).astype("<i2")
    data = np.repeat(mono, channels) if channels > 1 else mono
    if width == 1:
        data = ((data.astype(np.int32) >> 8) + 128).astype(np.uint8)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(channels)
        handle.setsampwidth(width)
        handle.setframerate(rate)
        handle.writeframes(data.tobytes())


def clip(clip_id: str = "c1", **overrides) -> dict:
    entry = {
        "clip_id": clip_id, "speaker_id": "spk01", "split": "selection", "language": "vi",
        "audio_file": f"audio/{clip_id}.wav", "duration_ms": CLIP_MS, "reference_text": "synthetic text",
        "reference_translation": None, "translation_target_lang": None, "terms": [], "expect_silence": False,
        "mic_label": None,
    }
    entry.update(overrides)
    assert tuple(entry) == DT_CLIP_KEYS
    return entry


def build(root: Path, clips: list[dict] | None = None, kind: str = "scripted_speech", write_audio: bool = True,
          **manifest_overrides) -> Path:
    directory = root / "ds"
    clips = [clip()] if clips is None else clips
    if write_audio:
        for entry in clips:
            relative = entry["audio_file"]
            if isinstance(relative, str) and relative.startswith("audio/"):
                write_wav(directory / relative)
    manifest = {"dataset_id": "ds-synthetic", "kind": kind, "consent_ref": "register:synthetic", "clips": clips}
    manifest.update(manifest_overrides)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "dataset_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return directory


def validate(directory: Path) -> dict:
    label, body = make_router().validate_cli({"dataset_dir": str(directory)})
    assert label == 200, body
    return body


def codes(report: dict) -> list[str]:
    return [issue["code"] for issue in report["issues"]]


def tree_hash(directory: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in directory.rglob("*") if p.is_file()):
        digest.update(str(path.relative_to(directory)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()
