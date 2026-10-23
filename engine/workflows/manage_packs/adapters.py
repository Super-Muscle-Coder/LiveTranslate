from __future__ import annotations

import hashlib
import os
import shutil
import stat
import time
import uuid
import zlib
import zipfile
from pathlib import Path
from typing import BinaryIO, Iterator

from .entities import BadArchiveError, ZipEntryInfo

_SYMLINK_MODE = 0o120000
_ENCRYPTED_FLAG = 0x1


class SystemClock:
    def mono_ms(self) -> float:
        return time.monotonic_ns() / 1_000_000

    def sleep_ms(self, ms: int) -> None:
        time.sleep(ms / 1000)

    def new_id(self) -> str:
        return uuid.uuid4().hex


class HashingWriter:
    """Ghi một tệp theo khối, tính SHA-256 và số byte ngay khi ghi."""

    def __init__(self, handle: BinaryIO) -> None:
        self._handle = handle
        self._hash = hashlib.sha256()
        self.size = 0

    def write(self, chunk: bytes) -> None:
        self._handle.write(chunk)
        self._hash.update(chunk)
        self.size += len(chunk)

    @property
    def sha256(self) -> str:
        return self._hash.hexdigest()

    def __enter__(self) -> "HashingWriter":
        return self

    def __exit__(self, *exc_info) -> None:
        self._handle.close()


class PackFiles:
    """Thao tác tệp và thư mục trong kho gói. Mỗi hàm một hành động kỹ thuật."""

    def is_file(self, path: str) -> bool:
        return os.path.isfile(path)

    def is_dir(self, path: str) -> bool:
        return os.path.isdir(path)

    def exists(self, path: str) -> bool:
        return os.path.lexists(path)

    def list_dir_names(self, directory: str) -> list[str]:
        try:
            return sorted(os.listdir(directory))
        except FileNotFoundError:
            return []

    def make_dirs(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)

    def read_bytes(self, path: str, limit: int) -> bytes:
        """Đọc tối đa `limit` byte."""
        with open(path, "rb") as handle:
            return handle.read(limit)

    def size_of(self, path: str) -> int:
        return os.path.getsize(path)

    def open_writer(self, path: str) -> HashingWriter:
        return HashingWriter(open(path, "wb"))

    def write_bytes(self, path: str, data: bytes) -> None:
        with open(path, "wb") as handle:
            handle.write(data)

    def hash_file(self, path: str, chunk_bytes: int) -> tuple[str, int]:
        digest = hashlib.sha256()
        size = 0
        with open(path, "rb") as handle:
            while True:
                chunk = handle.read(chunk_bytes)
                if not chunk:
                    break
                digest.update(chunk)
                size += len(chunk)
        return digest.hexdigest(), size

    def rename_dir(self, source: str, target: str) -> None:
        os.rename(source, target)

    def remove_tree(self, path: str) -> None:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        elif os.path.lexists(path):
            os.remove(path)

    def remove_file(self, path: str) -> None:
        os.remove(path)


class ZipSource:
    """Một tệp zip đang mở để đọc. Không có extractall: chỉ liệt kê và đọc theo khối."""

    def __init__(self, archive: zipfile.ZipFile) -> None:
        self._archive = archive

    def entries(self) -> list[ZipEntryInfo]:
        found = []
        for info in self._archive.infolist():
            mode = (info.external_attr >> 16) & 0xFFFF
            found.append(
                ZipEntryInfo(
                    name=info.filename,
                    file_size=info.file_size,
                    compress_size=info.compress_size,
                    is_dir=info.is_dir(),
                    encrypted=bool(info.flag_bits & _ENCRYPTED_FLAG),
                    is_symlink=stat.S_ISLNK(mode) or mode & 0o170000 == _SYMLINK_MODE,
                )
            )
        return found

    def read_chunks(self, name: str, chunk_bytes: int) -> Iterator[bytes]:
        try:
            with self._archive.open(name) as handle:
                while True:
                    chunk = handle.read(chunk_bytes)
                    if not chunk:
                        return
                    yield chunk
        except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError) as exc:
            raise BadArchiveError(f"cannot read zip member: {type(exc).__name__}") from exc

    def close(self) -> None:
        self._archive.close()

    def __enter__(self) -> "ZipSource":
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()


class ZipOpener:
    def open(self, path: str) -> ZipSource:
        try:
            return ZipSource(zipfile.ZipFile(path, "r"))
        except (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError) as exc:
            raise BadArchiveError(f"not a readable zip: {type(exc).__name__}") from exc


def absolute_path(*parts: str) -> str:
    return str(Path(os.path.abspath(os.path.join(*parts))))
