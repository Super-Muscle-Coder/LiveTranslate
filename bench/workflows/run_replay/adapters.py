from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
from datetime import datetime, timezone

from .entities import ClipAudio, ClipUnreadable, EngineResult, ResourceSample

STDERR_TAIL_CHARS = 400
ABORT_WAIT_S = 10
MS_PER_SECOND = 1000
PCM16_BYTES = 2
STAMP_FORMAT = "%Y%m%dt%H%M%S"


class RunFiles:
    """Hành động hệ tệp. Không quyết định gì: Services chọn đường dẫn và trình tự."""

    def is_dir(self, path: str) -> bool:
        return os.path.isdir(path)

    def is_file(self, path: str) -> bool:
        return os.path.isfile(path)

    def make_dirs(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)

    def make_new_dir(self, path: str) -> None:
        """Tạo thư mục phải chưa tồn tại; có rồi thì FileExistsError (mỗi lần lặp một data_root mới)."""
        os.mkdir(path)

    def make_temp_dir(self, prefix: str) -> str:
        return tempfile.mkdtemp(prefix=prefix)

    def remove_tree(self, path: str) -> None:
        shutil.rmtree(path, ignore_errors=True)

    def read_bytes(self, path: str) -> bytes | None:
        if not os.path.isfile(path):
            return None
        with open(path, "rb") as handle:
            return handle.read()

    def read_lines(self, path: str) -> list[str]:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read().splitlines()

    def write_text(self, path: str, text: str) -> None:
        with open(path, "x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def copy_file(self, source: str, destination: str) -> None:
        with open(source, "rb") as src, open(destination, "xb") as dst:
            shutil.copyfileobj(src, dst)


class Clock:
    def wall_ms(self) -> int:
        return int(time.time() * MS_PER_SECOND)

    def utc_stamp(self) -> str:
        return datetime.now(timezone.utc).strftime(STAMP_FORMAT)


class Notifier:
    """Dòng ghi chú cho người chạy, ra stderr (stdout chỉ dành cho kết quả JSON của Main)."""

    def note(self, message: str) -> None:
        sys.stderr.write(message + "\n")
        sys.stderr.flush()


class ClipAudioStore:
    """Đọc WAV PCM 16 bit một kênh, đổi về tần số đích bằng soxr, và ghi dòng âm thanh ghép. numpy/soxr nạp lười."""

    def load(self, path: str, target_rate_hz: int) -> ClipAudio:
        import numpy as np
        import soxr

        if not os.path.isfile(path):
            raise ClipUnreadable("missing")
        try:
            with wave.open(path, "rb") as handle:
                if handle.getnchannels() != 1 or handle.getsampwidth() != PCM16_BYTES or handle.getframerate() <= 0:
                    raise ClipUnreadable("format")
                rate = handle.getframerate()
                data = handle.readframes(handle.getnframes())
        except (wave.Error, EOFError, OSError) as exc:
            raise ClipUnreadable("format") from exc
        samples = np.frombuffer(data, dtype="<i2")
        if rate != target_rate_hz and len(samples):
            samples = soxr.resample(samples, rate, target_rate_hz, quality="HQ")
        samples = np.ascontiguousarray(samples, dtype="<i2")
        return ClipAudio(samples, int(len(samples)))

    def write_wav(self, path: str, parts: list, rate_hz: int) -> None:
        """`parts`: danh sách ClipAudio hoặc số nguyên (số mẫu im lặng), ghi lần lượt thành một WAV 1 kênh 16 bit."""
        import numpy as np

        with wave.open(path, "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(PCM16_BYTES)
            handle.setframerate(rate_hz)
            for part in parts:
                if isinstance(part, int):
                    handle.writeframes(np.zeros(part, dtype="<i2").tobytes())
                else:
                    handle.writeframes(part.samples.tobytes())


def _last_json_line(text: str) -> dict | None:
    for line in reversed(text.splitlines()):
        if line.strip():
            try:
                body = json.loads(line)
            except ValueError:
                return None
            return body if isinstance(body, dict) else None
    return None


def kill_tree(process: subprocess.Popen) -> None:
    """Giết tiến trình do chính bench khởi động và mọi con của nó (trình khởi chạy venv trên Windows sinh tiến trình con)."""
    import psutil

    try:
        root = psutil.Process(process.pid)
        victims = root.children(recursive=True) + [root]
    except psutil.NoSuchProcess:
        return
    for victim in victims:
        try:
            victim.kill()
        except psutil.Error:
            pass


class ResourceSampler:
    """Luồng nền lấy mẫu CPU/RSS của cây tiến trình engine mỗi `interval`.

    cpu_percent là phần trăm của máy mà tiến trình dùng: chia cho số nhân được giả lập (`len(cpus)`) khi có giới hạn,
    ngược lại cho số CPU logic của máy (R6 sửa theo audit B-002: chia cho số CPU logic dù có giới hạn thì thấp hơn thật).
    """

    def __init__(self, pid: int, interval_s: float, cpu_count: int, bytes_per_mb: int, clock: Clock,
                 cpus: list[int] | None) -> None:
        import psutil

        self._psutil = psutil
        self._root = psutil.Process(pid)
        self._interval_s = interval_s
        self._cpu_count = len(cpus) if cpus else cpu_count
        self._bytes_per_mb = bytes_per_mb
        self._clock = clock
        self._cpus = cpus
        self._known: dict[int, "psutil.Process"] = {}
        self._samples: list[ResourceSample] = []
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="resource-sampler", daemon=True)

    def start(self) -> None:
        self._take()          # lần đọc đầu của cpu_percent luôn là 0: gọi để mồi, bỏ kết quả
        self._thread.start()

    def stop(self) -> list[ResourceSample]:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join()
        return list(self._samples)

    def _loop(self) -> None:
        while not self._stop.wait(self._interval_s):
            sample = self._take()
            if sample is not None:
                self._samples.append(sample)

    def _tree(self) -> list:
        try:
            return [self._root] + self._root.children(recursive=True)
        except self._psutil.Error:
            return []

    def _take(self) -> ResourceSample | None:
        total_cpu = 0.0
        total_rss = 0
        alive = False
        for found in self._tree():
            process = self._known.setdefault(found.pid, found)
            try:
                if self._cpus is not None:
                    process.cpu_affinity(self._cpus)
                total_cpu += process.cpu_percent(None)
                total_rss += process.memory_info().rss
                alive = True
            except self._psutil.Error:
                continue
        if not alive:
            return None
        return ResourceSample(self._clock.wall_ms(), round(total_cpu / self._cpu_count, 2),
                              round(total_rss / self._bytes_per_mb, 1))


class EngineProcess:
    """Một tiến trình `engine replay` đang chạy: giới hạn nhân, lấy mẫu tài nguyên, chờ có hạn."""

    def __init__(self, popen: subprocess.Popen, started_wall_ms: int, clock: Clock, cpu_count: int) -> None:
        self._popen = popen
        self.started_wall_ms = started_wall_ms
        self._clock = clock
        self._cpu_count = cpu_count
        self._sampler: ResourceSampler | None = None
        self._cpus: list[int] | None = None

    @property
    def pid(self) -> int:
        return self._popen.pid

    def limit_cores(self, cpus: list[int], settle_ms: int, poll_ms: int) -> None:
        """Đặt affinity ngay sau Popen (Windows không cho đặt trước). Gọi lại trong `settle_ms` để bắt cả tiến trình con."""
        import psutil

        self._cpus = cpus
        deadline = time.monotonic() + settle_ms / MS_PER_SECOND
        while True:
            try:
                root = psutil.Process(self._popen.pid)
                for process in [root] + root.children(recursive=True):
                    try:
                        process.cpu_affinity(cpus)
                    except psutil.Error:
                        pass
            except psutil.Error:
                return
            if time.monotonic() >= deadline:
                return
            time.sleep(poll_ms / MS_PER_SECOND)

    def start_sampling(self, interval_ms: int, bytes_per_mb: int) -> None:
        self._sampler = ResourceSampler(self._popen.pid, interval_ms / MS_PER_SECOND, self._cpu_count, bytes_per_mb,
                                        self._clock, self._cpus)
        self._sampler.start()

    def stop_sampling(self) -> list[ResourceSample]:
        return self._sampler.stop() if self._sampler is not None else []

    def wait(self, timeout_s: float) -> EngineResult:
        return _finish(self._popen, timeout_s)

    def abort(self) -> None:
        kill_tree(self._popen)
        try:
            self._popen.communicate(timeout=ABORT_WAIT_S)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            pass


def _finish(popen: subprocess.Popen, timeout_s: float) -> EngineResult:
    try:
        out, err = popen.communicate(timeout=timeout_s)
        timed_out = False
    except subprocess.TimeoutExpired:
        kill_tree(popen)
        out, err = popen.communicate()
        timed_out = True
    return EngineResult(popen.returncode, _last_json_line(out or ""), (err or "")[-STDERR_TAIL_CHARS:].strip(),
                        timed_out)


class EngineRunner:
    """Khởi động tiến trình con engine. `command` là phần chạy được (Main chốt); Services thêm đối số (kể cả --mode cli)."""

    def __init__(self, command: list[str], clock: Clock) -> None:
        self._command = list(command)
        self._clock = clock

    def cpu_count(self) -> int:
        import psutil

        return psutil.cpu_count(logical=True) or 1

    def _start(self, arguments: list[str]) -> subprocess.Popen:
        return subprocess.Popen(
            self._command + arguments, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace",
        )

    def run_to_completion(self, arguments: list[str], timeout_s: float) -> EngineResult:
        try:
            popen = self._start(arguments)
        except OSError as exc:
            return EngineResult(None, None, f"engine cannot start: {type(exc).__name__}", False)
        return _finish(popen, timeout_s)

    def start(self, arguments: list[str]) -> EngineProcess:
        started = self._clock.wall_ms()
        popen = self._start(arguments)
        return EngineProcess(popen, started, self._clock, self.cpu_count())
