from __future__ import annotations

import threading
import time

import pytest

from rs_support import Harness


def pytest_configure(config):
    config.addinivalue_line("markers", "models: needs the real models under LT_MODELS_DIR (skipped by default)")


@pytest.fixture
def make_harness(tmp_path):
    harnesses: list[Harness] = []

    def factory(*args, **kwargs) -> Harness:
        harness = Harness(tmp_path, *args, **kwargs)
        harnesses.append(harness)
        return harness

    yield factory
    for harness in harnesses:
        harness.cleanup()
    # Mọi luồng nền phải dừng sau mỗi test, kể cả khi test thất bại giữa chừng.
    deadline = time.monotonic() + 3
    alive = []
    while time.monotonic() < deadline:
        alive = [t for t in threading.enumerate() if t.name.startswith("recognize-speech-")]
        if not alive:
            return
        time.sleep(0.01)
    pytest.fail(f"recognition threads still alive: {alive}")
