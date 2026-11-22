from __future__ import annotations

import bisect
from collections import deque
from dataclasses import dataclass

import numpy as np

BYTES_PER_SAMPLE = {"int16_le": 2}

# Khóa đúng như object_keys của hợp đồng (data_schema).
AUDIO_CHUNK_KEYS = ("session_id", "seq", "stream_ms", "pcm")
RECOGNITION_BEGIN_KEYS = ("session_id", "lane_id", "language", "vad_pack", "asr_pack", "punct_pack", "tuning", "log_text")
RECOGNITION_END_KEYS = ("session_id", "lane_id")
LANE_GATE_KEYS = ("session_id", "active_lane_id")
PACK_RUNTIME_INFO_KEYS = (
    "pack_id", "version", "kind", "engine_type", "directions", "languages", "commit_mode",
    "needs_punctuation", "recommended_threads", "files_dir", "glossary_file",
)
DIRECTION_KEYS = ("source_lang", "target_lang")
SESSION_TUNING_KEYS = (
    "asr_threads", "mt_threads", "partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms",
)
PARTIAL_SEGMENT_KEYS = (
    "session_id", "lane_id", "segment_id", "language", "text", "stable_prefix_chars", "start_stream_ms", "update_index",
)
FINAL_SEGMENT_KEYS = (
    "session_id", "lane_id", "segment_id", "language", "text", "start_stream_ms", "end_stream_ms", "forced_cut",
)
RECOGNITION_FAILURE_KEYS = ("session_id", "detail", "stream_ms")

PACK_KINDS = ("vad", "asr", "mt", "punct")
ENGINE_TYPES = ("silero_vad", "sherpa_offline_transducer", "sherpa_streaming", "ct2_seq2seq", "onnx_token_classifier")
COMMIT_MODES = ("streaming", "segment_redecode", "final_only")

KIND_VAD = "vad"
KIND_ASR = "asr"
KIND_PUNCT = "punct"
ENGINE_ONNX_TOKEN_CLASSIFIER = "onnx_token_classifier"
ENGINE_SILERO_VAD = "silero_vad"
# Loại mô hình nhận dạng mà engine này có adapter (thêm loại mới = thêm adapter).
SUPPORTED_ASR_ENGINES = ("sherpa_offline_transducer",)
MODE_STREAMING = "streaming"
MODE_SEGMENT_REDECODE = "segment_redecode"
MODE_FINAL_ONLY = "final_only"


class RecognitionConflict(Exception):
    """Làn này đã có lần nhận dạng (đang chạy hoặc đã lỗi, chưa end_recognition), phiên khác đang chạy, hoặc không nhận được khối."""


class RecognitionNotFound(Exception):
    """(session_id, lane_id) không khớp lần nhận dạng hiện có."""


class PackInvalid(Exception):
    """Gói không dùng được cho lần nhận dạng này; details là lý do ngắn, không chứa đường dẫn đầy đủ."""

    def __init__(self, details: str):
        super().__init__(details)
        self.details = details


@dataclass(frozen=True)
class RecognizeSpeechConfig:
    # Giá trị ranh giới (shared_values.audio_pcm_format, pack_file_layouts).
    sample_rate_hz: int
    channels: int
    sample_format: str
    chunk_ms: int
    pack_file_layouts: dict
    # Giá trị nội bộ (configs.toml).
    session_id_pattern: str
    model_cache_max: int
    punct_model_cache_max: int
    audio_queue_max_chunks: int
    accept_block_timeout_ms: int
    queue_poll_ms: int
    audio_buffer_ms: int
    vad_threshold: float
    vad_min_speech_ms: int
    vad_min_silence_ms: int
    vad_max_speech_ms: int
    vad_window_size: int
    vad_threads: int
    vad_buffer_seconds: int
    partial_interval_factor: float
    min_decode_ms: int
    max_segment_ms: int
    forced_cut_search_ms: int
    forced_cut_frame_ms: int
    sentence_final_marks: tuple
    end_join_timeout_ms: int
    decoding_method: str
    pause_settle_silence_ms: int

    @classmethod
    def from_values(cls, boundary: dict, layouts: dict, internal: dict) -> "RecognizeSpeechConfig":
        values = {**internal, **{k: boundary[k] for k in ("sample_rate_hz", "channels", "sample_format", "chunk_ms")}}
        values["pack_file_layouts"] = layouts
        values["sentence_final_marks"] = tuple(values["sentence_final_marks"])
        config = cls(**values)
        if config.channels != 1:
            raise ValueError("recognize_speech only accepts one channel")
        if config.sample_format not in BYTES_PER_SAMPLE:
            raise ValueError(f"unsupported sample_format: {config.sample_format}")
        if config.chunk_ms <= 0 or config.sample_rate_hz * config.chunk_ms % 1000:
            raise ValueError("chunk_ms must give a whole number of samples")
        return config

    @property
    def samples_per_ms(self) -> int:
        return self.sample_rate_hz // 1000

    @property
    def samples_per_chunk(self) -> int:
        return self.sample_rate_hz * self.chunk_ms // 1000

    @property
    def chunk_bytes(self) -> int:
        return self.samples_per_chunk * self.channels * BYTES_PER_SAMPLE[self.sample_format]

    def ms_to_samples(self, ms: float) -> int:
        return int(ms * self.sample_rate_hz / 1000)

    def samples_to_ms(self, samples: int) -> int:
        return samples * 1000 // self.sample_rate_hz


