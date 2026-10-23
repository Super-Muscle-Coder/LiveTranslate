from __future__ import annotations

import os
import wave

from .entities import WavInfo, WavUnreadable


class DatasetFiles:
    """Chỉ đọc. Không quyết định gì và không bao giờ ghi vào thư mục bộ dữ liệu."""

    def dir_exists(self, path: str) -> bool:
        return os.path.isdir(path)

    def read_manifest(self, dataset_dir: str, name: str) -> bytes | None:
        path = os.path.join(dataset_dir, name)
        if not os.path.isfile(path):
            return None
        with open(path, "rb") as handle:
            return handle.read()

    def file_exists(self, dataset_dir: str, relative_path: str) -> bool:
        return os.path.isfile(os.path.join(dataset_dir, relative_path))

    def probe_wav(self, dataset_dir: str, relative_path: str) -> WavInfo:
        try:
            with wave.open(os.path.join(dataset_dir, relative_path), "rb") as handle:
                return WavInfo(handle.getnchannels(), handle.getsampwidth(), handle.getframerate(), handle.getnframes())
        except (wave.Error, EOFError, OSError) as exc:
            raise WavUnreadable(type(exc).__name__) from exc
