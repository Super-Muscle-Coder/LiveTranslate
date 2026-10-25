from __future__ import annotations

import os
import re
import secrets
import tempfile
import tomllib
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .entities import BundleNotFound, ExportInvalid, LogFileInfo, SettingsUnavailable, user_settings_dict

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
LABEL_OK = 200
NEWLINE = b"\n"
LINE_ENCODING = "utf-8"
ZIP_ENTRY_ENCODING = "utf-8"


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SystemClock:
    def utc_stamp(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")


class NameSource:
    """Tên gói theo bundle_prefix + yyyymmddThhmmss (UTC) + '-' + hex ngẫu nhiên + bundle_suffix."""

    def __init__(self, clock: SystemClock, prefix: str, suffix: str, random_bytes: int) -> None:
        self._clock, self._prefix, self._suffix, self._random_bytes = clock, prefix, suffix, random_bytes

    def new(self) -> str:
        return f"{self._prefix}{self._clock.utc_stamp()}-{secrets.token_hex(self._random_bytes)}{self._suffix}"


class SettingsPort:
    """Lối vào Routers của manage_settings (get_settings_local) do Main trao; nhãn khác 200 thành SettingsUnavailable."""

    def __init__(self, get_settings_local) -> None:
        self._call = get_settings_local

    def read(self) -> dict:
        label, body = self._call()
        if label != LABEL_OK:
            raise SettingsUnavailable(f"manage_settings returned {label}")
        return user_settings_dict(body)


class LogFolder:
    """Chỉ đọc thư mục nhật ký (không bao giờ ghi hay xóa nhật ký)."""

    def __init__(self, suffix: str, chunk_bytes: int) -> None:
        self._suffix, self._chunk = suffix, chunk_bytes

    def list_logs(self, directory: str) -> list[LogFileInfo]:
        """Tệp nhật ký thường trong thư mục, mới nhất trước (theo thời điểm sửa, rồi theo tên)."""
        found: list[LogFileInfo] = []
        try:
            entries = list(os.scandir(directory))
        except FileNotFoundError:
            return found
        for entry in entries:
            if not entry.name.endswith(self._suffix) or not entry.is_file(follow_symlinks=False):
                continue
            try:
                # os.stat chứ không phải entry.stat: trên Windows cỡ trong mục thư mục có thể cũ với tệp đang được ghi (D5).
                stat = os.stat(entry.path, follow_symlinks=False)
            except OSError:
                continue
            found.append(LogFileInfo(entry.name, entry.path, stat.st_size, stat.st_mtime))
        found.sort(key=lambda f: (f.mtime, f.name), reverse=True)
        return found

    def read_lines(self, info: LogFileInfo, take_bytes: int) -> Iterator[str]:
        """Các dòng của tệp: cả tệp nếu vừa take_bytes, ngược lại phần CUỐI (cắt ở ranh giới dòng, bỏ dòng dở đầu phần).
        Chỉ đọc tới kích thước lúc liệt kê (tệp đang được ghi có thể lớn thêm)."""
        size = info.size
        start = max(0, size - take_bytes)
        with open(info.path, "rb") as handle:
            if start > 0:
                handle.seek(start - 1)
                if handle.read(1) != NEWLINE:
                    self._skip_partial_line(handle, size)
            else:
                handle.seek(0)
            while handle.tell() < size:
                raw = handle.readline()
                if not raw:
                    break
                yield raw.decode(LINE_ENCODING, errors="replace")

    def _skip_partial_line(self, handle, size: int) -> None:
        while handle.tell() < size:
            chunk = handle.read(self._chunk)
            if not chunk:
                return
            index = chunk.find(NEWLINE)
            if index >= 0:
                handle.seek(handle.tell() - len(chunk) + index + 1)
                return


class BundleWriter:
    """Một zip ghi nguyên tử: tệp tạm cùng thư mục đích, os.replace khi commit; lỗi giữa chừng xóa tệp tạm và không đụng tệp đích."""

    def __init__(self, final_path: str, temp_suffix: str) -> None:
        self._final = final_path
        directory = os.path.dirname(final_path) or "."
        os.makedirs(directory, exist_ok=True)
        fd, self._temp = tempfile.mkstemp(dir=directory, prefix=os.path.basename(final_path) + ".", suffix=temp_suffix)
        self._file = os.fdopen(fd, "wb")
        self._zip = zipfile.ZipFile(self._file, "w", compression=zipfile.ZIP_DEFLATED)
        self._closed = False
        self.entries = 0

    def add_lines(self, name: str, lines: Iterator[str]) -> None:
        with self._zip.open(name, "w", force_zip64=True) as entry:
            for line in lines:
                entry.write((line + "\n").encode(ZIP_ENTRY_ENCODING))
        self.entries += 1

    def add_text(self, name: str, text: str) -> None:
        self._zip.writestr(name, text.encode(ZIP_ENTRY_ENCODING))
        self.entries += 1

    def commit(self) -> int:
        self._zip.close()
        self._file.flush()
        os.fsync(self._file.fileno())
        self._file.close()
        self._closed = True
        os.replace(self._temp, self._final)
        return os.path.getsize(self._final)

    def abort(self) -> None:
        if self._closed:
            return
        self._closed = True
        for close in (self._zip.close, self._file.close):
            try:
                close()
            except Exception:
                pass
        try:
            os.unlink(self._temp)
        except OSError:
            pass


class BundleStore:
    """Thư mục exports: tạo gói, liệt kê, xóa gói cũ, đọc gói."""

    def __init__(self, directory: str, name_pattern: str, temp_suffix: str) -> None:
        self._dir = directory
        self._name_re = re.compile(name_pattern)
        self._temp_suffix = temp_suffix

    def path_of(self, file_name: str) -> str:
        return os.path.join(self._dir, file_name)

    def begin(self, final_path: str) -> BundleWriter:
        return BundleWriter(final_path, self._temp_suffix)

    def list_names(self) -> list[str]:
        try:
            names = os.listdir(self._dir)
        except FileNotFoundError:
            return []
        return sorted((n for n in names if self._name_re.fullmatch(n) and os.path.isfile(self.path_of(n))), reverse=True)

    def delete(self, file_name: str) -> bool:
        try:
            os.remove(self.path_of(file_name))
        except OSError:
            return False
        return True

    def read(self, file_name: str) -> bytes:
        if not self._name_re.fullmatch(file_name):
            raise ExportInvalid("file_name does not match a diagnostic bundle name")
        if not os.path.isfile(self.path_of(file_name)):
            raise BundleNotFound(file_name)
        try:
            with open(self.path_of(file_name), "rb") as handle:
                return handle.read()
        except (FileNotFoundError, IsADirectoryError, NotADirectoryError) as exc:
            raise BundleNotFound(file_name) from exc
