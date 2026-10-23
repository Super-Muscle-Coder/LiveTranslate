from __future__ import annotations

import fnmatch
import hashlib
import os
import shutil
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass

from .entities import ConversionFailed

COPY_CHUNK_BYTES = 1024 * 1024
ZIP_UNIX_SYSTEM = 3
ZIP_REGULAR_FILE_MODE = 0o100644 << 16
STDERR_TAIL_CHARS = 400


class BuildFiles:
    """Hành động hệ tệp. Không quyết định gì: Services chọn đường dẫn và trình tự."""

    def is_dir(self, path: str) -> bool:
        return os.path.isdir(path)

    def is_file(self, path: str) -> bool:
        return os.path.isfile(path)

    def make_dirs(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)

    def make_temp_dir(self, parent: str, prefix: str) -> str:
        return tempfile.mkdtemp(prefix=prefix, dir=parent)

    def list_matching(self, directory: str, pattern: str) -> list[str]:
        """Tên tệp (không phải thư mục) trong `directory` khớp `pattern`, không phân biệt hoa thường, đã sắp."""
        lowered = pattern.lower()
        return sorted(
            name for name in os.listdir(directory)
            if os.path.isfile(os.path.join(directory, name)) and fnmatch.fnmatchcase(name.lower(), lowered)
        )

    def list_tree(self, root: str) -> list[str]:
        """Đường dẫn tương đối (dấu '/') của mọi tệp dưới `root`, đã sắp."""
        found = []
        for current, _dirs, names in os.walk(root):
            for name in names:
                found.append(os.path.relpath(os.path.join(current, name), root).replace(os.sep, "/"))
        return sorted(found)

    def copy_file(self, source: str, destination: str) -> None:
        with open(source, "rb") as src, open(destination, "xb") as dst:
            shutil.copyfileobj(src, dst, COPY_CHUNK_BYTES)

    def read_bytes(self, path: str) -> bytes:
        with open(path, "rb") as handle:
            return handle.read()

    def write_bytes(self, path: str, data: bytes) -> None:
        with open(path, "xb") as handle:
            handle.write(data)

    def hash_file(self, path: str, chunk_bytes: int) -> tuple[str, int]:
        digest = hashlib.sha256()
        size = 0
        with open(path, "rb") as handle:
            while True:
                block = handle.read(chunk_bytes)
                if not block:
                    break
                digest.update(block)
                size += len(block)
        return digest.hexdigest(), size

    def replace(self, source: str, destination: str) -> None:
        os.replace(source, destination)

    def remove_tree(self, path: str) -> None:
        shutil.rmtree(path, ignore_errors=True)


@dataclass(frozen=True)
class ZipEntrySpec:
    arcname: str
    source_path: str
    stored: bool


class ZipArchiver:
    def write(self, zip_path: str, entries: list[ZipEntrySpec], timestamp: tuple[int, int, int, int, int, int]) -> None:
        """Ghi zip bằng zipfile: tên mục dùng '/', thứ tự theo `entries`, thời điểm và thuộc tính cố định."""
        with zipfile.ZipFile(zip_path, "x") as archive:
            for entry in entries:
                info = zipfile.ZipInfo(entry.arcname, date_time=timestamp)
                info.compress_type = zipfile.ZIP_STORED if entry.stored else zipfile.ZIP_DEFLATED
                info.create_system = ZIP_UNIX_SYSTEM
                info.external_attr = ZIP_REGULAR_FILE_MODE
                info.file_size = os.path.getsize(entry.source_path)
                with open(entry.source_path, "rb") as src, archive.open(info, "w") as dst:
                    shutil.copyfileobj(src, dst, COPY_CHUNK_BYTES)


class ZipInspector:
    def names(self, zip_path: str) -> list[str]:
        """Tên mục như được lưu trong zip. Dùng `orig_filename`, không phải `filename`: zipfile trên Windows đổi dấu gạch ngược thành '/'."""
        with zipfile.ZipFile(zip_path) as archive:
            return [info.orig_filename for info in archive.infolist()]

    def read_member(self, zip_path: str, name: str) -> bytes:
        with zipfile.ZipFile(zip_path) as archive:
            return archive.read(name)

    def hash_member(self, zip_path: str, name: str, chunk_bytes: int) -> tuple[str, int]:
        digest = hashlib.sha256()
        size = 0
        with zipfile.ZipFile(zip_path) as archive, archive.open(name) as handle:
            while True:
                block = handle.read(chunk_bytes)
                if not block:
                    break
                digest.update(block)
                size += len(block)
        return digest.hexdigest(), size


class Ct2Converter:
    """Chạy bộ chuyển đổi trong tiến trình con riêng: torch chỉ nạp ở đó, không bao giờ trong tiến trình bench."""

    def __init__(self, python_executable: str, working_dir: str) -> None:
        self._python = python_executable
        self._cwd = working_dir

    def convert(self, module: str, source_dir: str, destination_dir: str, quantization: str,
                tokenizer_file: str, timeout_seconds: int) -> None:
        command = [self._python, "-m", module, source_dir, destination_dir, quantization, tokenizer_file]
        try:
            result = subprocess.run(
                command, cwd=self._cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            raise ConversionFailed(f"converter timed out after {timeout_seconds} s") from exc
        except OSError as exc:
            raise ConversionFailed(f"converter cannot start: {type(exc).__name__}") from exc
        if result.returncode != 0:
            raise ConversionFailed(f"converter exit {result.returncode}: {result.stderr[-STDERR_TAIL_CHARS:].strip()}")
