"""Đoạn hiệu chuẩn cho test đầu-cuối: bản sao đoạn của sản phẩm engine/calibration/cal_*.wav (do chủ dự án cung cấp, D-1a), KHÔNG tạo âm thanh mới (điều cấm 4).

Test dùng thư mục tạm riêng, không ghi vào engine/calibration/.
"""
from __future__ import annotations

import dataclasses
import shutil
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


PRODUCT_CALIBRATION_DIR = Path(__file__).resolve().parents[2] / "calibration"


def make_calibration_dir(models: str, out_dir: Path) -> Path:
    """D-3: bản sao đoạn hiệu chuẩn CỦA SẢN PHẨM (engine/calibration/cal_*.wav) vào thư mục tạm riêng, để assess đo đúng thứ người dùng sẽ đo
    và các ngưỡng theo ngôn ngữ của assess_machine áp đúng. Trước đây đoạn ghép từ test_wavs (câu đầu dài, finalize_ms 1000-1560 ms) làm máy chuẩn
    rơi xuống below_minimum và buộc test gặp lần đo lại. `models` giữ lại cho chữ ký cũ; ghép từ test_wavs vẫn có ở truncate_to_samples/splice."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ("cal_vi.wav", "cal_en.wav"):
        source = PRODUCT_CALIBRATION_DIR / name
        assert source.is_file(), source
        shutil.copyfile(source, out_dir / name)
    return out_dir


def context_with_calibration_dir(context, directory: Path):
    """EngineContext cùng event_log, chỉ đổi calibration_clips_dir (Main cố định nó ở engine/calibration/)."""
    config = dataclasses.replace(context.config, calibration_clips_dir=str(directory))
    return dataclasses.replace(context, config=config)
