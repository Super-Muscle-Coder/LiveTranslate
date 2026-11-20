from __future__ import annotations

from dataclasses import dataclass

KEYS = (
    "pack_filter_label", "pack_filter_pattern", "default_save_name", "max_save_name_chars", "forbidden_name_chars",
    "system_settings_targets",
)


@dataclass(frozen=True)
class NativeDialogsConfig:
    pack_filter_label: str
    pack_filter_pattern: str
    default_save_name: str
    max_save_name_chars: int
    forbidden_name_chars: str
    system_settings_targets: dict

    @classmethod
    def from_values(cls, values: dict) -> "NativeDialogsConfig":
        if set(values) != set(KEYS):
            raise ValueError(f"[native_dialogs] must have exactly the keys {', '.join(KEYS)}")
        return cls(**{key: values[key] for key in KEYS})
