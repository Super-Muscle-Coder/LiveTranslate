"""Đoạn hiệu chuẩn cho test đầu-cuối: cắt từ test_wavs của nhà phát hành, KHÔNG tạo âm thanh mới (điều cấm 4).

engine/calibration/cal_*.wav thật do chủ dự án cung cấp (D-1a); test này dùng thư mục tạm riêng, không đụng engine/calibration/.
"""
from __future__ import annotations

import dataclasses
import wave
from pathlib import Path

from test_replay_e2e import EN_WAVS, VI_WAVS, splice

CLIP_SAMPLES = 160_000  # 10 s ở 16 kHz
VI_CLIP_SOURCES = ("0.wav", "1.wav")
EN_CLIP_SOURCES = ("0.wav",)


def truncate_to_samples(source: Path, out: Path, samples: int = CLIP_SAMPLES) -> Path:
    with wave.open(str(source)) as w:
        params = w.getparams()
        frames = w.readframes(min(samples, w.getnframes()))
    with wave.open(str(out), "wb") as w:
        w.setparams(params)
        w.writeframes(frames)
    return out


def make_calibration_dir(models: str, out_dir: Path) -> Path:
    """cal_vi.wav, cal_en.wav (tối đa 10 s) từ test_wavs: ghép như test replay rồi đọc 160 000 mẫu đầu."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, wav_dir, files in (("cal_vi.wav", VI_WAVS, VI_CLIP_SOURCES), ("cal_en.wav", EN_WAVS, EN_CLIP_SOURCES)):
        spliced = splice([Path(models) / wav_dir / f for f in files], out_dir / ("spliced_" + name))
        truncate_to_samples(spliced, out_dir / name)
        spliced.unlink()
    return out_dir


def context_with_calibration_dir(context, directory: Path):
    """EngineContext cùng event_log, chỉ đổi calibration_clips_dir (Main cố định nó ở engine/calibration/)."""
    config = dataclasses.replace(context.config, calibration_clips_dir=str(directory))
    return dataclasses.replace(context, config=config)
