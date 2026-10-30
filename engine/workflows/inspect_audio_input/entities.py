from __future__ import annotations

from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
AUDIO_DEVICE_KEYS = ("name", "host_api", "max_input_channels", "default_sample_rate", "is_default")
PROBE_REQUEST_KEYS = ("device_name", "host_api", "duration_ms")
MIC_PROBE_RESULT_KEYS = ("status", "rms_dbfs", "native_sample_rate", "low_quality_bluetooth_suspected")

STATUS_OK = "ok"
STATUS_DIGITAL_SILENCE = "digital_silence"
STATUS_TOO_QUIET = "too_quiet"
STATUS_OPEN_FAILED = "open_failed"


class DeviceUnavailable(Exception):
    """Thiết bị không có trong danh sách (hoặc không liệt kê được thiết bị)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


class ProbeOpenFailed(Exception):
    """Thiết bị có nhưng không mở hoặc không đọc được."""


class ProbeNoData(ProbeOpenFailed):
    """Mở được nhưng không có đủ dữ liệu trong thời hạn."""


@dataclass(frozen=True)
class DeviceInfo:
    index: int
    name: str
    host_api: str
    max_input_channels: int
    default_samplerate: float
    is_default: bool


@dataclass(frozen=True)
class InspectAudioInputConfig:
    probe_min_ms: int
    probe_max_ms: int
    probe_discard_head_ms: int
    probe_open_timeout_ms: int
    too_quiet_rms_dbfs: float
    low_quality_native_rate_hz: int
    dbfs_full_scale: int
    dbfs_decimals: int
    mono_fallback_max_channels: int
    listed_host_apis: tuple
    hidden_name_prefix: str

    @classmethod
    def from_values(cls, internal: dict) -> "InspectAudioInputConfig":
        values = dict(internal)
        values["listed_host_apis"] = tuple(values["listed_host_apis"])
        return cls(**values)

    def lists(self, device: "DeviceInfo") -> bool:
        """Thiết bị có được liệt kê và thăm dò không (A8)."""
        return (
            device.max_input_channels >= 1
            and device.host_api in self.listed_host_apis
            and not device.name.startswith(self.hidden_name_prefix)
        )


def make_audio_device(info: DeviceInfo) -> dict:
    return {
        "name": info.name,
        "host_api": info.host_api,
        "max_input_channels": info.max_input_channels,
        "default_sample_rate": int(round(info.default_samplerate)),
        "is_default": info.is_default,
    }


def make_probe_result(status: str, rms_dbfs: float | None, native_sample_rate: int | None, low_quality: bool) -> dict:
    return {
        "status": status,
        "rms_dbfs": rms_dbfs,
        "native_sample_rate": native_sample_rate,
        "low_quality_bluetooth_suspected": low_quality,
    }
