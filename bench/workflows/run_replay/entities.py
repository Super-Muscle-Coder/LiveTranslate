from __future__ import annotations

import re
from dataclasses import dataclass

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_DATASET_INVALID = "ERR_DATASET_INVALID"
ERR_ENGINE_FAILED = "ERR_ENGINE_FAILED"
ERR_INTERNAL = "ERR_INTERNAL"

DIRECTION_KEYS = ("source_lang", "target_lang")
TUNING_KEYS = ("asr_threads", "mt_threads", "partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms")
CLIP_OFFSET_KEYS = ("clip_id", "start_stream_ms", "end_stream_ms")
SESSION_SUMMARY_KEYS = (
    "session_id", "ended_reason", "error_code", "audio_duration_ms", "final_segment_count",
    "translated_segment_count", "chunks_dropped", "log_path",
)
RUN_MANIFEST_KEYS = (
    "run_id", "label", "dataset_id", "direction", "repeat_index", "cpu_core_limit", "tuning", "engine_version",
    "started_wall_ms", "clip_offsets", "log_events_path", "resource_samples_path", "session", "ui_client_id",
    "ui_browser",
)
WEB_REPLAY_ORDER_KEYS = ("session", "ui_wait_ms", "ui_linger_ms")
WEB_READY_INFO_KEYS = ("ui_url",)
RESOURCE_SAMPLE_KEYS = ("wall_ms", "cpu_percent", "rss_mb")


