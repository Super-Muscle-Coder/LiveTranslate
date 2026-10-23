from __future__ import annotations

import threading
import time

import pytest

from ca_support import Harness


@pytest.fixture
def make_harness():
    harnesses: list[Harness] = []

    def factory(*args, **kwargs) -> Harness:
        harness = Harness(*args, **kwargs)
        harnesses.append(harness)
        return harness

    yield factory
    for harness in harnesses:
        harness.cleanup()
    # Mọi thread nền phải dừng sau mỗi test, kể cả khi test thất bại giữa chừng.
    deadline = time.monotonic() + 3
    alive = []
    while time.monotonic() < deadline:
        alive = [t for t in threading.enumerate() if t.name.startswith("capture-")]
        if not alive:
            return
        time.sleep(0.01)
    pytest.fail(f"capture threads still alive: {alive}")
