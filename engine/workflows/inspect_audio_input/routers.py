from __future__ import annotations

import sys
import traceback

from .adapters import SoundDeviceBackend
from .entities import PROBE_REQUEST_KEYS, DeviceUnavailable, InspectAudioInputConfig, make_audio_device
from .services import InspectAudioInputService

ERR_VALIDATION = "ERR_VALIDATION"
ERR_DEVICE_UNAVAILABLE = "ERR_DEVICE_UNAVAILABLE"
ERR_INTERNAL = "ERR_INTERNAL"


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


class InspectAudioInputRouter:
    """Khuôn Routers của plan E-003: mỗi điểm giao tiếp là một phương thức, trả (nhãn, thân)."""

    def __init__(self, config: InspectAudioInputConfig, backend=None):
        self._config = config
        self._service = InspectAudioInputService(config, backend or SoundDeviceBackend())

    # "GET /audio/devices"
    def list_devices(self) -> tuple[int, list[dict]]:
        return 200, [make_audio_device(d) for d in self._service.list_devices()]

    # "POST /audio/probe"
    def probe_device(self, payload: dict) -> tuple[int, dict]:
        problem = self._validate(payload)
        if problem:
            return _error(400, ERR_VALIDATION, "invalid probe request", problem)
        try:
            return 200, self._service.probe(payload["device_name"], payload["host_api"], payload["duration_ms"])
        except DeviceUnavailable as exc:
            return _error(424, ERR_DEVICE_UNAVAILABLE, "input device not available", exc.reason)
        except Exception as exc:
            traceback.print_exc(file=sys.stderr)
            return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)

    def _validate(self, payload) -> str | None:
        cfg = self._config
        if not isinstance(payload, dict) or set(payload) != set(PROBE_REQUEST_KEYS):
            return "body must have exactly device_name, host_api, duration_ms"
        for key in ("device_name", "host_api"):
            if payload[key] is not None and not isinstance(payload[key], str):
                return f"{key} must be string or null"
        duration = payload["duration_ms"]
        if not isinstance(duration, int) or isinstance(duration, bool):
            return "duration_ms must be an integer"
        if not cfg.probe_min_ms <= duration <= cfg.probe_max_ms:
            return f"duration_ms must be between {cfg.probe_min_ms} and {cfg.probe_max_ms}"
        return None
