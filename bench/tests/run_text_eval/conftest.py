from __future__ import annotations

import pytest


class FakeEnv:
    def __init__(self, root, monkeypatch) -> None:
        self.root = root
        self.calls = root / "fake_calls.jsonl"
        self._patch = monkeypatch
        monkeypatch.setenv("FAKE_ENGINE_CALLS", str(self.calls))

    def set(self, name: str, value: str) -> None:
        self._patch.setenv(name, value)


@pytest.fixture
def fake_env(tmp_path, monkeypatch) -> FakeEnv:
    return FakeEnv(tmp_path, monkeypatch)
