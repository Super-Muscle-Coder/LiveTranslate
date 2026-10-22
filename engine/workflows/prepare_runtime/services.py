# ===WCA-CHECKPOINT-START===
# workflow: prepare_runtime
# clause: clause_b_engine
# component: services
# last_updated_by: coding-agent@2026-10-22#001
# last_updated_at: 2026-10-22T16:10:00+07:00
#
# EXPERIENCES: []
#
# UNSOLVED_PROBLEMS: []
#
# EVIDENCE:
#   - claim: >
#       event_log ghi đúng 15 khóa log_event theo thứ tự hợp đồng, từ chối sự kiện sai hình dạng, dọn đúng
#       quy tắc, 8 luồng x 1000 sự kiện đủ 8000 dòng hợp lệ, 10 000 sự kiện dưới 5 giây.
#     how: >
#       cd engine; .venv\Scripts\python -m pytest -q tests/prepare_runtime (và toàn bộ: pytest -q)
#     result: >
#       Toàn bộ 69 test qua 3 lần liên tiếp; 10 000 sự kiện ghi trong khoảng 0,3-0,4 giây trên máy phát triển
#       (không phải phép đo hiệu năng chính thức).
#     recorded_at: 2026-10-22T16:10:00+07:00
#
# NOTES:
#   - content: >
#       Giao diện event_log đã chốt (plan E-001). Workflow tiêu thụ NHẬN đối tượng từ Main, không import
#       mã của prepare_runtime. emit(stage, event, *, session_id=<phiên đang mở>, segment_id, stream_ms,
#       value_ms, count, text, detail, peer_wall_ms, clock_offset_ms, client_id); begin_session(session_id,
#       log_text) -> đường dẫn tệp phiên; end_session(); current_path(); dropped_count; close().
#       Sai hình dạng -> EventShapeError (lỗi lập trình); sai trạng thái -> EventLogStateError.
#     written_at: 2026-10-22
#   - content: >
#       Quyết định nội bộ plan chưa chốt: end_session khi không có phiên là no-op; value_ms phải hữu hạn
#       (NaN/inf không phải JSON hợp lệ); client_id chỉ kiểm kiểu chuỗi (hợp đồng chưa có ràng buộc ngoài
#       ghi chú formats); sự kiện làm tệp đang ghi vượt ngưỡng thì bị bỏ (tệp không bao giờ vượt ngưỡng);
#       xóa tệp thất bại (OSError) thì bỏ qua tệp đó; lỗi ghi đĩa (OSError khi ghi) chưa được xử lý, truyền
#       lên bên gọi.
#     written_at: 2026-10-22
#   - content: >
#       Dọn nhật ký chỉ xét tệp trực tiếp trong log_dir khớp process_file_pattern hoặc session_file_pattern;
#       tệp đang ghi (tiến trình, phiên) được tính vào tổng dung lượng nhưng không bao giờ bị xóa.
#     written_at: 2026-10-22
# ===WCA-CHECKPOINT-END===
from __future__ import annotations

import json
import math
import os
import re
import threading
from dataclasses import asdict
from typing import TextIO

from .adapters import LogFiles, SystemClock
from .entities import EventLogStateError, EventShapeError, LogEvent, LogFileInfo, PrepareRuntimeConfig


class _Unset:
    def __repr__(self) -> str:
        return "UNSET"


UNSET = _Unset()


