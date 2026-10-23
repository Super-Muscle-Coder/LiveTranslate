from __future__ import annotations

from pathlib import Path

import pytest


class FakeEnv:
    def __init__(self, root: Path, monkeypatch) -> None:
        self.root = root
        self.calls = root / "fake_calls.jsonl"
        self.wav_copy = root / "fake_wav_copy.wav"
        self._patch = monkeypatch
        monkeypatch.setenv("FAKE_ENGINE_CALLS", str(self.calls))
        monkeypatch.setenv("FAKE_ENGINE_COPY_WAV", str(self.wav_copy))

    def set(self, name: str, value: str) -> None:
        self._patch.setenv(name, value)


@pytest.fixture
def fake_env(tmp_path, monkeypatch) -> FakeEnv:
    return FakeEnv(tmp_path, monkeypatch)
