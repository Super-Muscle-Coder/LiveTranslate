from __future__ import annotations

import os
import time
from typing import TextIO

from .entities import LogFileInfo


class LogFiles:
    def list_files(self, directory: str) -> list[LogFileInfo]:
        found: list[LogFileInfo] = []
        try:
            entries = list(os.scandir(directory))
        except FileNotFoundError:
            return found
        for entry in entries:
            if not entry.is_file(follow_symlinks=False):
                continue
            stat = entry.stat(follow_symlinks=False)
            found.append(LogFileInfo(entry.path, entry.name, stat.st_size, stat.st_mtime))
        return found

    def size_of(self, path: str) -> int:
        try:
            return os.path.getsize(path)
        except FileNotFoundError:
            return 0

    def delete(self, path: str) -> bool:
        try:
            os.remove(path)
        except OSError:
            return False
        return True

    def open_append(self, path: str) -> TextIO:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        return open(path, "a", encoding="utf-8", errors="replace", newline="\n")

    def write_line(self, handle: TextIO, line: str) -> int:
        handle.write(line + "\n")
        handle.flush()
        return len((line + "\n").encode("utf-8", errors="replace"))

    def close(self, handle: TextIO) -> None:
        handle.close()


class SystemClock:
    def wall_ms(self) -> int:
        return time.time_ns() // 1_000_000

    def mono_ms(self) -> int:
        return time.monotonic_ns() // 1_000_000

    def wall_seconds(self) -> float:
        return time.time()

    def utc_stamp(self) -> str:
        return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())

    def process_id(self) -> int:
        return os.getpid()
