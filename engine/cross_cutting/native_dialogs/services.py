from __future__ import annotations

from .adapters import DialogBackend
from .config import NativeDialogsConfig


def sanitize_name(raw: str, config: NativeDialogsConfig) -> str:
    leaf = raw.replace("\\", "/").rsplit("/", 1)[-1]
    forbidden = set(config.forbidden_name_chars)
    cleaned = "".join(ch for ch in leaf if ch not in forbidden and ord(ch) >= 32).strip().strip(".")
    cleaned = cleaned[: config.max_save_name_chars].strip().strip(".")
    return cleaned or config.default_save_name


class NativeDialogsService:
    def __init__(self, config: NativeDialogsConfig, backend: DialogBackend) -> None:
        self._config = config
        self._backend = backend

    def pick_pack_archive(self) -> dict:
        return {"path": self._backend.choose_open(self._config.pack_filter_label, self._config.pack_filter_pattern)}

    def pick_save_path(self, suggested_name) -> dict:
        if not isinstance(suggested_name, str):
            raise ValueError("suggested_name must be a string")
        return {"path": self._backend.choose_save(sanitize_name(suggested_name, self._config))}

    def open_system_settings(self, target) -> None:
        uri = self._config.system_settings_targets.get(target) if isinstance(target, str) else None
        if uri is None:
            raise ValueError("target must be 'microphone_privacy'")
        self._backend.open_uri(uri)
