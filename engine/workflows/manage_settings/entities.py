from __future__ import annotations

import math
import re
from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
SETTINGS_KEYS = (
    "ui_language", "direction", "session_mode", "conversation_languages", "read_language", "input_device_name",
    "input_host_api", "subtitle_font_scale", "subtitle_theme", "ui_theme", "show_source_line", "measurement_mode", "glossary_enabled",
)
# Ba trường thêm ở hợp đồng 2.0.0: tệp cài đặt do bản cũ ghi có thể thiếu chúng và vẫn hợp lệ (nhận mặc định).
SETTINGS_KEYS_ADDED_IN_V2 = ("session_mode", "conversation_languages", "read_language")
# Khóa thêm ở hợp đồng 2.7.0: tệp cũ thiếu nó vẫn hợp lệ (nhận mặc định, không suy từ subtitle_theme, không ghi đè tệp).
SETTINGS_KEYS_ADDED_IN_V2_7 = ("ui_theme",)
SESSION_MODES = ("one_way", "conversation")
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
    vietnamese_locale_prefix: str
    ui_language_for_vietnamese_locale: str
    ui_language_for_other_locale: str
    default_session_mode: str
    default_source_lang: str
    default_target_lang: str
    default_subtitle_font_scale: float
    default_subtitle_theme: str
    default_ui_theme: str
    default_show_source_line: bool
    default_measurement_mode: bool
    default_glossary_enabled: bool
    font_scale_min: float
    font_scale_max: float
    device_text_max_chars: int
    language_code_pattern: str
    # Giá trị môi trường (E-014b): tên ngôn ngữ hiển thị của hệ điều hành (ví dụ 'vi-VN') do Main đọc; None = không xác định.
    system_locale: str | None = None

    @classmethod
    def from_values(
        cls, settings_file: str, font_scale_range: dict, internal: dict, system_locale: str | None = None,
    ) -> "ManageSettingsConfig":
        """font_scale_range: shared_values.subtitle_font_scale_range ({min, max}), nguồn duy nhất của dải cỡ chữ."""
        if system_locale is not None and not isinstance(system_locale, str):
            raise ValueError("system_locale must be a string or None")
        return cls(
            settings_file=settings_file,
            font_scale_min=float(font_scale_range["min"]), font_scale_max=float(font_scale_range["max"]),
            system_locale=system_locale, **internal,
        )


@dataclass(frozen=True)
class UserSettings:
    ui_language: str
    source_lang: str
    target_lang: str
    session_mode: str
    conversation_languages: tuple
    read_language: str | None
    input_device_name: str | None
    input_host_api: str | None
    subtitle_font_scale: float
    subtitle_theme: str
    ui_theme: str
    show_source_line: bool
    measurement_mode: bool
    glossary_enabled: bool

    def as_dict(self) -> dict:
        return {
            "ui_language": self.ui_language,
            "direction": {"source_lang": self.source_lang, "target_lang": self.target_lang},
            "session_mode": self.session_mode,
            "conversation_languages": list(self.conversation_languages),
            "read_language": self.read_language,
            "input_device_name": self.input_device_name,
            "input_host_api": self.input_host_api,
            "subtitle_font_scale": self.subtitle_font_scale,
            "subtitle_theme": self.subtitle_theme,
            "ui_theme": self.ui_theme,
            "show_source_line": self.show_source_line,
            "measurement_mode": self.measurement_mode,
            "glossary_enabled": self.glossary_enabled,
        }


def ui_language_for_locale(locale_name: str | None, config: ManageSettingsConfig) -> str:
    """Ngôn ngữ giao diện mặc định theo ngôn ngữ hiển thị của hệ điều hành: tên bắt đầu bằng vietnamese_locale_prefix -> ui_language_for_vietnamese_locale,
    tên khác -> ui_language_for_other_locale, không xác định -> default_ui_language. Ba giá trị lấy từ configs.toml (quy ước 2: mọi con số/mã có tên)."""
    if not isinstance(locale_name, str) or not locale_name.strip():
        return config.default_ui_language
    if locale_name.strip().lower().startswith(config.vietnamese_locale_prefix):
        return config.ui_language_for_vietnamese_locale
    return config.ui_language_for_other_locale


