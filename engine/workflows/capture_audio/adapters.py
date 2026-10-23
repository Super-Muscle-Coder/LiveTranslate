from __future__ import annotations

import threading
import time
import tomllib
import wave
from pathlib import Path

import numpy as np

from .entities import DeviceInfo, DeviceUnavailable

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
WAV_SAMPLE_WIDTH_BYTES = 2


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SystemClock:
    """Đồng hồ đơn điệu và chờ có thể ngắt (quy ước 7)."""

    def now(self) -> float:
        return time.monotonic()

    def wait(self, event: threading.Event, timeout_s: float) -> bool:
        return event.wait(timeout_s)


def _sounddevice():
    # Import lười: thiếu PortAudio không làm sập việc import module (và bộ test).
    try:
        import sounddevice
    except (ImportError, OSError) as exc:
        raise DeviceUnavailable(f"audio backend not available: {type(exc).__name__}") from exc
    return sounddevice


class InputStreamHandle:
    def __init__(self, stream):
        self._stream = stream

    @property
    def active(self) -> bool:
        try:
            return bool(self._stream.active)
        except Exception:
            return False

    def close(self) -> None:
        try:
            self._stream.abort()
        except Exception:
            pass
        try:
            self._stream.close()
        except Exception:
            pass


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
        result = []
        for index, info in enumerate(devices):
            if info["max_input_channels"] <= 0:
                continue
            result.append(
                DeviceInfo(
                    index=index,
                    name=info["name"],
                    host_api=host_apis[info["hostapi"]]["name"],
                    max_input_channels=int(info["max_input_channels"]),
                    default_samplerate=float(info["default_samplerate"]),
                    is_default=index == default_index,
                )
            )
        return result

    def open_input(self, device_index: int, samplerate: int, channels: int, blocksize: int, on_block) -> InputStreamHandle:
        """on_block(data: bytes, frames: int, overflow: bool) chạy trên thread callback của PortAudio."""
        sd = _sounddevice()

        def callback(indata, frames, time_info, status):
            on_block(bytes(indata), frames, bool(status.input_overflow))

        stream = None
        try:
            stream = sd.RawInputStream(
                samplerate=samplerate, blocksize=blocksize, device=device_index,
                channels=channels, dtype="int16", callback=callback,
            )
            stream.start()
        except (sd.PortAudioError, ValueError, OSError) as exc:
            if stream is not None:
                InputStreamHandle(stream).close()
            raise DeviceUnavailable(f"cannot open input stream: {type(exc).__name__}") from exc
        return InputStreamHandle(stream)


class WavFile:
    def __init__(self, reader: wave.Wave_read):
        self._reader = reader
        self.sample_rate = reader.getframerate()
        self.channels = reader.getnchannels()

    @classmethod
    def open(cls, path: str) -> "WavFile":
        name = Path(path).name
        try:
            reader = wave.open(str(path), "rb")
        except FileNotFoundError:
            raise DeviceUnavailable(f"file not found: {name}") from None
        except (OSError, wave.Error, EOFError) as exc:
            raise DeviceUnavailable(f"cannot read file {name}: {type(exc).__name__}") from None
        if reader.getsampwidth() != WAV_SAMPLE_WIDTH_BYTES or reader.getcomptype() != "NONE":
            reader.close()
            raise DeviceUnavailable(f"file {name} is not 16-bit PCM WAV")
        if reader.getnchannels() < 1 or reader.getframerate() < 1:
            reader.close()
            raise DeviceUnavailable(f"file {name} has no usable audio format")
        return cls(reader)

    def read(self, frames: int) -> bytes:
        return self._reader.readframes(frames)

    def close(self) -> None:
        self._reader.close()


class Resampler:
    """Bọc soxr.ResampleStream: giữ trạng thái giữa các lần gọi; tần số vào bằng ra thì bỏ qua."""

    def __init__(self, in_rate: int, out_rate: int, quality: str):
        self.passthrough = in_rate == out_rate
        self._stream = None
        if not self.passthrough:
            import soxr

            self._stream = soxr.ResampleStream(in_rate, out_rate, 1, dtype="int16", quality=quality)

    def process(self, samples: np.ndarray, last: bool = False) -> np.ndarray:
        if self.passthrough:
            return samples
        out = self._stream.resample_chunk(samples, last=last)
        return np.asarray(out, dtype=np.int16).reshape(-1)
