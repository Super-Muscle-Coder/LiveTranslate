from __future__ import annotations

import os
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_DIR.parent
PACKS_DIR_ENV = "LT_PACKS_DIR"


def pytest_collection_modifyitems(config, items):
    if os.environ.get(PACKS_DIR_ENV):
        return
    skip = pytest.mark.skip(reason=f"models: đặt {PACKS_DIR_ENV}=<thư mục packs của data-root> để chạy")
    for item in items:
        if "models" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
def bench_dir() -> Path:
    return BENCH_DIR


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT
