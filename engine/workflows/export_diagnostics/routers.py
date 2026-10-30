from __future__ import annotations

import sys
import traceback

from .adapters import BundleStore, LogFolder, NameSource, SettingsPort, SystemClock
from .entities import (
    BundleNotFound,
    ExportDiagnosticsConfig,
    ExportInvalid,
    parse_bundle_ref,
    parse_export_request,
)
from .services import ExportDiagnosticsService

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_INTERNAL = "ERR_INTERNAL"


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


class ExportDiagnosticsRouter:
    """Mỗi phương thức là một điểm giao tiếp; tên = khóa endpoint trong api_contract. get_settings_local: lối vào Router của manage_settings."""

    def __init__(self, config: ExportDiagnosticsConfig, get_settings_local, event_log, *, logs=None, store=None, names=None):
        self._config = config
        self._service = ExportDiagnosticsService(
            config,
            logs or LogFolder(config.log_file_suffix, config.read_chunk_bytes),
            store or BundleStore(config.exports_dir, config.bundle_name_pattern, config.temp_suffix),
            SettingsPort(get_settings_local),
            names or NameSource(SystemClock(), config.bundle_prefix, config.bundle_suffix, config.bundle_random_bytes),
            event_log,
        )

    # address: "POST /diagnostics/export"
    def export_bundle(self, payload: dict) -> tuple[int, dict]:
        try:
            request = parse_export_request(payload)
            return 200, self._service.export(request)
        except ExportInvalid as exc:
            return _error(400, ERR_VALIDATION, "invalid export request", str(exc))
        except Exception as exc:
            return self._internal(exc)

    # address: "GET /diagnostics/download"
    def download_bundle(self, payload: dict) -> tuple[int, dict]:
        try:
            ref = parse_bundle_ref(payload, self._config)
            return 200, self._service.fetch(ref)
        except ExportInvalid as exc:
            return _error(400, ERR_VALIDATION, "invalid bundle name", str(exc))
        except BundleNotFound:
            return _error(404, ERR_NOT_FOUND, "no such diagnostic bundle")
        except Exception as exc:
            return self._internal(exc)

    @staticmethod
    def _internal(exc: Exception) -> tuple[int, dict]:
        traceback.print_exc(file=sys.stderr)
        return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)
