from __future__ import annotations

import json
import os
import tempfile
import time
import tomllib
from pathlib import Path

from .entities import PortFailure

CONFIGS_TOML = Path(__file__).with_name("configs.toml")
JSON_ENCODING = "utf-8"
TEMP_SUFFIX = ".tmp"
LABEL_OK = 200
MS_PER_SECOND = 1000


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SystemClock:
    """Đồng hồ hệ thống cho calibrated_wall_ms (quy ước 7)."""

    def wall_ms(self) -> int:
        return int(time.time() * MS_PER_SECOND)


class ProfileStore:
    """Tệp hồ sơ máy: một tệp JSON UTF-8 (A1)."""

    def __init__(self, path: str) -> None:
        self._path = path

    def read(self):
        """Nội dung đã parse; None nếu chưa có tệp. Ném OSError hoặc ValueError (JSON sai)."""
        try:
            with open(self._path, "r", encoding=JSON_ENCODING) as f:
                return json.load(f)
        except FileNotFoundError:
            return None

    def write_atomic(self, data) -> None:
        """Tệp tạm cùng thư mục + fsync + os.replace: lỗi giữa chừng không làm hỏng tệp cũ, không để lại tệp tạm."""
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


class RemeasureMarker:
    """Dấu "đã đo lại" (E-012): một tệp JSON nhỏ cạnh hồ sơ, nhớ pack_fingerprint đã được đo lại. Tệp thiếu hoặc hỏng = chưa đo lại."""

    FINGERPRINT_KEY = "pack_fingerprint"

    def __init__(self, path: str) -> None:
        self._path = path

    def is_marked(self, fingerprint: str) -> bool:
        try:
            with open(self._path, "r", encoding=JSON_ENCODING) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return False
        return isinstance(data, dict) and data.get(self.FINGERPRINT_KEY) == fingerprint

    def mark(self, fingerprint: str) -> None:
        ProfileStore(self._path).write_atomic({self.FINGERPRINT_KEY: fingerprint})


class RouterPorts:
    """Ba cổng ra tới workflow khác, qua Router do Main trao (không import nội bộ). Nhãn khác 200 thành PortFailure."""

    def __init__(self, hardware, packs, live) -> None:
        self._hardware = hardware
        self._packs = packs
        self._live = live

    @staticmethod
    def _unwrap(result):
        label, body = result
        if label != LABEL_OK:
            raise PortFailure(label, body)
        return body

    def get_hardware_report(self) -> dict:
        return self._unwrap(self._hardware.get_report_local())

    def list_installed_packs(self) -> list:
        return self._unwrap(self._packs.list_installed_local())

    def run_calibration(self, request: dict) -> dict:
        return self._unwrap(self._live.run_calibration(request))

    def apply_machine_profile(self, profile: dict) -> None:
        self._unwrap(self._live.apply_profile(profile))
