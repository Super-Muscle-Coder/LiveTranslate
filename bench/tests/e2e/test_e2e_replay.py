"""Phép thử bật tay SAU E-006 (Việc 6): `bench run` thật với `engine replay` thật trên ba tệp test_wavs của Zipformer.

Bỏ qua mặc định. Bật: LT_E2E=1, LT_PACK_ARCHIVES_DIR=<thư mục gói zip của B-001>, LT_MODELS_DIR=<thư mục mô hình S-001>.
Bộ dữ liệu dựng trong thư mục tạm (kind 'calibration', đáp án null); âm thanh là tệp mẫu của nhà phát hành, không tạo mới.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = BENCH_DIR / "main.py"
PACKS = ("vad-silero-1.0.0.zip", "asr-vi-zipformer-1.0.0.zip", "mt-envit5-1.0.0.zip")
WAV_COUNT = 3
RUN_TIMEOUT_S = 1800

pytestmark = pytest.mark.e2e


def sample_wavs() -> list[Path]:
    models = os.environ.get("LT_MODELS_DIR")
    if not models:
        pytest.skip("đặt LT_MODELS_DIR")
    found = sorted(p for p in Path(models).rglob("*.wav") if p.parent.name == "test_wavs" and "zipformer" in str(p).lower())
    if len(found) < WAV_COUNT:
        pytest.skip("không đủ test_wavs của Zipformer")
    return found[:WAV_COUNT]


def test_bench_run_with_the_real_engine_emits_one_final_per_sample(tmp_path):
    packs = Path(os.environ["LT_PACK_ARCHIVES_DIR"])
    dataset = tmp_path / "dataset"
    (dataset / "audio").mkdir(parents=True)
    clips = []
    for number, wav in enumerate(sample_wavs(), 1):
        shutil.copyfile(wav, dataset / "audio" / f"w{number}.wav")
        import wave

        with wave.open(str(wav), "rb") as handle:
            duration = handle.getnframes() * 1000 // handle.getframerate()
        clips.append({
            "clip_id": f"w{number}", "speaker_id": "none", "split": "none", "language": "vi",
            "audio_file": f"audio/w{number}.wav", "duration_ms": duration, "reference_text": None,
            "reference_translation": None, "translation_target_lang": None, "terms": [], "expect_silence": False,
            "mic_label": None,
        })
    manifest = {"dataset_id": "e2e-samples", "kind": "calibration", "consent_ref": "vendor-sample-files", "clips": clips}
    (dataset / "dataset_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    order = {
        "dataset_dir": str(dataset), "clip_ids": [], "direction": {"source_lang": "vi", "target_lang": "en"},
        "tuning": {"asr_threads": 2, "mt_threads": 2, "partials_enabled": True, "partial_interval_min_ms": 300,
                   "partial_interval_max_ms": 1500},
        "engine_data_root": str(tmp_path / "engine_data"), "pack_archives": [str(packs / name) for name in PACKS],
        "cpu_core_limit": None, "repeat_count": 1, "out_dir": str(tmp_path / "out"), "label": "e2e-samples",
    }
    order_path = tmp_path / "order.json"
    order_path.write_text(json.dumps(order), encoding="utf-8")
    result = subprocess.run([sys.executable, str(MAIN_PY), "run", "--input", str(order_path)], capture_output=True,
                            text=True, encoding="utf-8", timeout=RUN_TIMEOUT_S)
    assert result.returncode == 0, (result.stdout, result.stderr)
    manifests = json.loads(result.stdout.splitlines()[-1])
    assert len(manifests) == 1
    run_dir = tmp_path / "out" / manifests[0]["run_id"]
    events = [json.loads(line) for line in (run_dir / manifests[0]["log_events_path"]).read_text(encoding="utf-8").splitlines()]
    assert sum(1 for e in events if e["event"] == "final_emitted") == WAV_COUNT
    assert manifests[0]["engine_version"] != "unknown"
    assert ";" not in manifests[0]["engine_version"]
