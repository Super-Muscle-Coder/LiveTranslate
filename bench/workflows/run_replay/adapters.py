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

from typing import Callable

from .entities import BrowserUnavailable, ClipAudio, ClipUnreadable, EngineResult, ResourceSample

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

    def try_read(self, path: str) -> bytes | None:
        """Đọc nếu có thể; chưa có tệp hoặc tệp đang bị khóa (Windows) thì None để lần hỏi sau thử lại."""
        try:
            with open(path, "rb") as handle:
                return handle.read()
        except OSError:
            return None

    def remove_file(self, path: str) -> None:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass

    def list_files(self, directory: str, prefix: str, suffix: str) -> list[str]:
        """Tên tệp (không phải đường dẫn) trong `directory` bắt đầu bằng `prefix`, kết thúc bằng `suffix`, theo thứ tự tên."""
        if not os.path.isdir(directory):
            return []
        return sorted(n for n in os.listdir(directory)
                      if n.startswith(prefix) and n.endswith(suffix) and os.path.isfile(os.path.join(directory, n)))


class Clock:
    def wall_ms(self) -> int:
        return int(time.time() * MS_PER_SECOND)

    def utc_stamp(self) -> str:
        return datetime.now(timezone.utc).strftime(STAMP_FORMAT)

    def monotonic(self) -> float:
        return time.monotonic()

    def sleep_ms(self, milliseconds: int) -> None:
        time.sleep(milliseconds / MS_PER_SECOND)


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
        self.tick: Callable[[], None] | None = None     # móc mỗi lần lấy mẫu (run-ui: ghim lại cây trình duyệt)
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
        if self.tick is not None:
            try:
                self.tick()
            except Exception:  # noqa: BLE001 - móc phụ không bao giờ được làm hỏng việc lấy mẫu
                pass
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


class _Drain:
    """Luồng đọc liên tục một ống của tiến trình con. Cần vì `run-ui` chờ tệp sẵn sàng trước khi gọi wait():
    ống đầy thì engine bị chặn khi ghi stderr."""

    def __init__(self, stream) -> None:
        self._chunks: list[str] = []
        self._thread = threading.Thread(target=self._read, args=(stream,), name="engine-drain", daemon=True)
        if stream is not None:
            self._thread.start()

    def _read(self, stream) -> None:
        try:
            for chunk in iter(lambda: stream.read(4096), ""):
                self._chunks.append(chunk)
        except (OSError, ValueError):
            pass

    def collect(self, timeout_s: float) -> str:
        if self._thread.is_alive():
            self._thread.join(timeout_s)
        return "".join(self._chunks)


class EngineProcess:
    """Một tiến trình engine (`replay` hay `replay-web`) đang chạy: giới hạn nhân, lấy mẫu tài nguyên, chờ có hạn."""

    def __init__(self, popen: subprocess.Popen, started_wall_ms: int, clock: Clock, cpu_count: int) -> None:
        self._popen = popen
        self.started_wall_ms = started_wall_ms
        self._clock = clock
        self._cpu_count = cpu_count
        self._sampler: ResourceSampler | None = None
        self._cpus: list[int] | None = None
        self._tick: Callable[[], None] | None = None
        self._out = _Drain(getattr(popen, "stdout", None))
        self._err = _Drain(getattr(popen, "stderr", None))

    @property
    def pid(self) -> int:
        return self._popen.pid

    def exited(self) -> bool:
        return self._popen.poll() is not None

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
        self._sampler.tick = self._tick
        self._sampler.start()

    def set_tick(self, tick: Callable[[], None] | None) -> None:
        """Móc gọi mỗi lần lấy mẫu; đặt được cả sau khi đã bắt đầu lấy mẫu."""
        self._tick = tick
        if self._sampler is not None:
            self._sampler.tick = tick

    def stop_sampling(self) -> list[ResourceSample]:
        return self._sampler.stop() if self._sampler is not None else []

    def wait(self, timeout_s: float) -> EngineResult:
        timed_out = False
        try:
            self._popen.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            kill_tree(self._popen)
            self._popen.wait()
            timed_out = True
        return self._result(timed_out)

    def abort(self) -> EngineResult:
        kill_tree(self._popen)
        try:
            self._popen.wait(timeout=ABORT_WAIT_S)
        except (subprocess.TimeoutExpired, OSError):
            pass
        return self._result(False)

    def _result(self, timed_out: bool) -> EngineResult:
        out = self._out.collect(ABORT_WAIT_S)
        err = self._err.collect(ABORT_WAIT_S)
        return EngineResult(self._popen.returncode, _last_json_line(out), err[-STDERR_TAIL_CHARS:].strip(), timed_out)


