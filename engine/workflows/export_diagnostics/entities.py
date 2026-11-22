from __future__ import annotations

import json
import re
from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
EXPORT_REQUEST_KEYS = ("target_path",)
BUNDLE_REF_KEYS = ("file_name",)
DIAGNOSTIC_BUNDLE_KEYS = ("zip_path", "size_bytes", "files_included")
DIAGNOSTIC_FILE_KEYS = ("file_name", "content")
USER_SETTINGS_KEYS = (
    "ui_language", "direction", "session_mode", "conversation_languages", "read_language", "input_device_name",
    "input_host_api", "subtitle_font_scale", "subtitle_theme", "ui_theme", "show_source_line", "measurement_mode", "glossary_enabled",
)


class ExportInvalid(Exception):
    """Yêu cầu sai hình dạng hoặc tên tệp không hợp lệ (ERR_VALIDATION)."""


class BundleNotFound(Exception):
    """Không có gói khớp tên (ERR_NOT_FOUND)."""


class SettingsUnavailable(Exception):
    """manage_settings không trả được cài đặt."""


@dataclass(frozen=True)
class ExportDiagnosticsConfig:
    # Giá trị ranh giới (environment_config) và cờ do Main trao theo chế độ.
    log_dir: str
    exports_dir: str
    accept_target_path: bool
    # Giá trị nội bộ (configs.toml).
    max_bundle_bytes: int
    keep_bundles: int
    bundle_prefix: str
    bundle_suffix: str
    bundle_random_bytes: int
    bundle_name_pattern: str
    log_file_suffix: str
    log_entry_prefix: str
    settings_entry_name: str
    text_field: str
    read_chunk_bytes: int
    temp_suffix: str

    @classmethod
    def from_values(cls, log_dir: str, exports_dir: str, accept_target_path: bool, internal: dict) -> "ExportDiagnosticsConfig":
        config = cls(log_dir=log_dir, exports_dir=exports_dir, accept_target_path=accept_target_path, **internal)
        if config.max_bundle_bytes <= 0 or config.keep_bundles < 1 or config.bundle_random_bytes < 1 or config.read_chunk_bytes <= 0:
            raise ValueError("max_bundle_bytes, keep_bundles, bundle_random_bytes and read_chunk_bytes must be positive")
        return config

    @property
    def name_re(self) -> re.Pattern:
        return re.compile(self.bundle_name_pattern)


@dataclass(frozen=True)
class ExportRequest:
    target_path: str | None


@dataclass(frozen=True)
class BundleRef:
    file_name: str


@dataclass(frozen=True)
class LogFileInfo:
    name: str
    path: str
    size: int
    mtime: float


def parse_export_request(value) -> ExportRequest:
    if not isinstance(value, dict) or set(value) != set(EXPORT_REQUEST_KEYS):
        raise ExportInvalid("export_request must be an object with exactly the key target_path")
    target = value["target_path"]
    if target is not None and (not isinstance(target, str) or not target.strip()):
        raise ExportInvalid("target_path must be null or a non-empty string")
    return ExportRequest(target)


def parse_bundle_ref(value, config: ExportDiagnosticsConfig) -> BundleRef:
    if not isinstance(value, dict) or set(value) != set(BUNDLE_REF_KEYS):
        raise ExportInvalid("bundle_ref must be an object with exactly the key file_name")
    name = value["file_name"]
    if not isinstance(name, str) or not config.name_re.fullmatch(name):
        raise ExportInvalid("file_name does not match a diagnostic bundle name")
    return BundleRef(name)


def user_settings_dict(raw) -> dict:
    """Bên tiêu thụ output của manage_settings: chỉ giữ đúng các khóa của user_settings, bỏ trường thừa."""
    if not isinstance(raw, dict) or not set(USER_SETTINGS_KEYS) <= set(raw):
        raise SettingsUnavailable("settings do not have the user_settings keys")
    return {key: raw[key] for key in USER_SETTINGS_KEYS}


def sanitize_log_line(line: str, text_field: str) -> str | None:
    """Một dòng nhật ký -> dòng đã xóa chữ (text = null). Dòng không phải đối tượng JSON hợp lệ (hỏng, dở dang) -> None: bị bỏ, không chép thô."""
    stripped = line.strip()
    if not stripped:
        return None
    try:
        event = json.loads(stripped)
    except (ValueError, RecursionError):
        return None
    if not isinstance(event, dict):
        return None
    if text_field in event:
        event[text_field] = None
    try:
        return json.dumps(event, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except ValueError:  # NaN/Infinity nằm trong dòng: không phải JSON chuẩn, bỏ
        return None


def make_bundle(zip_path: str, size_bytes: int, files_included: int) -> dict:
    return {"zip_path": zip_path, "size_bytes": size_bytes, "files_included": files_included}


def make_diagnostic_file(file_name: str, content: bytes) -> dict:
    return {"file_name": file_name, "content": content}
