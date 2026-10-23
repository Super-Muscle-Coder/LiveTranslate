"""Phần nhập gói của run_replay (R4) với engine THẬT: `engine --mode cli --data-root <d> import-pack` trên gói vad-silero của B-001.

Cần LT_PACK_ARCHIVES_DIR (thư mục chứa vad-silero-1.0.0.zip; mặc định E:\\LiveTranslate_models\\packs) và engine\\.venv; không có thì bỏ qua.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BENCH_DIR / "tests" / "run_replay"))

from rr_support import make_stack  # noqa: E402

import main  # noqa: E402

pytestmark = pytest.mark.engine

PACK_ZIP = "vad-silero-1.0.0.zip"
ARCHIVES_ENV = "LT_PACK_ARCHIVES_DIR"


def packs_dir() -> Path:
    directory = Path(os.environ.get(ARCHIVES_ENV) or main.REPO_ROOT.parent / "LiveTranslate_models" / "packs")
    if not directory.is_dir():
        pytest.skip(f"đặt {ARCHIVES_ENV}=<thư mục chứa gói zip của B-001> để chạy")
    return directory


def real_command() -> list[str]:
    command = main.engine_command(main.read_toml(main.BENCH_TOML)["environment_config"]["engine_executable"], main.REPO_ROOT)
    if not all(Path(token).exists() for token in command):
        pytest.skip("không có engine\\.venv")
    return command


def test_real_engine_imports_the_pack_into_the_runs_own_data_root(tmp_path):
    archive = packs_dir() / PACK_ZIP
    if not archive.is_file():
        pytest.skip(f"không có {archive}")
    stack = make_stack(tmp_path, command=real_command())
    data_root = tmp_path / "data_root_of_the_run"
    data_root.mkdir()
    stack.service._import_pack(str(data_root), str(archive))        # không ném EngineFailed = mã thoát 0
    installed = data_root / "packs" / "vad-silero"
    assert (installed / "manifest.json").is_file()


def test_real_engine_refusal_is_502_with_the_engine_error_code(tmp_path):
    packs_dir()
    bad = tmp_path / "not-a-pack.zip"
    bad.write_bytes(b"this is not a zip")
    stack = make_stack(tmp_path, command=real_command())
    data_root = tmp_path / "data_root_of_the_run"
    data_root.mkdir()
    from workflows.run_replay.entities import EngineFailed

    with pytest.raises(EngineFailed) as raised:
        stack.service._import_pack(str(data_root), str(bad))
    assert raised.value.details.startswith("ERR_") and raised.value.details.endswith("not-a-pack.zip")
