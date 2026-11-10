from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib import metadata

from .entities import EngineResult

STDERR_TAIL_CHARS = 400
MS_PER_SECOND = 1000
BYTES_PER_MB = 1048576
STAMP_FORMAT = "%Y%m%dt%H%M%S"
CPU_REGISTRY_KEY = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
CPU_REGISTRY_VALUE = "ProcessorNameString"
NOT_INSTALLED = "not installed"


class EvalFiles:
    """Hành động hệ tệp. Không quyết định gì: Services chọn đường dẫn và trình tự."""

    def is_dir(self, path: str) -> bool:
        return os.path.isdir(path)

    def is_file(self, path: str) -> bool:
        return os.path.isfile(path)

    def make_dirs(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)

    def make_new_dir(self, path: str) -> None:
        """Tạo thư mục phải chưa tồn tại; có rồi thì FileExistsError."""
        os.mkdir(path)

    def remove_tree(self, path: str) -> None:
        shutil.rmtree(path, ignore_errors=True)

    def read_bytes(self, path: str) -> bytes | None:
        if not os.path.isfile(path):
            return None
        with open(path, "rb") as handle:
            return handle.read()

    def write_text(self, path: str, text: str) -> None:
        with open(path, "x", encoding="utf-8", newline="\n") as handle:
            handle.write(text)

    def copy_file(self, source: str, destination: str) -> None:
        with open(source, "rb") as src, open(destination, "xb") as dst:
            shutil.copyfileobj(src, dst)


class Clock:
    def wall_ms(self) -> int:
        return int(time.time() * MS_PER_SECOND)

    def monotonic(self) -> float:
        return time.monotonic()

    def utc_stamp(self) -> str:
        return datetime.now(timezone.utc).strftime(STAMP_FORMAT)


class Notifier:
    """Dòng ghi chú cho người chạy, ra stderr (stdout chỉ dành cho kết quả JSON của Main)."""

    def note(self, message: str) -> None:
        sys.stderr.write(message + "\n")
        sys.stderr.flush()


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


class EngineRunner:
    """Chạy engine như tiến trình con đến khi xong. `command` là phần chạy được (Main chốt); Services thêm đối số."""

    def __init__(self, command: list[str]) -> None:
        self._command = list(command)

    def run_to_completion(self, arguments: list[str], timeout_s: float) -> EngineResult:
        try:
            popen = subprocess.Popen(
                self._command + arguments, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, encoding="utf-8", errors="replace",
            )
        except OSError as exc:
            return EngineResult(None, "", f"engine cannot start: {type(exc).__name__}", False)
        try:
            out, err = popen.communicate(timeout=timeout_s)
            timed_out = False
        except subprocess.TimeoutExpired:
            kill_tree(popen)
            out, err = popen.communicate()
            timed_out = True
        return EngineResult(popen.returncode, out or "", (err or "")[-STDERR_TAIL_CHARS:].strip(), timed_out)


class EnvironmentProbe:
    """Đọc cấu hình máy và phiên bản thư viện cho environment.json (quy ước 8). psutil nạp lười."""

    def cpu_name(self) -> str:
        if sys.platform == "win32":
            try:
                import winreg

                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, CPU_REGISTRY_KEY) as key:
                    return str(winreg.QueryValueEx(key, CPU_REGISTRY_VALUE)[0]).strip()
            except OSError:
                pass
        return platform.processor() or platform.machine()

    def logical_cores(self) -> int:
        return os.cpu_count() or 1

    def physical_cores(self) -> int | None:
        import psutil

        return psutil.cpu_count(logical=False)

    def ram_mb(self) -> float:
        import psutil

        return round(psutil.virtual_memory().total / BYTES_PER_MB, 1)

    def python_version(self) -> str:
        return platform.python_version()

    def os_description(self) -> str:
        return platform.platform()

    def library_version(self, name: str) -> str:
        try:
            return metadata.version(name)
        except metadata.PackageNotFoundError:
            return NOT_INSTALLED
