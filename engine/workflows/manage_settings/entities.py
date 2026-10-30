from __future__ import annotations

import math
import re
from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
SETTINGS_KEYS = (
    "ui_language", "direction", "input_device_name", "input_host_api", "subtitle_font_scale",
    "subtitle_theme", "show_source_line", "measurement_mode", "glossary_enabled",
)
DIRECTION_KEYS = ("source_lang", "target_lang")
THEMES = ("light", "dark", "system")


class SettingsInvalid(Exception):
    """Cài đặt sai hình dạng hoặc vi phạm ràng buộc; message là lý do ngắn."""


@dataclass(frozen=True)
class ManageSettingsConfig:
    # Giá trị ranh giới (environment_config).
    settings_file: str
    # Giá trị nội bộ (configs.toml).
    default_ui_language: str
    default_source_lang: str
    default_target_lang: str
    default_subtitle_font_scale: float
    default_subtitle_theme: str
    default_show_source_line: bool
    default_measurement_mode: bool
    default_glossary_enabled: bool
    font_scale_min: float
    font_scale_max: float
    device_text_max_chars: int
    language_code_pattern: str

    @classmethod
    def from_values(cls, settings_file: str, font_scale_range: dict, internal: dict) -> "ManageSettingsConfig":
        """font_scale_range: shared_values.subtitle_font_scale_range ({min, max}), nguồn duy nhất của dải cỡ chữ."""
        return cls(
            settings_file=settings_file,
            font_scale_min=float(font_scale_range["min"]), font_scale_max=float(font_scale_range["max"]),
            **internal,
        )


@dataclass(frozen=True)
class UserSettings:
    ui_language: str
    source_lang: str
    target_lang: str
    input_device_name: str | None
    input_host_api: str | None
    subtitle_font_scale: float
    subtitle_theme: str
    show_source_line: bool
    measurement_mode: bool
    glossary_enabled: bool

    def as_dict(self) -> dict:
        return {
            "ui_language": self.ui_language,
            "direction": {"source_lang": self.source_lang, "target_lang": self.target_lang},
            "input_device_name": self.input_device_name,
            "input_host_api": self.input_host_api,
            "subtitle_font_scale": self.subtitle_font_scale,
            "subtitle_theme": self.subtitle_theme,
            "show_source_line": self.show_source_line,
            "measurement_mode": self.measurement_mode,
            "glossary_enabled": self.glossary_enabled,
        }


def default_settings(config: ManageSettingsConfig) -> UserSettings:
    return UserSettings(
        ui_language=config.default_ui_language,
        source_lang=config.default_source_lang,
        target_lang=config.default_target_lang,
        input_device_name=None,
        input_host_api=None,
        subtitle_font_scale=float(config.default_subtitle_font_scale),
        subtitle_theme=config.default_subtitle_theme,
        show_source_line=config.default_show_source_line,
        measurement_mode=config.default_measurement_mode,
        glossary_enabled=config.default_glossary_enabled,
    )


def _is_number(value) -> bool:
    # bool là con của int trong Python: loại tường minh.
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _device_text(value, key: str, limit: int) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise SettingsInvalid(f"{key} must be null or a non-empty string")
    if len(value) > limit:
        raise SettingsInvalid(f"{key} is longer than {limit} characters")
    return value


def settings_from_dict(value, config: ManageSettingsConfig) -> UserSettings:
    """Dựng cài đặt từ dữ liệu thô, chặt: đúng 9 khóa, đúng kiểu, đúng ràng buộc. Ném SettingsInvalid."""
    if not isinstance(value, dict) or set(value) != set(SETTINGS_KEYS):
        raise SettingsInvalid(f"user_settings must be an object with exactly the keys {', '.join(SETTINGS_KEYS)}")
    pattern = re.compile(config.language_code_pattern)

    def language(item, key: str) -> str:
        if not isinstance(item, str) or not pattern.fullmatch(item):
            raise SettingsInvalid(f"{key} is not a language code")
        return item

    direction = value["direction"]
    if not isinstance(direction, dict) or set(direction) != set(DIRECTION_KEYS):
        raise SettingsInvalid(f"direction must be an object with exactly the keys {', '.join(DIRECTION_KEYS)}")
    scale = value["subtitle_font_scale"]
    if not _is_number(scale) or not math.isfinite(scale):
        raise SettingsInvalid("subtitle_font_scale must be a finite number")
    if not config.font_scale_min <= scale <= config.font_scale_max:
        raise SettingsInvalid(f"subtitle_font_scale must be between {config.font_scale_min} and {config.font_scale_max}")
    theme = value["subtitle_theme"]
    if not isinstance(theme, str) or theme not in THEMES:
        raise SettingsInvalid(f"subtitle_theme must be one of {', '.join(THEMES)}")
    for key in ("show_source_line", "measurement_mode", "glossary_enabled"):
        if not isinstance(value[key], bool):
            raise SettingsInvalid(f"{key} must be a boolean")
    name = _device_text(value["input_device_name"], "input_device_name", config.device_text_max_chars)
    host_api = _device_text(value["input_host_api"], "input_host_api", config.device_text_max_chars)
    if (name is None) != (host_api is None):
        raise SettingsInvalid("input_device_name and input_host_api must be both null or both set")
    return UserSettings(
        ui_language=language(value["ui_language"], "ui_language"),
        source_lang=language(direction["source_lang"], "direction.source_lang"),
        target_lang=language(direction["target_lang"], "direction.target_lang"),
        input_device_name=name,
        input_host_api=host_api,
        subtitle_font_scale=float(scale),
        subtitle_theme=theme,
        show_source_line=value["show_source_line"],
        measurement_mode=value["measurement_mode"],
        glossary_enabled=value["glossary_enabled"],
    )
