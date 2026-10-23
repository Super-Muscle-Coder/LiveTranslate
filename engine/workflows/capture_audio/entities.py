from __future__ import annotations

from dataclasses import dataclass

BYTES_PER_SAMPLE = {"int16_le": 2}

# Khóa đúng như object_keys của hợp đồng (data_schema): audio_chunk, capture_notice, capture_report.
AUDIO_CHUNK_KEYS = ("session_id", "seq", "stream_ms", "pcm")
CAPTURE_NOTICE_KEYS = ("session_id", "code", "detail", "stream_ms")
CAPTURE_REPORT_KEYS = ("session_id", "chunks_total", "chunks_dropped", "native_sample_rate")
CAPTURE_START_KEYS = ("session_id", "source")
CAPTURE_STOP_KEYS = ("session_id",)
AUDIO_SOURCE_KEYS = ("kind", "device_name", "host_api", "file_path", "realtime_factor")

SOURCE_MICROPHONE = "microphone"
SOURCE_FILE = "file"


class CaptureConflict(Exception):
    """Đã có một lần thu (đang chạy hoặc đã hết, chưa stop_capture)."""


class CaptureNotFound(Exception):
    """session_id không khớp lần thu hiện có."""


class DeviceUnavailable(Exception):
    """Không mở được thiết bị thu hoặc tệp âm thanh; reason là lý do ngắn, không chứa đường dẫn đầy đủ."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class DeviceInfo:
    index: int
    name: str
    host_api: str
    max_input_channels: int
    default_samplerate: float
    is_default: bool


@dataclass(frozen=True)
class CaptureAudioConfig:
    # Giá trị ranh giới (shared_values.audio_pcm_format).
    sample_rate_hz: int
    channels: int
    sample_format: str
    chunk_ms: int
    # Giá trị nội bộ (configs.toml).
    queue_max_blocks: int
    queue_poll_ms: int
    reopen_interval_ms: int
    stop_join_timeout_ms: int
    digital_silence_notice_ms: int
    dropped_notice_min_interval_ms: int
    drop_log_interval_ms: int
    low_quality_native_rate_hz: int
    resampler_quality: str
    callback_block_ms: int
    mono_fallback_max_channels: int
    session_id_pattern: str

    @classmethod
    def from_values(cls, boundary: dict, internal: dict) -> "CaptureAudioConfig":
        values = {**internal, **{k: boundary[k] for k in ("sample_rate_hz", "channels", "sample_format", "chunk_ms")}}
        config = cls(**values)
        if config.channels != 1:
            raise ValueError("capture_audio only produces one channel")
        if config.sample_format not in BYTES_PER_SAMPLE:
            raise ValueError(f"unsupported sample_format: {config.sample_format}")
        if config.chunk_ms <= 0 or config.sample_rate_hz * config.chunk_ms % 1000:
            raise ValueError("chunk_ms must give a whole number of samples")
        return config

    @property
    def samples_per_chunk(self) -> int:
        return self.sample_rate_hz * self.chunk_ms // 1000

    @property
    def chunk_bytes(self) -> int:
        return self.samples_per_chunk * self.channels * BYTES_PER_SAMPLE[self.sample_format]


def make_chunk(session_id: str, seq: int, chunk_ms: int, pcm: bytes) -> dict:
    return {"session_id": session_id, "seq": seq, "stream_ms": seq * chunk_ms, "pcm": pcm}


def make_notice(session_id: str, code: str, detail: str | None, stream_ms: int) -> dict:
    return {"session_id": session_id, "code": code, "detail": detail, "stream_ms": stream_ms}


def make_report(session_id: str, chunks_total: int, chunks_dropped: int, native_sample_rate: int) -> dict:
    return {
        "session_id": session_id,
        "chunks_total": chunks_total,
        "chunks_dropped": chunks_dropped,
        "native_sample_rate": native_sample_rate,
    }
