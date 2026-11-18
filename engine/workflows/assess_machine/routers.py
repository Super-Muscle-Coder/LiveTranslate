from __future__ import annotations

import sys
import traceback

from .adapters import ProfileStore, RemeasureMarker, RouterPorts, SystemClock
from .entities import (
    AssessConflict,
    AssessMachineConfig,
    PortFailure,
    ProfileNotFound,
    parse_assessment_request,
    parse_tier_choice,
)
from .services import AssessMachineService

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_CONFLICT = "ERR_CONFLICT"
ERR_INTERNAL = "ERR_INTERNAL"
ASSESS_PASSTHROUGH = (404, 409, 422)  # nhãn của run_assessment mà cổng ra được chuyển nguyên (422: hợp đồng 1.2.0)


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


class AssessMachineRouter:
    """Mỗi điểm giao tiếp là một phương thức, tên = khóa endpoint trong api_contract; trả (nhãn, thân).

    hardware, packs, live là Router của inspect_hardware, manage_packs, translate_live do Main trao (không phải Services).
    """

    def __init__(self, config: AssessMachineConfig, event_log, hardware, packs, live, *, store=None, clock=None, ports=None, marker=None, calibrated_store=None) -> None:
        self._service = AssessMachineService(
            config, ports or RouterPorts(hardware, packs, live), store or ProfileStore(config.profile_file),
            clock or SystemClock(), event_log,
            marker or RemeasureMarker(config.profile_file + config.remeasure_marker_suffix),
            calibrated_store or ProfileStore(config.profile_file + config.calibrated_note_suffix),
        )

    # address: "POST /machine/assess"
    def run_assessment(self, payload: dict) -> tuple[int, dict]:
        try:
            force = parse_assessment_request(payload)
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, "invalid assessment request", str(exc))
        try:
            return 200, self._service.assess(force)
        except Exception as exc:
            return self._failure(exc, ASSESS_PASSTHROUGH)

    # address: "GET /machine/profile"
    def get_profile(self) -> tuple[int, dict]:
        try:
            return 200, self._service.get_profile()
        except Exception as exc:
            return self._failure(exc, ())

    # address: "PUT /machine/tier"
    def set_tier(self, payload: dict) -> tuple[int, dict]:
        try:
            tier = parse_tier_choice(payload)
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, "invalid tier choice", str(exc))
        try:
            return 200, self._service.set_tier(tier)
        except Exception as exc:
            return self._failure(exc, ())

    @staticmethod
    def _failure(exc: Exception, passthrough: tuple) -> tuple[int, dict]:
        if isinstance(exc, ProfileNotFound):
            return _error(404, ERR_NOT_FOUND, "no machine profile", str(exc))
        if isinstance(exc, AssessConflict):
            return _error(409, ERR_CONFLICT, "assessment conflict", str(exc))
        if isinstance(exc, PortFailure):
            if exc.label in passthrough:
                return exc.label, exc.body
            return _error(500, ERR_INTERNAL, "internal error", f"port returned {exc.label}")
        traceback.print_exc(file=sys.stderr)
        return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)
