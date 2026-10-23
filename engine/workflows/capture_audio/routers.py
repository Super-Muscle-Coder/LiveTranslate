from __future__ import annotations

import math
import re
import sys
import traceback

from .adapters import Resampler, SoundDeviceBackend, SystemClock, WavFile
from .entities import (
    AUDIO_SOURCE_KEYS,
    CAPTURE_START_KEYS,
    CAPTURE_STOP_KEYS,
    SOURCE_FILE,
    SOURCE_MICROPHONE,
    CaptureAudioConfig,
    CaptureConflict,
    CaptureNotFound,
    DeviceUnavailable,
)
from .services import CaptureAudioService

ERR_CONFLICT = "ERR_CONFLICT"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_DEVICE_UNAVAILABLE = "ERR_DEVICE_UNAVAILABLE"
ERR_INTERNAL = "ERR_INTERNAL"


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class CaptureAudioRouter:
    """Khuôn Routers của plan E-003: mỗi điểm giao tiếp là một phương thức, nhận dict, trả (nhãn, thân)."""

    def __init__(self, config: CaptureAudioConfig, event_log, chunk_sink, notice_sink, *,
                 backend=None, clock=None, wav_opener=None, resampler_factory=None):
        self._pattern = re.compile(config.session_id_pattern)
        self._service = CaptureAudioService(
            config, event_log, chunk_sink, notice_sink,
            backend or SoundDeviceBackend(), clock or SystemClock(),
            wav_opener or WavFile.open, resampler_factory or Resampler,
        )

    # address: "start_capture"
    def start_capture(self, payload: dict) -> tuple[int, dict | None]:
        session_id, source = self._parse_start(payload)
        try:
            self._service.start(session_id, source)
        except CaptureConflict as exc:
            return _error(409, ERR_CONFLICT, "a capture is already active", str(exc))
        except DeviceUnavailable as exc:
            return _error(424, ERR_DEVICE_UNAVAILABLE, "cannot open the audio source", exc.reason)
        except Exception as exc:
            return self._internal(exc)
        return 200, None

    # address: "stop_capture"
    def stop_capture(self, payload: dict) -> tuple[int, dict]:
        if not isinstance(payload, dict) or set(payload) != set(CAPTURE_STOP_KEYS) or not isinstance(payload["session_id"], str):
            raise ValueError("capture_stop must be an object with exactly session_id: string")
        try:
            return 200, self._service.stop(payload["session_id"])
        except CaptureNotFound as exc:
            return _error(404, ERR_NOT_FOUND, "no such capture", str(exc))
        except Exception as exc:
            return self._internal(exc)

    @staticmethod
    def _internal(exc: Exception) -> tuple[int, dict]:
        traceback.print_exc(file=sys.stderr)
        return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)

    def _parse_start(self, payload: dict) -> tuple[str, dict]:
        if not isinstance(payload, dict) or set(payload) != set(CAPTURE_START_KEYS):
            raise ValueError("capture_start must have exactly session_id and source")
        session_id, source = payload["session_id"], payload["source"]
        if not isinstance(session_id, str) or not self._pattern.fullmatch(session_id):
            raise ValueError("session_id does not match formats.id")
        if not isinstance(source, dict) or set(source) != set(AUDIO_SOURCE_KEYS):
            raise ValueError("source must have exactly the five audio_source keys")
        for key in ("device_name", "host_api", "file_path"):
            if source[key] is not None and not isinstance(source[key], str):
                raise ValueError(f"source.{key} must be string or null")
        factor = source["realtime_factor"]
        if not _is_number(factor):
            raise ValueError("source.realtime_factor must be a number")
        if source["kind"] == SOURCE_MICROPHONE:
            if source["file_path"] is not None or factor != 1.0:
                raise ValueError("microphone source needs file_path null and realtime_factor 1.0")
        elif source["kind"] == SOURCE_FILE:
            if not source["file_path"]:
                raise ValueError("file source needs a non-empty file_path")
            if source["device_name"] is not None or source["host_api"] is not None:
                raise ValueError("file source needs device_name and host_api null")
            if not math.isfinite(factor) or factor <= 0:
                raise ValueError("file source needs a finite realtime_factor > 0")
        else:
            raise ValueError("source.kind must be 'microphone' or 'file'")
        return session_id, source
