"""Đối tượng giả và hàm dựng dữ liệu cho test capture_audio (không cần phần cứng âm thanh)."""
from __future__ import annotations

import threading
import time
import tomllib
import wave
from pathlib import Path

import numpy as np

from workflows.capture_audio.adapters import read_workflow_configs
from workflows.capture_audio.entities import CaptureAudioConfig, DeviceInfo, DeviceUnavailable
from workflows.capture_audio.routers import CaptureAudioRouter

ENGINE_DIR = Path(__file__).resolve().parents[2]
SESSION_ID = "s20261020T095300-a1b2"
CALLBACK_THREAD_NAME = "fake-pa-callback"

with open(ENGINE_DIR / "configs" / "shared_values.toml", "rb") as _f:
    SHARED_AUDIO_FORMAT = tomllib.load(_f)["audio_pcm_format"]

# Giá trị nội bộ rút ngắn để test chạy nhanh; vẫn là tên cấu hình thật của workflow.
FAST_INTERNAL = {
    "queue_max_blocks": 8,
    "queue_poll_ms": 5,
    "reopen_interval_ms": 30,
    "stop_join_timeout_ms": 3000,
    "digital_silence_notice_ms": 200,
    "dropped_notice_min_interval_ms": 60000,
    "drop_log_interval_ms": 60000,
}


def build_config(boundary_overrides: dict | None = None, **internal_overrides) -> CaptureAudioConfig:
    internal = {**read_workflow_configs(), **FAST_INTERNAL, **internal_overrides}
    boundary = {**SHARED_AUDIO_FORMAT, **(boundary_overrides or {})}
    return CaptureAudioConfig.from_values(boundary, internal)


def start_payload(session_id: str = SESSION_ID, **source_overrides) -> dict:
    source = {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0}
    source.update(source_overrides)
    return {"session_id": session_id, "source": source}


def file_payload(path, factor: float = 1.0, session_id: str = SESSION_ID) -> dict:
    return start_payload(session_id, kind="file", file_path=str(path), realtime_factor=factor)


def write_wav(path: Path, rate: int, samples: np.ndarray, channels: int = 1, sampwidth: int = 2) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(sampwidth)
        w.setframerate(rate)
        w.writeframes(samples.astype("<i2").tobytes() if sampwidth == 2 else bytes(len(samples) * sampwidth))
    return path


def sine(rate: int, seconds: float, amplitude: int = 8000, freq: float = 440.0) -> np.ndarray:
    t = np.arange(int(rate * seconds)) / rate
    return (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.int16)


def wait_for(condition, timeout: float = 5.0, interval: float = 0.005) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(interval)
    return condition()


class FakeClock:
    """Đồng hồ ảo: wait không ngủ thật, chỉ đẩy thời gian ảo tới hạn."""

    def __init__(self):
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds

    def wait(self, event: threading.Event, timeout_s: float) -> bool:
        if event.is_set():
            return True
        self.t += timeout_s
        return event.is_set()


class FakeLog:
    def __init__(self):
        self.records: list[dict] = []
        self._lock = threading.Lock()
        self.fail = False

    def emit(self, stage, event, **kwargs):
        if self.fail:
            raise OSError("disk full")
        with self._lock:
            self.records.append({"stage": stage, "event": event, "thread": threading.current_thread().name, **kwargs})

    def events(self, name: str) -> list[dict]:
        with self._lock:
            return [r for r in self.records if r["event"] == name]


class Collector:
    """Đầu nhận khối: ghi lại khối, thời điểm (đồng hồ ảo nếu có), có thể chậm, chặn, từ chối."""

    def __init__(self, clock: FakeClock | None = None, delay: float = 0.0, reject=None):
        self.chunks: list[dict] = []
        self.times: list[float] = []
        self.threads: list[str] = []
        self.clock = clock
        self.delay = delay
        self.reject = reject
        self.gate = threading.Event()
        self.gate.set()
        self.entered = threading.Event()

    def __call__(self, chunk: dict):
        self.threads.append(threading.current_thread().name)
        self.entered.set()
        if not self.gate.wait(10):
            raise RuntimeError("gate never released")
        if self.clock is not None:
            self.times.append(self.clock.now())
            if self.delay:
                self.clock.advance(self.delay)
        if self.reject is not None:
            outcome = self.reject(chunk)
            if outcome is not None:
                return outcome
        self.chunks.append(chunk)
        return None

    @property
    def pcm(self) -> bytes:
        return b"".join(c["pcm"] for c in self.chunks)


