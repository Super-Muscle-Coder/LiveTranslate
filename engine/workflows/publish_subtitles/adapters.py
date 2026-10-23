from __future__ import annotations

import time
import tomllib
from pathlib import Path

CONFIGS_TOML = Path(__file__).with_name("configs.toml")


def read_workflow_configs(path: Path | None = None) -> dict:
    with open(path or CONFIGS_TOML, "rb") as f:
        return tomllib.load(f)


class SystemClock:
    """Đồng hồ hệ thống cho engine_wall_ms (quy ước 7: mốc so với giao diện dùng đồng hồ hệ thống)."""

    def wall_ms(self) -> int:
        return int(time.time() * 1000)
