from __future__ import annotations

import json
import os
import tempfile
import tomllib
from pathlib import Path

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
JSON_ENCODING = "utf-8"
TEMP_SUFFIX = ".tmp"


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SettingsStore:
    """Tệp cài đặt của người dùng: một tệp JSON UTF-8. Mỗi hàm một hành động kỹ thuật."""

    def __init__(self, path: str):
        self._path = path

    def read(self):
        """Nội dung đã parse; None nếu chưa có tệp. Ném OSError hoặc ValueError (JSON sai) nếu không đọc được."""
        try:
            with open(self._path, "r", encoding=JSON_ENCODING) as f:
                return json.load(f)
        except FileNotFoundError:
            return None

    def write_atomic(self, data) -> None:
        """Ghi tệp tạm cùng thư mục rồi os.replace: lỗi giữa chừng không làm hỏng tệp cũ, không để lại tệp tạm."""
        directory = os.path.dirname(self._path) or "."
        os.makedirs(directory, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(dir=directory, prefix=os.path.basename(self._path) + ".", suffix=TEMP_SUFFIX)
        try:
            with os.fdopen(fd, "w", encoding=JSON_ENCODING) as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_path, self._path)
        except BaseException:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise
