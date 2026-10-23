from __future__ import annotations

import os

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "e2e: runs the real engine on the publisher's test_wavs; needs LT_PACKS_DIR and LT_MODELS_DIR (skipped by default)")


@pytest.fixture(scope="session")
def e2e_dirs():
    packs, models = os.environ.get("LT_PACKS_DIR"), os.environ.get("LT_MODELS_DIR")
    if not packs or not models:
        pytest.skip("set LT_PACKS_DIR and LT_MODELS_DIR to run the end-to-end tests")
    return packs, models
