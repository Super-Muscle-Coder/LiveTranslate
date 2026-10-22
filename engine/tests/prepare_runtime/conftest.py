from __future__ import annotations

from pathlib import Path

import pytest

from pr_support import make_config
from workflows.prepare_runtime.adapters import LogFiles, SystemClock
from workflows.prepare_runtime.services import PrepareRuntimeService


@pytest.fixture
def log_dir(tmp_path: Path) -> Path:
    path = tmp_path / "logs"
    path.mkdir()
    return path


@pytest.fixture
def make_log(log_dir: Path):
    def make(**overrides):
        return PrepareRuntimeService(make_config(log_dir, **overrides), LogFiles(), SystemClock()).prepare()

    return make
