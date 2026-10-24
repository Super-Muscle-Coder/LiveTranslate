from __future__ import annotations

import sys
import traceback

from .adapters import SettingsStore
from .entities import ManageSettingsConfig, SettingsInvalid, settings_from_dict
from .services import ManageSettingsService

ERR_VALIDATION = "ERR_VALIDATION"
ERR_INTERNAL = "ERR_INTERNAL"


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


class ManageSettingsRouter:
    """Mỗi phương thức là một điểm giao tiếp của manage_settings; tên = khóa endpoint trong api_contract."""

    def __init__(self, config: ManageSettingsConfig, *, store=None):
        self._config = config
        self._service = ManageSettingsService(config, store or SettingsStore(config.settings_file))

    # address: "GET /settings"
    def get_settings(self) -> tuple[int, dict]:
        try:
            return 200, self._service.get().as_dict()
        except Exception as exc:
            return self._internal(exc)

    # address: "PUT /settings"
    def save_settings(self, payload: dict) -> tuple[int, dict]:
        try:
            settings = settings_from_dict(payload, self._config)
        except SettingsInvalid as exc:
            return _error(400, ERR_VALIDATION, "invalid settings", str(exc))
        try:
            return 200, self._service.save(settings).as_dict()
        except Exception as exc:
            return self._internal(exc)

    # address: "get_user_settings"
    def get_settings_local(self) -> tuple[int, dict]:
        return self.get_settings()

    @staticmethod
    def _internal(exc: Exception) -> tuple[int, dict]:
        traceback.print_exc(file=sys.stderr)
        return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)
