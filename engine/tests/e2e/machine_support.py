"""Đoạn hiệu chuẩn cho test đầu-cuối: cắt từ test_wavs của nhà phát hành, KHÔNG tạo âm thanh mới (điều cấm 4).

engine/calibration/cal_*.wav thật do chủ dự án cung cấp (D-1a); test này dùng thư mục tạm riêng, không đụng engine/calibration/.
"""
from __future__ import annotations

import dataclasses
import wave
from pathlib import Path

from test_replay_e2e import EN_WAVS, VI_WAVS, splice

# K3 (E-009): mỗi đoạn phải cho >= 3 câu chốt; test_wavs của nhà phát hành không có đoạn 10 s đủ ba câu nên cho phép tới 15 s (đổi độ dài đoạn,
# KHÔNG đổi ngưỡng số câu). Tiếng Anh: Parakeet 0.wav (hai câu) + moonshine-base 0.wav (lời nói tiếng Anh thật của nhà phát hành khác).
CLIP_SAMPLES = 240_000  # 15 s ở 16 kHz
MOONSHINE_EN_WAVS = "moonshine_base_en_int8/sherpa-onnx-moonshine-base-en-int8/test_wavs"
VI_CLIP_SOURCES = tuple(f"{VI_WAVS}/{n}.wav" for n in (0, 1, 2))
EN_CLIP_SOURCES = (f"{EN_WAVS}/0.wav", f"{MOONSHINE_EN_WAVS}/0.wav")


def truncate_to_samples(source: Path, out: Path, samples: int = CLIP_SAMPLES) -> Path:
    with wave.open(str(source)) as w:
        params = w.getparams()
        frames = w.readframes(min(samples, w.getnframes()))
    with wave.open(str(out), "wb") as w:
        w.setparams(params)
        w.writeframes(frames)
    return out


def make_calibration_dir(models: str, out_dir: Path) -> Path:
    """cal_vi.wav, cal_en.wav (tối đa 15 s) từ test_wavs: ghép như test replay rồi đọc CLIP_SAMPLES mẫu đầu."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, files in (("cal_vi.wav", VI_CLIP_SOURCES), ("cal_en.wav", EN_CLIP_SOURCES)):
        spliced = splice([Path(models) / f for f in files], out_dir / ("spliced_" + name))
        truncate_to_samples(spliced, out_dir / name)
        spliced.unlink()
    return out_dir


def context_with_calibration_dir(context, directory: Path):
    """EngineContext cùng event_log, chỉ đổi calibration_clips_dir (Main cố định nó ở engine/calibration/)."""
    config = dataclasses.replace(context.config, calibration_clips_dir=str(directory))
    return dataclasses.replace(context, config=config)
