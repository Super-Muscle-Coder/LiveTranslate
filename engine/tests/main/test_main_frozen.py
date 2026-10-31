"""P-001a Việc 1: Main nhận biết bản đóng băng (PyInstaller onedir). Mỗi test khóa một ý."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]


def import_main():
    sys.path.insert(0, str(ENGINE_DIR))
    import main

    return main


def test_frozen_engine_dir_is_meipass_and_repo_root_is_next_to_the_exe(tmp_path):
    main = import_main()
    internal = tmp_path / "dist" / "engine" / "_internal"
    exe = tmp_path / "dist" / "engine" / "engine.exe"
    engine_dir, repo_root = main.resolve_base_dirs(True, str(internal), str(exe), str(internal / "main.py"))
    assert engine_dir == internal.resolve()
    assert repo_root == exe.resolve().parent


def test_frozen_ignores_the_emulated_file_path(tmp_path):
    main = import_main()
    internal = tmp_path / "a" / "_internal"
    exe = tmp_path / "a" / "engine.exe"
    engine_dir, repo_root = main.resolve_base_dirs(True, str(internal), str(exe), str(tmp_path / "elsewhere" / "deep" / "main.py"))
    assert engine_dir == internal.resolve()
    assert repo_root == (tmp_path / "a").resolve()


def test_not_frozen_keeps_the_source_layout(tmp_path):
    main = import_main()
    engine_dir, repo_root = main.resolve_base_dirs(False, None, str(tmp_path / "python.exe"), str(tmp_path / "repo" / "engine" / "main.py"))
    assert engine_dir == (tmp_path / "repo" / "engine").resolve()
    assert repo_root == (tmp_path / "repo").resolve()


def test_not_frozen_ignores_meipass_and_executable(tmp_path):
    main = import_main()
    engine_dir, _ = main.resolve_base_dirs(False, str(tmp_path / "x"), str(tmp_path / "y" / "python.exe"), str(tmp_path / "engine" / "main.py"))
    assert engine_dir == (tmp_path / "engine").resolve()


@pytest.mark.parametrize("missing", [None, ""])
def test_frozen_without_meipass_is_a_clear_error(tmp_path, missing):
    main = import_main()
    with pytest.raises(RuntimeError, match="_MEIPASS"):
        main.resolve_base_dirs(True, missing, str(tmp_path / "engine.exe"), str(tmp_path / "main.py"))


def test_module_level_paths_are_not_frozen_in_the_test_run():
    main = import_main()
    assert main.ENGINE_DIR == ENGINE_DIR
    assert main.REPO_ROOT == ENGINE_DIR.parent