def _norm(path: str) -> str:
    return os.path.normcase(os.path.abspath(path))


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def prune_logs(config: PrepareRuntimeConfig, files: LogFiles, clock: SystemClock, protected: set[str]) -> None:
    name_patterns = (re.compile(config.process_file_pattern), re.compile(config.session_file_pattern))
    shielded = {_norm(p) for p in protected}
    candidates: list[LogFileInfo] = [
        f for f in files.list_files(config.log_dir) if any(p.match(f.name) for p in name_patterns)
    ]
    now = clock.wall_seconds()
    max_age_s = config.max_age_days * config.seconds_per_day
    kept: list[LogFileInfo] = []
    for info in candidates:
        if _norm(info.path) not in shielded and now - info.modified_s > max_age_s:
            if files.delete(info.path):
                continue
        kept.append(info)

    limit = config.log_max_total_mb * config.bytes_per_mb
    total = sum(f.size_bytes for f in kept)
    if total <= limit:
        return
    target = limit * config.prune_target_ratio
    for info in sorted(kept, key=lambda f: f.modified_s):
        if total <= target:
            break
        if _norm(info.path) in shielded:
            continue
        if files.delete(info.path):
            total -= info.size_bytes


class EventLog:
    def __init__(self, config: PrepareRuntimeConfig, files: LogFiles, clock: SystemClock) -> None:
        self._config = config
        self._files = files
        self._clock = clock
        self._lock = threading.Lock()
        self._event_names = {stage: frozenset(names) for stage, names in config.log_event_names.items()}
        self._session_id_re = re.compile(config.session_id_pattern)
        self._active_cap = config.active_file_max_ratio * config.log_max_total_mb * config.bytes_per_mb
        self._process_path: str | None = None
        self._process_handle: TextIO | None = None
        self._process_size = 0
        self._session_id: str | None = None
        self._session_path: str | None = None
        self._session_handle: TextIO | None = None
        self._session_size = 0
        self._log_text = False
        self._closed = False
        self._dropped = 0

    @property
    def dropped_count(self) -> int:
        return self._dropped

    def emit(
        self,
        stage: str,
        event: str,
        *,
        session_id: str | None | _Unset = UNSET,
        segment_id: int | None = None,
        stream_ms: int | None = None,
        value_ms: float | None = None,
        count: int | None = None,
        text: str | None = None,
        detail: str | None = None,
        peer_wall_ms: int | None = None,
        clock_offset_ms: int | None = None,
        client_id: str | None = None,
    ) -> None:
        with self._lock:
            self._require_open()
            effective_session = self._session_id if isinstance(session_id, _Unset) else session_id
            self._validate(
                stage, event, effective_session, segment_id, stream_ms, value_ms, count, text, detail,
                peer_wall_ms, clock_offset_ms, client_id,
            )
            record = LogEvent(
                v=self._config.log_schema_version,
                wall_ms=self._clock.wall_ms(),
                mono_ms=self._clock.mono_ms(),
                session_id=effective_session,
                segment_id=segment_id,
                stage=stage,
                event=event,
                stream_ms=stream_ms,
                value_ms=value_ms,
                count=count,
                text=text,
                detail=detail,
                peer_wall_ms=peer_wall_ms,
                clock_offset_ms=clock_offset_ms,
                client_id=client_id,
            )
            self._write(json.dumps(asdict(record), ensure_ascii=False, separators=(",", ":")))

    def begin_session(self, session_id: str, log_text: bool) -> str:
        with self._lock:
            self._require_open()
            if not isinstance(session_id, str) or not self._session_id_re.match(session_id):
                raise EventShapeError(f"session_id has wrong format: {session_id!r}")
            if not isinstance(log_text, bool):
                raise EventShapeError(f"log_text must be bool: {log_text!r}")
            if self._session_id is not None:
                raise EventLogStateError(f"session {self._session_id} is still open")
            prune_logs(self._config, self._files, self._clock, self._active_paths())
            path = os.path.join(self._config.log_dir, session_id + self._config.log_file_suffix)
            self._session_handle = self._files.open_append(path)
            self._session_size = self._files.size_of(path)
            self._session_path = path
            self._session_id = session_id
            self._log_text = log_text
            return path

    def end_session(self) -> None:
        with self._lock:
            if self._session_handle is not None:
                self._files.close(self._session_handle)
            self._session_handle = None
            self._session_path = None
            self._session_id = None
            self._session_size = 0
            self._log_text = False

    def current_path(self) -> str | None:
        with self._lock:
            return self._session_path or self._process_path

    def close(self) -> None:
        with self._lock:
            for handle in (self._session_handle, self._process_handle):
                if handle is not None:
                    self._files.close(handle)
            self._session_handle = None
            self._process_handle = None
            self._session_path = None
            self._session_id = None
            self._log_text = False
            self._closed = True

    def _require_open(self) -> None:
        if self._closed:
            raise EventLogStateError("event_log is closed")

    def _active_paths(self) -> set[str]:
        return {p for p in (self._process_path, self._session_path) if p is not None}

    def _validate(
        self, stage, event, session_id, segment_id, stream_ms, value_ms, count, text, detail,
        peer_wall_ms, clock_offset_ms, client_id,
    ) -> None:
        if stage not in self._event_names:
            raise EventShapeError(f"unknown stage: {stage!r}")
        if event not in self._event_names[stage]:
            raise EventShapeError(f"event {event!r} does not belong to stage {stage!r}")
        if session_id is not None and not (isinstance(session_id, str) and self._session_id_re.match(session_id)):
            raise EventShapeError(f"session_id has wrong format: {session_id!r}")
        if segment_id is not None and not (_is_int(segment_id) and segment_id >= 1):
            raise EventShapeError(f"segment_id must be an integer >= 1: {segment_id!r}")
        if stream_ms is not None and not (_is_int(stream_ms) and stream_ms >= 0):
            raise EventShapeError(f"stream_ms must be an integer >= 0: {stream_ms!r}")
        for name, value in (("count", count), ("clock_offset_ms", clock_offset_ms), ("peer_wall_ms", peer_wall_ms)):
            if value is not None and not _is_int(value):
                raise EventShapeError(f"{name} must be an integer: {value!r}")
        if value_ms is not None and not (
            isinstance(value_ms, (int, float)) and not isinstance(value_ms, bool) and math.isfinite(value_ms)
        ):
            raise EventShapeError(f"value_ms must be a finite number: {value_ms!r}")
        if text is not None:
            if not isinstance(text, str):
                raise EventShapeError(f"text must be a string: {text!r}")
            if not (self._session_id is not None and self._log_text):
                raise EventShapeError("text is only allowed while a session is open with log_text=True")
        if detail is not None:
            if not isinstance(detail, str):
                raise EventShapeError(f"detail must be a string: {detail!r}")
            if len(detail) > self._config.max_detail_chars:
                raise EventShapeError(f"detail longer than {self._config.max_detail_chars} characters")
        if client_id is not None and not isinstance(client_id, str):
            raise EventShapeError(f"client_id must be a string: {client_id!r}")

    def _write(self, line: str) -> None:
        line_bytes = len((line + "\n").encode("utf-8", errors="replace"))
        if self._session_handle is not None:
            if self._session_size + line_bytes > self._active_cap:
                self._dropped += 1
                return
            self._session_size += self._files.write_line(self._session_handle, line)
            return
        if self._process_size + line_bytes > self._active_cap:
            self._dropped += 1
            return
        if self._process_handle is None:
            name = f"{self._config.process_file_prefix}{self._clock.utc_stamp()}-{self._clock.process_id()}"
            self._process_path = os.path.join(self._config.log_dir, name + self._config.log_file_suffix)
            self._process_handle = self._files.open_append(self._process_path)
            self._process_size = self._files.size_of(self._process_path)
        self._process_size += self._files.write_line(self._process_handle, line)


class PrepareRuntimeService:
    def __init__(self, config: PrepareRuntimeConfig, files: LogFiles, clock: SystemClock) -> None:
        self._config = config
        self._files = files
        self._clock = clock

    def prepare(self) -> EventLog:
        prune_logs(self._config, self._files, self._clock, protected=set())
        return EventLog(self._config, self._files, self._clock)
