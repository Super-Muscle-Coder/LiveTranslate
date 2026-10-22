from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ENGINE_DIR.parent
MAIN_PY = ENGINE_DIR / "main.py"


def _tree_snapshot(root: Path) -> dict[str, float] | None:
    if not root.exists():
        return None
    return {str(p.relative_to(root)): p.stat().st_mtime_ns for p in root.rglob("*")}


@pytest.fixture(scope="session", autouse=True)
def real_data_root_untouched():
    local = os.environ.get("LOCALAPPDATA")
    root = Path(local) / "LiveTranslate" if local else None
    before = _tree_snapshot(root) if root else None
    yield
    after = _tree_snapshot(root) if root else None
    assert after == before, f"tests changed the real data root {root}"


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def engine_dir() -> Path:
    return ENGINE_DIR


@pytest.fixture
def data_root(tmp_path: Path) -> Path:
    return tmp_path / "data_root"


@pytest.fixture
def decoy_local_appdata(tmp_path: Path) -> Path:
    path = tmp_path / "decoy_localappdata"
    path.mkdir()
    return path


@pytest.fixture
def run_main(decoy_local_appdata: Path):
    """Chạy main.py bằng Python của venv trong tiến trình con. LOCALAPPDATA trỏ vào thư mục mồi."""

    def run(*args: str, pythonpath: list[Path] | None = None, timeout: float = 60):
        env = dict(os.environ)
        env["LOCALAPPDATA"] = str(decoy_local_appdata)
        env.pop("PYTHONPATH", None)
        if pythonpath:
            env["PYTHONPATH"] = os.pathsep.join(str(p) for p in pythonpath)
        return subprocess.run(
            [sys.executable, str(MAIN_PY), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=timeout,
        )

    return run
