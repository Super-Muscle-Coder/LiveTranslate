from __future__ import annotations

import threading
import tomllib
from pathlib import Path

from .entities import DeviceInfo, DeviceUnavailable, ProbeNoData, ProbeOpenFailed

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
INT16_BYTES = 2


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


def _sounddevice():
    # Import lười: thiếu PortAudio không làm sập việc import module (và bộ test).
    try:
        import sounddevice
    except (ImportError, OSError) as exc:
        raise DeviceUnavailable(f"audio backend not available: {type(exc).__name__}") from exc
    return sounddevice


class SoundDeviceBackend:
    def list_input_devices(self) -> list[DeviceInfo]:
        sd = _sounddevice()
        try:
            devices = sd.query_devices()
            host_apis = sd.query_hostapis()
            try:
                default_index = int(sd.query_devices(kind="input")["index"])
            except Exception:
                default_index = -1
        except Exception as exc:
            raise DeviceUnavailable(f"cannot list devices: {type(exc).__name__}") from exc
        return [
            DeviceInfo(
                index=index,
                name=info["name"],
                host_api=host_apis[info["hostapi"]]["name"],
                max_input_channels=int(info["max_input_channels"]),
                default_samplerate=float(info["default_samplerate"]),
                is_default=index == default_index,
            )
            for index, info in enumerate(devices)
            if info["max_input_channels"] > 0
        ]

    def record(self, device_index: int, samplerate: int, channels: int, frames: int, timeout_s: float) -> bytes:
        """Thu đúng `frames` khung ở tần số gốc, int16 xen kẽ kênh. Ném ProbeOpenFailed / ProbeNoData."""
        sd = _sounddevice()
        parts: list[bytes] = []
        state = {"frames": 0}
        done = threading.Event()

        def callback(indata, frame_count, time_info, status):
            if done.is_set():
                return
            parts.append(bytes(indata))
            state["frames"] += frame_count
            if state["frames"] >= frames:
                done.set()

        stream = None
        try:
            try:
                stream = sd.RawInputStream(
                    samplerate=samplerate, device=device_index, channels=channels, dtype="int16", callback=callback
                )
                stream.start()
            except (sd.PortAudioError, ValueError, OSError) as exc:
                raise ProbeOpenFailed(f"cannot open input stream: {type(exc).__name__}") from exc
            if not done.wait(timeout_s):
                raise ProbeNoData("no audio data within the time limit")
        finally:
            if stream is not None:
                for action in (stream.abort, stream.close):
                    try:
                        action()
                    except Exception:
                        pass
        return b"".join(parts)[: frames * channels * INT16_BYTES]
