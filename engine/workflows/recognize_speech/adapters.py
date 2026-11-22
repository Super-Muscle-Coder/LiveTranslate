from __future__ import annotations

import os
import time
import tomllib
from pathlib import Path

import numpy as np

from .entities import (
    ENGINE_SILERO_VAD,
    PackInvalid,
    PackRuntimeInfo,
    RecognizeSpeechConfig,
)

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
# model_type="" bắt sherpa-onnx tự nhận loại mô hình từ metadata. Mặc định của thư viện là 'transducer',
# làm mô hình NeMo hủy cả tiến trình ở C++ (không bắt được). Không bao giờ bỏ đối số này.
AUTO_MODEL_TYPE = ""
# Vai trò tệp của mô hình transducer, nhận biết theo phần tên (stem) trong pack_file_layouts.
TRANSDUCER_ROLES = ("encoder", "decoder", "joiner", "tokens")


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SystemClock:
    """Đồng hồ đơn điệu (quy ước 7)."""

    def now(self) -> float:
        return time.monotonic()


def _sherpa_onnx():
    # Import lười: test không cần mô hình vẫn chạy được, và thiếu thư viện không làm sập việc import module.
    import sherpa_onnx

    return sherpa_onnx


def _role_paths(files_dir: str, required_files: list[str], roles: tuple[str, ...]) -> dict[str, str]:
    paths = {}
    for role in roles:
        match = next((name for name in required_files if Path(name).stem == role), None)
        if match is None:
            raise PackInvalid(f"layout has no {role} file")
        paths[role] = os.path.join(files_dir, match)
    return paths


class SherpaOfflineTransducer:
    """Bộ nhận dạng theo đoạn: decode(mẫu float32 16 kHz) -> chữ thô của mô hình."""

    def __init__(self, recognizer, sample_rate_hz: int):
        self._recognizer = recognizer
        self._sample_rate_hz = sample_rate_hz

    @classmethod
    def load(cls, pack: PackRuntimeInfo, required_files: list[str], num_threads: int,
             config: RecognizeSpeechConfig) -> "SherpaOfflineTransducer":
        paths = _role_paths(pack.files_dir, required_files, TRANSDUCER_ROLES)
        recognizer = _sherpa_onnx().OfflineRecognizer.from_transducer(
            encoder=paths["encoder"],
            decoder=paths["decoder"],
            joiner=paths["joiner"],
            tokens=paths["tokens"],
            num_threads=num_threads,
            sample_rate=config.sample_rate_hz,
            decoding_method=config.decoding_method,
            model_type=AUTO_MODEL_TYPE,
        )
        return cls(recognizer, config.sample_rate_hz)

    def decode(self, samples: np.ndarray) -> str:
        stream = self._recognizer.create_stream()
        stream.accept_waveform(self._sample_rate_hz, samples)
        self._recognizer.decode_stream(stream)
        return stream.result.text


class SileroVad:
    """Bọc VoiceActivityDetector của sherpa-onnx; vị trí là chỉ số mẫu tính từ mẫu đầu tiên được đưa vào."""

    def __init__(self, detector):
        self._detector = detector

    @classmethod
    def create(cls, pack: PackRuntimeInfo, required_files: list[str], config: RecognizeSpeechConfig) -> "SileroVad":
        if pack.engine_type != ENGINE_SILERO_VAD:
            raise PackInvalid("engine_type not supported by this engine")
        model = os.path.join(pack.files_dir, required_files[0])
        sherpa = _sherpa_onnx()
        silero = sherpa.SileroVadModelConfig(
            model=model,
            threshold=config.vad_threshold,
            min_silence_duration=config.vad_min_silence_ms / 1000,
            min_speech_duration=config.vad_min_speech_ms / 1000,
            max_speech_duration=config.vad_max_speech_ms / 1000,
            window_size=config.vad_window_size,
        )
        vad_config = sherpa.VadModelConfig(silero_vad=silero, sample_rate=config.sample_rate_hz, num_threads=config.vad_threads)
        return cls(sherpa.VoiceActivityDetector(vad_config, buffer_size_in_seconds=config.vad_buffer_seconds))

    def accept(self, samples: np.ndarray) -> None:
        self._detector.accept_waveform(samples)

    def is_speech(self) -> bool:
        return bool(self._detector.is_speech_detected())

    def current_start(self) -> int | None:
        start = self._detector.current_segment.start
        return start if start >= 0 else None

    def pop_completed(self) -> list[tuple[int, int]]:
        completed = []
        while not self._detector.empty():
            front = self._detector.front
            completed.append((front.start, front.start + len(front.samples)))
            self._detector.pop()
        return completed

    def flush(self) -> None:
        self._detector.flush()


class OnnxPunctuator:
    """Mô hình dấu câu (engine_type onnx_token_classifier): phiên onnxruntime (CPU) + tokenizers. E-026: chỉ NẠP; chưa có phép chạy (ghép câu là E-027).

    Không import torch hay huggingface_hub; tokenizers đọc thẳng tokenizer.json của gói."""

    def __init__(self, session, tokenizer, num_threads: int):
        self.session = session
        self.tokenizer = tokenizer
        self.num_threads = num_threads

    @classmethod
    def load(cls, pack: PackRuntimeInfo, required_files: list[str], num_threads: int,
             config: RecognizeSpeechConfig) -> "OnnxPunctuator":
        paths = {}
        for role in ("model", "tokenizer"):
            match = next((name for name in required_files if Path(name).stem == role), None)
            if match is None:
                raise PackInvalid(f"layout has no {role} file")
            paths[role] = os.path.join(pack.files_dir, match)
        import onnxruntime
        import tokenizers

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = num_threads
        options.inter_op_num_threads = 1
        session = onnxruntime.InferenceSession(paths["model"], sess_options=options, providers=["CPUExecutionProvider"])
        return cls(session, tokenizers.Tokenizer.from_file(paths["tokenizer"]), num_threads)


def missing_files(files_dir: str, required_files: list[str]) -> list[str]:
    """Tên các tệp bắt buộc chưa có trong thư mục gói (chỉ tên tệp, không đường dẫn đầy đủ)."""
    return [name for name in required_files if not os.path.isfile(os.path.join(files_dir, name))]
