from __future__ import annotations

from pathlib import Path

import pytest

from mp_support import Events, make_stack


@pytest.fixture
def packs_dir(tmp_path: Path) -> Path:
    return tmp_path / "data_root" / "packs"


@pytest.fixture
def events() -> Events:
    return Events()


@pytest.fixture
def stack(packs_dir, events):
    return make_stack(packs_dir, events=events)


@pytest.fixture
def router(stack):
    return stack[1]