def default_settings(config: ManageSettingsConfig) -> UserSettings:
    """Mặc định khi chưa có tệp (hoặc tệp hỏng). ui_language theo hệ điều hành chỉ ở đây: giá trị đã lưu trong tệp luôn thắng."""
    return UserSettings(
        ui_language=ui_language_for_locale(config.system_locale, config),
        source_lang=config.default_source_lang,
        target_lang=config.default_target_lang,
        session_mode=config.default_session_mode,
        conversation_languages=(),
        read_language=None,
        input_device_name=None,
        input_host_api=None,
        subtitle_font_scale=float(config.default_subtitle_font_scale),
        subtitle_theme=config.default_subtitle_theme,
        ui_theme=config.default_ui_theme,
        show_source_line=config.default_show_source_line,
        measurement_mode=config.default_measurement_mode,
        glossary_enabled=config.default_glossary_enabled,
    )


def _v2_defaults(config: ManageSettingsConfig) -> dict:
    return {"session_mode": config.default_session_mode, "conversation_languages": [], "read_language": None}


def _v2_7_defaults(config: ManageSettingsConfig) -> dict:
    return {"ui_theme": config.default_ui_theme}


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


def settings_from_dict(value, config: ManageSettingsConfig, *, from_file: bool = False) -> UserSettings:
    """Dựng cài đặt từ dữ liệu thô, chặt: đúng 13 khóa, đúng kiểu, đúng ràng buộc. Ném SettingsInvalid.

    from_file=True (tệp do bản cũ ghi): thiếu ba khóa của 2.0.0 và ui_theme của 2.7.0 thì nhận mặc định, KHÔNG báo lỗi (hợp đồng, "Tương thích cài đặt"); khóa lạ vẫn bị từ chối.
    Dữ liệu người dùng gửi lên (PUT /settings) luôn phải đủ 13 khóa."""
    if from_file and isinstance(value, dict):
        value = {**_v2_defaults(config), **_v2_7_defaults(config), **value}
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
    ui_theme = value["ui_theme"]
    if not isinstance(ui_theme, str) or ui_theme not in THEMES:
        raise SettingsInvalid(f"ui_theme must be one of {', '.join(THEMES)}")
    for key in ("show_source_line", "measurement_mode", "glossary_enabled"):
        if not isinstance(value[key], bool):
            raise SettingsInvalid(f"{key} must be a boolean")
    name = _device_text(value["input_device_name"], "input_device_name", config.device_text_max_chars)
    host_api = _device_text(value["input_host_api"], "input_host_api", config.device_text_max_chars)
    if (name is None) != (host_api is None):
        raise SettingsInvalid("input_device_name and input_host_api must be both null or both set")
    mode = value["session_mode"]
    if not isinstance(mode, str) or mode not in SESSION_MODES:
        raise SettingsInvalid(f"session_mode must be one of {', '.join(SESSION_MODES)}")
    spoken = value["conversation_languages"]
    if not isinstance(spoken, list):
        raise SettingsInvalid("conversation_languages must be a list of language codes")
    spoken = tuple(language(item, "conversation_languages") for item in spoken)
    read = value["read_language"]
    read = None if read is None else language(read, "read_language")
    return UserSettings(
        ui_language=language(value["ui_language"], "ui_language"),
        source_lang=language(direction["source_lang"], "direction.source_lang"),
        target_lang=language(direction["target_lang"], "direction.target_lang"),
        session_mode=mode,
        conversation_languages=spoken,
        read_language=read,
        input_device_name=name,
        input_host_api=host_api,
        subtitle_font_scale=float(scale),
        subtitle_theme=theme,
        ui_theme=ui_theme,
        show_source_line=value["show_source_line"],
        measurement_mode=value["measurement_mode"],
        glossary_enabled=value["glossary_enabled"],
    )
