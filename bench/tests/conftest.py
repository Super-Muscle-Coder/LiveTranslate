from __future__ import annotations

import os
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_DIR.parent
PACKS_DIR_ENV = "LT_PACKS_DIR"
E2E_ENV = "LT_E2E"
COMET_ENV = "LT_COMET_DIR"


def pytest_collection_modifyitems(config, items):
    skip_models = pytest.mark.skip(reason=f"models: đặt {PACKS_DIR_ENV}=<thư mục packs của data-root> để chạy")
    skip_e2e = pytest.mark.skip(reason=f"e2e: cần engine replay thật (E-006); đặt {E2E_ENV}=1 để chạy")
    skip_comet = pytest.mark.skip(reason=f"comet: đặt {COMET_ENV}=<thư mục có wmt22-comet-da và xlm-roberta-large> để chạy")
    for item in items:
        if "models" in item.keywords and not os.environ.get(PACKS_DIR_ENV):
            item.add_marker(skip_models)
        if "comet" in item.keywords and not os.environ.get(COMET_ENV):
            item.add_marker(skip_comet)
        if "e2e" in item.keywords and os.environ.get(E2E_ENV) != "1":
            item.add_marker(skip_e2e)


@pytest.fixture
def bench_dir() -> Path:
    return BENCH_DIR


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT
