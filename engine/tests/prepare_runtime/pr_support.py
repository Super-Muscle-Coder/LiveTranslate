from __future__ import annotations

import dataclasses
import tomllib
from pathlib import Path

from workflows.prepare_runtime.entities import PrepareRuntimeConfig

ENGINE_DIR = Path(__file__).resolve().parents[2]
SESSION_A = "s20261020T095300-a1b2"
SESSION_B = "s20261020T101500-c3d4"


def _toml(path: Path) -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def make_config(log_dir: Path, **overrides) -> PrepareRuntimeConfig:
    shared = _toml(ENGINE_DIR / "configs" / "shared_values.toml")
    config = PrepareRuntimeConfig(
        log_dir=str(log_dir),
        log_max_total_mb=100,
        log_schema_version=shared["log_schema_version"],
        log_event_names={stage: tuple(names) for stage, names in shared["log_event_names"].items()},
        **_toml(ENGINE_DIR / "workflows" / "prepare_runtime" / "configs.toml"),
    )
    return dataclasses.replace(config, **overrides)


def read_lines(path: str | Path) -> list[str]:
    return Path(path).read_text(encoding="utf-8").splitlines()