@dataclass(frozen=True)
class Direction:
    source_lang: str
    target_lang: str


@dataclass(frozen=True)
class PackRuntimeInfo:
    pack_id: str
    version: str
    kind: str
    engine_type: str
    directions: tuple
    languages: tuple
    commit_mode: str | None
    needs_punctuation: bool
    recommended_threads: int
    files_dir: str
    glossary_file: str | None


@dataclass(frozen=True)
class SessionTuning:
    asr_threads: int
    mt_threads: int
    partials_enabled: bool
    partial_interval_min_ms: int
    partial_interval_max_ms: int


@dataclass(frozen=True)
class RecognitionBegin:
    session_id: str
    lane_id: int
    language: str
    vad_pack: PackRuntimeInfo
    asr_pack: PackRuntimeInfo
    punct_pack: PackRuntimeInfo | None
    tuning: SessionTuning
    log_text: bool


@dataclass(frozen=True)
class LaneGate:
    session_id: str
    active_lane_id: int | None


def make_partial(session_id: str, lane_id: int, segment_id: int, language: str, text: str, stable_prefix_chars: int,
                 start_stream_ms: int, update_index: int) -> dict:
    return {
        "session_id": session_id, "lane_id": lane_id, "segment_id": segment_id, "language": language, "text": text,
        "stable_prefix_chars": stable_prefix_chars, "start_stream_ms": start_stream_ms, "update_index": update_index,
    }


def make_final(session_id: str, lane_id: int, segment_id: int, language: str, text: str, start_stream_ms: int,
               end_stream_ms: int, forced_cut: bool) -> dict:
    return {
        "session_id": session_id, "lane_id": lane_id, "segment_id": segment_id, "language": language, "text": text,
        "start_stream_ms": start_stream_ms, "end_stream_ms": end_stream_ms, "forced_cut": forced_cut,
    }


def make_failure(session_id: str, detail: str | None, stream_ms: int | None) -> dict:
    return {"session_id": session_id, "detail": detail, "stream_ms": stream_ms}


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def normalize_text(text: str, needs_punctuation: bool, final_marks: tuple, *, close_sentence: bool) -> str:
    """R10: bỏ khoảng trắng thừa; nếu gói cần dấu câu thì viết thường, hoa chữ cái đầu, thêm dấu kết câu."""
    words = " ".join(text.split())
    if not needs_punctuation or not words:
        return words
    lowered = words.lower()
    for index, char in enumerate(lowered):
        if char.isalpha():
            lowered = lowered[:index] + char.upper() + lowered[index + 1:]
            break
    if close_sentence and lowered[-1] not in final_marks:
        lowered += "."
    return lowered


def stable_prefix_length(previous: str | None, current: str) -> int:
    """R7: tiền tố chung của hai chữ tạm liên tiếp, lùi về ranh giới khoảng trắng (không cắt giữa tiếng)."""
    if not previous:
        return 0
    common = 0
    for a, b in zip(previous, current):
        if a != b:
            break
        common += 1
    on_boundary = (common == len(current) or current[common] == " ") and (common == len(previous) or previous[common] == " ")
    if on_boundary:
        return common
    return max(current.rfind(" ", 0, common), 0)


def common_prefix_length(previous: str, current: str) -> int:
    common = 0
    for a, b in zip(previous, current):
        if a != b:
            break
        common += 1
    return common


def find_cut_point(samples: np.ndarray, window_start: int, frame_samples: int) -> int:
    """R9: vị trí mẫu tuyệt đối đầu khung năng lượng thấp nhất (khung đầu tiên nếu bằng nhau)."""
    frames = len(samples) // frame_samples
    if frames <= 0:
        return window_start
    energy = (samples[: frames * frame_samples].astype(np.float64) ** 2).reshape(frames, frame_samples).sum(axis=1)
    return window_start + int(np.argmin(energy)) * frame_samples


class SampleBuffer:
    """Bộ đệm âm thanh theo mẫu tuyệt đối (R5) kèm thời điểm tới của từng khối (để đo độ trễ)."""

    def __init__(self, max_samples: int):
        self._max = max_samples
        self._pieces: deque = deque()
        self._starts: list[int] = []
        self._arrivals: deque = deque()
        self._total = 0

    @property
    def total(self) -> int:
        return self._total

    def append(self, samples: np.ndarray, arrival: float) -> None:
        if len(samples) == 0:
            return
        self._pieces.append((self._total, samples))
        self._arrivals.append((self._total, arrival))
        self._total += len(samples)
        while len(self._pieces) > 1 and self._pieces[0][0] + len(self._pieces[0][1]) <= self._total - self._max:
            self._pieces.popleft()
            self._arrivals.popleft()

    def get(self, start: int, end: int) -> np.ndarray:
        parts = []
        for piece_start, piece in self._pieces:
            piece_end = piece_start + len(piece)
            if piece_end <= start or piece_start >= end:
                continue
            parts.append(piece[max(start - piece_start, 0): min(end, piece_end) - piece_start])
        if not parts:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate(parts)

    def arrival_of(self, position: int) -> float | None:
        """Thời điểm tới của khối chứa mẫu `position` (mẫu quá cuối thì lấy khối cuối)."""
        if not self._arrivals:
            return None
        starts = [s for s, _ in self._arrivals]
        index = bisect.bisect_right(starts, position) - 1
        return self._arrivals[max(index, 0)][1]
