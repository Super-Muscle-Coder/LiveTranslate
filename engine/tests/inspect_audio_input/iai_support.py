"""Đối tượng giả cho test inspect_audio_input (không cần phần cứng âm thanh)."""
from __future__ import annotations

import numpy as np

from workflows.inspect_audio_input.adapters import read_workflow_configs
from workflows.inspect_audio_input.entities import (
    DeviceInfo,
    DeviceUnavailable,
    InspectAudioInputConfig,
    ProbeNoData,
    ProbeOpenFailed,
)
from workflows.inspect_audio_input.routers import InspectAudioInputRouter


def build_config(**overrides) -> InspectAudioInputConfig:
    return InspectAudioInputConfig.from_values({**read_workflow_configs(), **overrides})


def make_device(index, name, host_api, rate, channels=2, is_default=False) -> DeviceInfo:
    return DeviceInfo(index, name, host_api, channels, float(rate), is_default)


class FakeBackend:
    """record trả mảng do `signal(rate, channels, frames)` dựng (hoặc ném lỗi theo `errors` từng lần gọi)."""

    def __init__(self, devices=None, signal=None, errors=None):
        self.devices = devices if devices is not None else [make_device(0, "Mic", "Windows WASAPI", 16000, is_default=True)]
        self.signal = signal or (lambda rate, channels, frames: np.zeros(frames * channels, dtype="<i2"))
        self.errors = list(errors or [])
        self.list_error: str | None = None
        self.calls: list[tuple] = []

    def list_input_devices(self):
        if self.list_error:
            raise DeviceUnavailable(self.list_error)
        return list(self.devices)

    def record(self, device_index, samplerate, channels, frames, timeout_s):
        self.calls.append((device_index, samplerate, channels, frames, timeout_s))
        if self.errors:
            error = self.errors.pop(0)
            if error is not None:
                raise error
        return np.asarray(self.signal(samplerate, channels, frames), dtype="<i2").tobytes()


def make_router(backend=None, **config_overrides) -> InspectAudioInputRouter:
    return InspectAudioInputRouter(build_config(**config_overrides), backend or FakeBackend())


def probe(router, name=None, host_api=None, duration_ms=1000):
    return router.probe_device({"device_name": name, "host_api": host_api, "duration_ms": duration_ms})


def constant(value: int):
    return lambda rate, channels, frames: np.full(frames * channels, value, dtype="<i2")


__all__ = ["FakeBackend", "ProbeNoData", "ProbeOpenFailed", "build_config", "constant", "make_device", "make_router", "probe"]