class NoticeCollector:
    def __init__(self, fail: bool = False):
        self.notices: list[dict] = []
        self.threads: list[str] = []
        self.fail = fail

    def __call__(self, notice: dict):
        self.threads.append(threading.current_thread().name)
        self.notices.append(notice)
        if self.fail:
            raise RuntimeError("notice sink broke")

    def codes(self) -> list[str]:
        return [n["code"] for n in self.notices]

    def with_code(self, code: str) -> list[dict]:
        return [n for n in self.notices if n["code"] == code]


class FakeStream:
    def __init__(self, backend, index, rate, channels, blocksize, on_block):
        self.backend = backend
        self.index, self.rate, self.channels, self.blocksize = index, rate, channels, blocksize
        self.on_block = on_block
        self.active = True
        self.closed = False

    def push(self, data: bytes, overflow: bool = False) -> None:
        """Mô phỏng callback PortAudio: chạy trên một thread tên CALLBACK_THREAD_NAME."""
        frames = len(data) // (2 * self.channels)
        done = threading.Event()

        def run():
            self.on_block(data, frames, overflow)
            done.set()

        thread = threading.Thread(target=run, name=CALLBACK_THREAD_NAME)
        thread.start()
        thread.join()

    def kill(self) -> None:
        self.active = False

    def close(self) -> None:
        self.closed = True
        self.active = False


class FakeBackend:
    def __init__(self, devices: list[DeviceInfo] | None = None):
        self.devices = devices if devices is not None else [make_device(0, "Mic", "WASAPI", 16000, is_default=True)]
        self.streams: list[FakeStream] = []
        self.open_calls: list[tuple] = []
        self.reject_channels: set[int] = set()
        self.fail_open = False
        self.list_error: str | None = None

    def list_input_devices(self):
        if self.list_error:
            raise DeviceUnavailable(self.list_error)
        return list(self.devices)

    def open_input(self, device_index, samplerate, channels, blocksize, on_block):
        self.open_calls.append((device_index, samplerate, channels, blocksize))
        if self.fail_open or channels in self.reject_channels:
            raise DeviceUnavailable("fake open failure")
        stream = FakeStream(self, device_index, samplerate, channels, blocksize, on_block)
        self.streams.append(stream)
        return stream

    @property
    def stream(self) -> FakeStream:
        return self.streams[-1]


def make_device(index, name, host_api, rate, channels=2, is_default=False) -> DeviceInfo:
    return DeviceInfo(index, name, host_api, channels, float(rate), is_default)


class Harness:
    """Router + các đối tượng giả; mọi lần thu bắt đầu đều được dừng khi dọn."""

    def __init__(self, backend=None, config=None, clock=None, chunk_sink=None, notice_sink=None, **router_kwargs):
        self.config = config or build_config()
        self.log = FakeLog()
        self.clock = clock
        self.chunks = chunk_sink or Collector(clock)
        self.notices = notice_sink or NoticeCollector()
        self.backend = backend if backend is not None else FakeBackend()
        kwargs = {"backend": self.backend, **router_kwargs}
        if clock is not None:
            kwargs["clock"] = clock
        self.router = CaptureAudioRouter(self.config, self.log, self.chunks, self.notices, **kwargs)
        self.sessions: list[str] = []

    def start(self, payload: dict):
        result = self.router.start_capture(payload)
        if result[0] == 200:
            self.sessions.append(payload["session_id"])
        return result

    def stop(self, session_id: str = SESSION_ID):
        return self.router.stop_capture({"session_id": session_id})

    def cleanup(self) -> None:
        for session_id in self.sessions:
            self.router.stop_capture({"session_id": session_id})
        self.sessions.clear()
