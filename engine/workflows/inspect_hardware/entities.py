from __future__ import annotations

from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
HARDWARE_REPORT_KEYS = (
    "os_name", "os_build", "cpu_name", "cpu_physical_cores", "cpu_logical_threads", "cpu_has_avx2", "ram_total_mb",
    "ram_stick_count", "ram_channel_mode", "disk_free_mb", "webview2_version", "power_source",
)
CHANNEL_MODES = ("single", "dual_or_more", "unknown")
POWER_SOURCES = ("ac", "battery", "unknown")
CHANNEL_SINGLE = "single"
CHANNEL_MULTI = "dual_or_more"
CHANNEL_UNKNOWN = "unknown"
POWER_AC = "ac"
POWER_BATTERY = "battery"
POWER_UNKNOWN = "unknown"
BYTES_PER_MB = 1024 * 1024


class HardwareUnreadable(Exception):
    """Một trường số bắt buộc (nhân, RAM, ổ đĩa) không đọc được: ERR_INTERNAL."""


@dataclass(frozen=True)
class InspectHardwareConfig:
    # Giá trị ranh giới.
    data_root: str
    # Giá trị nội bộ (configs.toml).
    wmi_timeout_s: float
    windows_11_min_build: int
    processor_feature_avx2: int
    ac_line_offline: int
    ac_line_online: int
    cpu_registry_key: str
    cpu_registry_value: str
    webview2_registry_key: str
    webview2_registry_value: str
    webview2_absent_version: str
    unknown_text: str

    @classmethod
    def from_values(cls, data_root: str, internal: dict) -> "InspectHardwareConfig":
        config = cls(data_root=data_root, **internal)
        if config.wmi_timeout_s <= 0:
            raise ValueError("wmi_timeout_s must be positive")
        return config


@dataclass(frozen=True)
class HardwareReport:
    os_name: str
    os_build: str
    cpu_name: str
    cpu_physical_cores: int
    cpu_logical_threads: int
    cpu_has_avx2: bool
    ram_total_mb: int
    ram_stick_count: int | None
    ram_channel_mode: str
    disk_free_mb: int
    webview2_version: str | None
    power_source: str

    def as_dict(self) -> dict:
        """Hình dạng chặt của hardware_report: đủ 12 khóa, đúng kiểu, thuộc tập cho phép."""
        data = {key: getattr(self, key) for key in HARDWARE_REPORT_KEYS}
        validate_report_dict(data)
        return data


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_report_dict(data: dict) -> None:
    if set(data) != set(HARDWARE_REPORT_KEYS):
        raise ValueError("hardware_report must have exactly the contract keys")
    for key in ("os_name", "os_build", "cpu_name"):
        if not isinstance(data[key], str):
            raise ValueError(f"{key} must be a string")
    for key in ("cpu_physical_cores", "cpu_logical_threads", "ram_total_mb", "disk_free_mb"):
        if not _is_int(data[key]):
            raise ValueError(f"{key} must be an integer")
    if not isinstance(data["cpu_has_avx2"], bool):
        raise ValueError("cpu_has_avx2 must be a boolean")
    if data["ram_stick_count"] is not None and not _is_int(data["ram_stick_count"]):
        raise ValueError("ram_stick_count must be an integer or null")
    if data["webview2_version"] is not None and not isinstance(data["webview2_version"], str):
        raise ValueError("webview2_version must be a string or null")
    if data["ram_channel_mode"] not in CHANNEL_MODES:
        raise ValueError("ram_channel_mode is not in the allowed set")
    if data["power_source"] not in POWER_SOURCES:
        raise ValueError("power_source is not in the allowed set")


def channel_mode(stick_count: int | None) -> str:
    if stick_count is None or stick_count < 1:
        return CHANNEL_UNKNOWN
    return CHANNEL_SINGLE if stick_count == 1 else CHANNEL_MULTI


def power_source(ac_line_status: int | None, config: InspectHardwareConfig) -> str:
    if ac_line_status == config.ac_line_online:
        return POWER_AC
    if ac_line_status == config.ac_line_offline:
        return POWER_BATTERY
    return POWER_UNKNOWN


def os_name_for(major: int | None, build: int | None, config: InspectHardwareConfig) -> str:
    if major == 10 and build is not None:
        return "Windows 11" if build >= config.windows_11_min_build else "Windows 10"
    return config.unknown_text if major is None else f"Windows {major}"