def _finish(popen: subprocess.Popen, timeout_s: float) -> EngineResult:      # chỉ cho lệnh chạy-đến-khi-xong (import-pack)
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


class BrowserSession:
    """Một trình duyệt tự động (Playwright đồng bộ) cho `bench run-ui`. Không quyết định gì: Services chọn URL, thứ tự và lúc đóng.

    Mỗi phiên là một trình duyệt mới và một context mới (sessionStorage sạch, không hồ sơ lưu). Lỗi của Playwright chỉ trả
    tên lớp lỗi (BrowserUnavailable.reason): thông điệp của nó có thể chứa URL và token.
    """

    def __init__(self, channel: str, headless: bool, width: int, height: int, timeout_ms: int,
                 process_names: tuple[str, ...]) -> None:
        self._channel, self._headless = channel, headless
        self._viewport = {"width": width, "height": height}
        self._timeout_ms = timeout_ms
        self._names = frozenset(name.lower() for name in process_names)
        self._playwright = None
        self._browser = None
        self._context = None
        self.version = ""
        self._before: set[int] = set()
        self._pinned: set[int] = set()

    def launch(self) -> None:
        try:
            from playwright.sync_api import sync_playwright

            self._before = {p.pid for p in self._browser_processes()}
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(channel=self._channel, headless=self._headless,
                                                             timeout=self._timeout_ms)
            self.version = self._browser.version
            self._context = self._browser.new_context(viewport=self._viewport)
        except Exception as exc:  # noqa: BLE001
            self.close()
            raise BrowserUnavailable(type(exc).__name__) from None

    def open_page(self, url: str) -> None:
        try:
            page = self._context.new_page()
            page.goto(url, wait_until="commit", timeout=self._timeout_ms)
        except Exception as exc:  # noqa: BLE001
            raise BrowserUnavailable(type(exc).__name__) from None

    def close(self) -> None:
        """Đóng theo thứ tự context, trình duyệt, driver; lỗi nào cũng bỏ qua (gọi được nhiều lần)."""
        for name, method in (("_context", "close"), ("_browser", "close"), ("_playwright", "stop")):
            target = getattr(self, name)
            setattr(self, name, None)
            if target is not None:
                try:
                    getattr(target, method)()
                except Exception:  # noqa: BLE001
                    pass

    def _browser_processes(self) -> list:
        import psutil

        try:
            found = psutil.Process().children(recursive=True)
        except psutil.Error:
            return []
        out = []
        for process in found:
            try:
                if process.name().lower() in self._names:
                    out.append(process)
            except psutil.Error:
                continue
        return out

    def repin(self, cpus: list[int]) -> None:
        """Một lượt: đặt affinity cho mọi tiến trình trình duyệt sinh sau lúc mở. Tiến trình đã ghim được ghi nhớ."""
        import psutil

        for process in self._browser_processes():
            if process.pid in self._before:
                continue
            try:
                process.cpu_affinity(cpus)
                self._pinned.add(process.pid)
            except psutil.Error:
                continue

    def pin(self, cpus: list[int], settle_ms: int, poll_ms: int) -> None:
        deadline = time.monotonic() + settle_ms / MS_PER_SECOND
        while True:
            self.repin(cpus)
            if time.monotonic() >= deadline:
                return
            time.sleep(poll_ms / MS_PER_SECOND)

    @property
    def pinned_count(self) -> int:
        return len(self._pinned)


class BrowserFactory:
    """Tạo BrowserSession mới cho mỗi lần chạy (Main trao cho Services)."""

    def __init__(self, channel: str, headless: bool, width: int, height: int, timeout_ms: int,
                 process_names: tuple[str, ...]) -> None:
        self._args = (channel, headless, width, height, timeout_ms, process_names)

    def new(self) -> BrowserSession:
        return BrowserSession(*self._args)
