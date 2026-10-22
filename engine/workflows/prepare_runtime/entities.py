from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


class EventShapeError(ValueError):
    """Sự kiện nhật ký sai hình dạng so với kiểu log_event của hợp đồng (lỗi lập trình)."""


class EventLogStateError(RuntimeError):
    """Gọi event_log sai trạng thái (mở phiên khi đang có phiên, ghi sau close)."""


@dataclass(frozen=True)
class LogEvent:
    v: int
    wall_ms: int
    mono_ms: int
    session_id: str | None
    segment_id: int | None
    stage: str
    event: str
    stream_ms: int | None
    value_ms: float | None
    count: int | None
    text: str | None
    detail: str | None
    peer_wall_ms: int | None
    clock_offset_ms: int | None
    client_id: str | None


@dataclass(frozen=True)
class LogFileInfo:
    path: str
    name: str
    size_bytes: int
    modified_s: float


@dataclass(frozen=True)
class PrepareRuntimeConfig:
    log_dir: str
    log_max_total_mb: int
    log_schema_version: int
    log_event_names: Mapping[str, tuple[str, ...]]
    max_age_days: int
    prune_target_ratio: float
    active_file_max_ratio: float
    max_detail_chars: int
    bytes_per_mb: int
    seconds_per_day: int
    log_file_suffix: str
    process_file_prefix: str
    process_file_pattern: str
    session_file_pattern: str
    session_id_pattern: str