class RunError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None, không chứa đường dẫn đầy đủ."""

    code = ERR_INTERNAL

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class OrderInvalid(RunError):
    code = ERR_VALIDATION


class RunNotFound(RunError):
    code = ERR_NOT_FOUND


class DatasetInvalid(RunError):
    code = ERR_DATASET_INVALID


class EngineFailed(RunError):
    code = ERR_ENGINE_FAILED


class BrowserUnavailable(Exception):
    """Adapter báo trình duyệt đo không mở được. `reason` chỉ là tên lớp lỗi: thông điệp của Playwright có thể chứa URL (và token)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ClipUnreadable(Exception):
    """Adapter báo một đoạn không đọc được; `reason` là 'missing' hoặc 'format'. Services đổi thành DatasetInvalid."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _exact(raw: object, keys: tuple[str, ...], what: str) -> dict:
    if not isinstance(raw, dict) or set(raw) != set(keys):
        raise ValueError(f"{what} has wrong keys")
    return raw


@dataclass(frozen=True)
class Direction:
    source_lang: str
    target_lang: str

    @classmethod
    def from_dict(cls, raw: object) -> "Direction":
        data = _exact(raw, DIRECTION_KEYS, "direction")
        if not all(isinstance(data[k], str) for k in DIRECTION_KEYS):
            raise ValueError("direction values must be strings")
        return cls(data["source_lang"], data["target_lang"])


@dataclass(frozen=True)
class Tuning:
    asr_threads: int
    mt_threads: int
    partials_enabled: bool
    partial_interval_min_ms: int
    partial_interval_max_ms: int

    @classmethod
    def from_dict(cls, raw: object) -> "Tuning":
        data = _exact(raw, TUNING_KEYS, "tuning")
        ints = ("asr_threads", "mt_threads", "partial_interval_min_ms", "partial_interval_max_ms")
        if not all(_is_int(data[k]) for k in ints) or not isinstance(data["partials_enabled"], bool):
            raise ValueError("tuning has wrong value types")
        return cls(**{k: data[k] for k in TUNING_KEYS})


@dataclass(frozen=True)
class ClipOffset:
    clip_id: str
    start_stream_ms: int
    end_stream_ms: int

    @classmethod
    def from_dict(cls, raw: object) -> "ClipOffset":
        data = _exact(raw, CLIP_OFFSET_KEYS, "clip_offset")
        if not isinstance(data["clip_id"], str) or not _is_int(data["start_stream_ms"]) \
                or not _is_int(data["end_stream_ms"]):
            raise ValueError("clip_offset has wrong value types")
        return cls(data["clip_id"], data["start_stream_ms"], data["end_stream_ms"])


@dataclass(frozen=True)
class SessionSummary:
    session_id: str
    ended_reason: str
    error_code: str | None
    audio_duration_ms: int
    final_segment_count: int
    translated_segment_count: int
    chunks_dropped: int
    log_path: str

    @classmethod
    def from_dict(cls, raw: object, ended_reasons: tuple[str, ...]) -> "SessionSummary":
        data = _exact(raw, SESSION_SUMMARY_KEYS, "session_summary")
        if not isinstance(data["session_id"], str) or not isinstance(data["log_path"], str):
            raise ValueError("session_summary has wrong string fields")
        if not isinstance(data["ended_reason"], str) or data["ended_reason"] not in ended_reasons:
            raise ValueError("session_summary has unknown ended_reason")
        if data["error_code"] is not None and not isinstance(data["error_code"], str):
            raise ValueError("session_summary.error_code must be a string or null")
        counts = ("audio_duration_ms", "final_segment_count", "translated_segment_count", "chunks_dropped")
        if not all(_is_int(data[k]) for k in counts):
            raise ValueError("session_summary counts must be integers")
        return cls(**{k: data[k] for k in SESSION_SUMMARY_KEYS})


@dataclass(frozen=True)
class ResourceSample:
    wall_ms: int
    cpu_percent: float
    rss_mb: float


@dataclass(frozen=True)
class RunManifest:
    run_id: str
    label: str
    dataset_id: str
    direction: Direction
    repeat_index: int
    cpu_core_limit: int | None
    tuning: Tuning
    engine_version: str
    started_wall_ms: int
    clip_offsets: tuple[ClipOffset, ...]
    log_events_path: str
    resource_samples_path: str
    session: SessionSummary
    ui_client_id: str | None
    ui_browser: str | None

    @classmethod
    def from_dict(cls, raw: object, ended_reasons: tuple[str, ...]) -> "RunManifest":
        """Đọc run_manifest.json đã ghi. Sai hình dạng -> ValueError (hợp đồng: read_run không có mã 400)."""
        data = _exact(raw, RUN_MANIFEST_KEYS, "run_manifest")
        for key in ("run_id", "label", "dataset_id", "engine_version", "log_events_path", "resource_samples_path"):
            if not isinstance(data[key], str):
                raise ValueError(f"run_manifest.{key} must be a string")
        for key in ("repeat_index", "started_wall_ms"):
            if not _is_int(data[key]):
                raise ValueError(f"run_manifest.{key} must be an integer")
        if data["cpu_core_limit"] is not None and not _is_int(data["cpu_core_limit"]):
            raise ValueError("run_manifest.cpu_core_limit must be an integer or null")
        for key in ("ui_client_id", "ui_browser"):
            if data[key] is not None and not isinstance(data[key], str):
                raise ValueError(f"run_manifest.{key} must be a string or null")
        if not isinstance(data["clip_offsets"], list):
            raise ValueError("run_manifest.clip_offsets must be a list")
        return cls(
            run_id=data["run_id"], label=data["label"], dataset_id=data["dataset_id"],
            direction=Direction.from_dict(data["direction"]), repeat_index=data["repeat_index"],
            cpu_core_limit=data["cpu_core_limit"], tuning=Tuning.from_dict(data["tuning"]),
            engine_version=data["engine_version"], started_wall_ms=data["started_wall_ms"],
            clip_offsets=tuple(ClipOffset.from_dict(o) for o in data["clip_offsets"]),
            log_events_path=data["log_events_path"], resource_samples_path=data["resource_samples_path"],
            session=SessionSummary.from_dict(data["session"], ended_reasons),
            ui_client_id=data["ui_client_id"], ui_browser=data["ui_browser"],
        )


@dataclass(frozen=True)
class ReplayOrder:
    dataset_dir: str
    clip_ids: tuple[str, ...]
    direction: Direction
    tuning: Tuning
    engine_data_root: str
    pack_archives: tuple[str, ...]
    cpu_core_limit: int | None
    repeat_count: int
    out_dir: str
    label: str


@dataclass(frozen=True)
class ClipRef:
    clip_id: str
    audio_file: str


@dataclass(frozen=True)
class DatasetInfo:
    dataset_id: str
    clips: tuple[ClipRef, ...]


@dataclass(frozen=True)
class ClipAudio:
    """Mẫu 16 kHz của một đoạn. `samples` là mảng của adapter; Services chỉ dùng `sample_count`."""

    samples: object
    sample_count: int


@dataclass(frozen=True)
class EngineResult:
    returncode: int | None
    body: dict | None                  # dòng JSON cuối của stdout, nếu đọc được
    stderr_tail: str
    timed_out: bool


@dataclass(frozen=True)
class WebConfig:
    """B-004: giá trị của `bench run-ui` (configs.toml, bảng [web])."""

    command: str
    order_name: str
    ready_dir_prefix: str
    ready_file_name: str
    ready_url_prefix: str
    ready_poll_ms: int
    ready_timeout_s: float
    exit_collect_s: float
    ui_wait_ms: int
    ui_linger_ms: int
    view_fragment: str
    browser_channel: str
    headless: bool
    viewport_width: int
    viewport_height: int
    browser_timeout_ms: int
    browser_process_names: tuple[str, ...]
    process_log_dir: str
    process_log_prefix: str
    process_log_suffix: str
    client_events: tuple[str, ...]
    token_pattern: str
    token_replacement: str
    code_not_ready: str
    prefix_ui: str
    prefix_browser: str
    stderr_note_chars: int

    @classmethod
    def from_toml(cls, raw: dict) -> "WebConfig":
        return cls(
            command=raw["command"], order_name=raw["order_name"], ready_dir_prefix=raw["ready_dir_prefix"],
            ready_file_name=raw["ready_file_name"], ready_url_prefix=raw["ready_url_prefix"],
            ready_poll_ms=raw["ready_poll_ms"], ready_timeout_s=float(raw["ready_timeout_s"]),
            exit_collect_s=float(raw["exit_collect_s"]), ui_wait_ms=raw["ui_wait_ms"], ui_linger_ms=raw["ui_linger_ms"],
            view_fragment=raw["view_fragment"], browser_channel=raw["browser_channel"], headless=bool(raw["headless"]),
            viewport_width=raw["viewport_width"], viewport_height=raw["viewport_height"],
            browser_timeout_ms=raw["browser_timeout_ms"],
            browser_process_names=tuple(raw["browser_process_names"]), process_log_dir=raw["process_log_dir"],
            process_log_prefix=raw["process_log_prefix"], process_log_suffix=raw["process_log_suffix"],
            client_events=tuple(raw["client_events"]), token_pattern=raw["token_pattern"],
            token_replacement=raw["token_replacement"], code_not_ready=raw["code_not_ready"],
            prefix_ui=raw["prefix_ui"], prefix_browser=raw["prefix_browser"], stderr_note_chars=raw["stderr_note_chars"],
        )


@dataclass(frozen=True)
class RunReplayConfig:
    engine_mode: str
    manifest_name: str
    run_manifest_name: str
    log_events_name: str
    resource_samples_name: str
    temp_dir_prefix: str
    composed_wav_name: str
    request_name: str
    source_kind_file: str
    realtime_factor: float
    details_max_chars: int
    lead_silence_ms: int
    gap_ms: int
    sample_interval_ms: int
    bytes_per_mb: int
    affinity_settle_ms: int
    affinity_poll_ms: int
    timeout_factor: float
    timeout_margin_s: float
    import_timeout_s: float
    id_pattern: str
    language_pattern: str
    id_max_chars: int
    timestamp_chars: int
    engine_version_event: str
    engine_version_prefix: str
    engine_version_separator: str
    unknown_engine_version: str
    manifest_keys: tuple[str, ...]
    clip_keys: tuple[str, ...]
    ended_reasons: tuple[str, ...]
    code_manifest_shape: str
    code_id_format: str
    code_duplicate_clip_id: str
    code_audio_path: str
    code_audio_missing: str
    code_audio_format: str
    sample_rate_hz: int
    web: "WebConfig"

    @classmethod
    def from_toml(cls, raw: dict, audio_pcm_format: dict) -> "RunReplayConfig":
        """`raw`: configs.toml của workflow; `audio_pcm_format`: shared_values.audio_pcm_format (đã đọc ở Main)."""
        codes = raw["issue_codes"]
        return cls(
            engine_mode=raw["engine_mode"], manifest_name=raw["manifest_name"],
            run_manifest_name=raw["run_manifest_name"], log_events_name=raw["log_events_name"],
            resource_samples_name=raw["resource_samples_name"], temp_dir_prefix=raw["temp_dir_prefix"],
            composed_wav_name=raw["composed_wav_name"], request_name=raw["request_name"],
            source_kind_file=raw["source_kind_file"], realtime_factor=float(raw["realtime_factor"]),
            details_max_chars=raw["details_max_chars"], lead_silence_ms=raw["lead_silence_ms"], gap_ms=raw["gap_ms"],
            sample_interval_ms=raw["sample_interval_ms"], bytes_per_mb=raw["bytes_per_mb"],
            affinity_settle_ms=raw["affinity_settle_ms"], affinity_poll_ms=raw["affinity_poll_ms"],
            timeout_factor=float(raw["timeout_factor"]), timeout_margin_s=float(raw["timeout_margin_s"]),
            import_timeout_s=float(raw["import_timeout_s"]), id_pattern=raw["id_pattern"],
            language_pattern=raw["language_pattern"], id_max_chars=raw["id_max_chars"],
            timestamp_chars=raw["timestamp_chars"], engine_version_event=raw["engine_version_event"],
            engine_version_prefix=raw["engine_version_prefix"],
            engine_version_separator=raw["engine_version_separator"],unknown_engine_version=raw["unknown_engine_version"],
            manifest_keys=tuple(raw["manifest_keys"]), clip_keys=tuple(raw["clip_keys"]),
            ended_reasons=tuple(raw["ended_reasons"]),
            code_manifest_shape=codes["manifest_shape"], code_id_format=codes["id_format"],
            code_duplicate_clip_id=codes["duplicate_clip_id"], code_audio_path=codes["audio_path"],
            code_audio_missing=codes["audio_missing"], code_audio_format=codes["audio_format"],
            sample_rate_hz=audio_pcm_format["sample_rate_hz"], web=WebConfig.from_toml(raw["web"]),
        )

    def max_label_chars(self, repeat_count: int) -> int:
        """Nhãn dài nhất để run_id '<label>-r<k>-<dấu thời gian>' vẫn không quá id_max_chars."""
        return self.id_max_chars - len(f"-r{repeat_count - 1}-") - self.timestamp_chars

    def id_regex(self) -> "re.Pattern[str]":
        return re.compile(self.id_pattern)
