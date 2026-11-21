from __future__ import annotations

from dataclasses import dataclass, field

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_DATASET_INVALID = "ERR_DATASET_INVALID"

ORDER_KEYS = (
    "run_dirs", "dataset_dir", "answer_key_path", "boundary_tolerance_ms", "long_segment_seconds", "long_segment_words",
    "short_segment_ms", "output_dir",
)
DISTRIBUTION_KEYS = ("median", "p90", "p99", "max", "sample_count")
PRF_KEYS = ("precision", "recall", "f1", "true_positive", "false_positive", "false_negative")
SEGMENT_LENGTH_KEYS = ("seconds", "words", "over_long_seconds_ratio", "over_long_words_ratio")
BOUNDARY_KEYS = ("overall", "by_gap_ms")
GAP_SCORE_KEYS = ("gap_ms", "score")
PUNCTUATION_SCORE_KEYS = ("mark", "score")
PERCENTILE_KEYS = ("median", "p95", "sample_count")
LONGFORM_SCORE_KEYS = (
    "run_id", "dataset_id", "label", "segments_scored", "segment_length", "boundary", "punctuation", "finalize_ms",
    "fragmented_ratio",
)

MS_PER_SECOND = 1000


class ScoreError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None, không chứa chữ nhận dạng hay đường dẫn đầy đủ."""

    code = ""

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class OrderInvalid(ScoreError):
    code = ERR_VALIDATION


class NotFound(ScoreError):
    code = ERR_NOT_FOUND


class InputInvalid(ScoreError):
    code = ERR_DATASET_INVALID


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True)
class Order:
    run_dirs: tuple[str, ...]
    dataset_dir: str
    answer_key_path: str
    boundary_tolerance_ms: int
    long_segment_seconds: int
    long_segment_words: int
    short_segment_ms: int
    output_dir: str


@dataclass(frozen=True)
class ClipOffset:
    clip_id: str
    start_stream_ms: int
    end_stream_ms: int


@dataclass(frozen=True)
class RunInfo:
    """Phần run_manifest mà việc chấm cần; trường thừa bị bỏ qua (quy tắc của bên tiêu thụ output)."""

    run_id: str
    label: str
    dataset_id: str
    clip_offsets: tuple[ClipOffset, ...]
    log_events_path: str


@dataclass(frozen=True)
class LogEvent:
    event: str
    segment_id: int | None
    stream_ms: int | None
    value_ms: float | None
    text: str | None


@dataclass(frozen=True)
class Utterance:
    index: int
    start_ms: int
    end_ms: int
    reference_text: str


@dataclass(frozen=True)
class RefBoundary:
    position_ms: int
    gap_ms: int


@dataclass(frozen=True)
class AnswerClip:
    clip_id: str
    utterances: tuple[Utterance, ...]
    boundaries: tuple[RefBoundary, ...]


@dataclass(frozen=True)
class AnswerKey:
    dataset_id: str
    clips: tuple[AnswerClip, ...]


@dataclass(frozen=True)
class Segment:
    """Một câu phụ đề đã chốt, vị trí tương đối với đầu đoạn. start_ms None khi nhật ký không cho biết lúc bắt đầu."""

    segment_id: int
    start_ms: int | None
    end_ms: int
    text: str
    finalize_ms: float | None


@dataclass(frozen=True)
class LongformConfig:
    output_name: str
    manifest_name: str
    details_max_chars: int
    gap_assign_ms: int
    p90_percent: int
    p95_percent: int
    p99_percent: int
    punctuation_marks: tuple[str, ...]
    forbidden_dataset_id_prefixes: tuple[str, ...]
    event_final: str
    event_speech_start: str
    event_speech_end: str
    event_forced_cut: str

    @classmethod
    def from_toml(cls, raw: dict) -> "LongformConfig":
        events = raw["events"]
        return cls(
            output_name=raw["output_name"], manifest_name=raw["manifest_name"], details_max_chars=raw["details_max_chars"],
            gap_assign_ms=raw["gap_assign_ms"], p90_percent=raw["p90_percent"], p95_percent=raw["p95_percent"],
            p99_percent=raw["p99_percent"], punctuation_marks=tuple(raw["punctuation_marks"]),
            forbidden_dataset_id_prefixes=tuple(raw["forbidden_dataset_id_prefixes"]),
            event_final=events["final"], event_speech_start=events["speech_start"], event_speech_end=events["speech_end"],
            event_forced_cut=events["forced_cut"],
        )


@dataclass
class Counts:
    tp: int = 0
    fp: int = 0
    fn: int = 0

    def add(self, other: "Counts") -> None:
        self.tp += other.tp
        self.fp += other.fp
        self.fn += other.fn


@dataclass
class ClipSegments:
    clip: AnswerClip
    segments: list[Segment] = field(default_factory=list)
