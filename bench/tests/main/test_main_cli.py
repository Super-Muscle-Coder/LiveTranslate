"""Main của bench: khuôn lệnh con, một dòng JSON ASCII ra stdout, mã thoát theo bảng, torch không bị nạp."""
from __future__ import annotations

import json
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = BENCH_DIR / "main.py"
sys.path.insert(0, str(BENCH_DIR / "tests" / "build_pack"))

from bp_support import vad_order  # noqa: E402


def run_main(*args: str, cwd: Path | None = None):
    return subprocess.run([sys.executable, str(MAIN_PY), *args], capture_output=True, text=True, encoding="utf-8",
                          cwd=cwd, timeout=120)


def one_line(result) -> dict:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, (result.stdout, result.stderr)
    assert result.stdout.isascii()
    return json.loads(lines[0])


def write_order(tmp_path: Path, order: dict) -> Path:
    path = tmp_path / "order.json"
    path.write_text(json.dumps(order), encoding="utf-8")
    return path


def test_exit_code_table_is_the_agreed_one():
    with open(BENCH_DIR / "configs" / "bench.toml", "rb") as f:
        assert tomllib.load(f)["cli_exit_codes"] == {
            "200": 0, "500": 1, "400": 2, "404": 3, "409": 4, "422": 5, "424": 6, "502": 7, "503": 8, "401": 9}


def test_no_subcommand_is_validation_error_exit_2():
    result = run_main()
    assert one_line(result) == {"code": "ERR_VALIDATION", "message": "missing subcommand", "details": None}
    assert result.returncode == 2


def test_unknown_subcommand_is_validation_error_exit_2():
    result = run_main("frobnicate")
    assert one_line(result)["message"] == "unknown subcommand: frobnicate"
    assert result.returncode == 2


def test_command_table_still_has_build_pack():
    import main

    assert "build-pack" in main.CLI_COMMANDS      # bảng đầy đủ được khóa ở test_main_b002.py


def test_build_pack_without_input_is_exit_2():
    result = run_main("build-pack")
    assert one_line(result)["code"] == "ERR_VALIDATION" and result.returncode == 2


@pytest.mark.parametrize("content", ["not json", "[1, 2]"])
def test_unreadable_or_non_object_input_is_exit_2(tmp_path, content):
    path = tmp_path / "o.json"
    path.write_text(content, encoding="utf-8")
    result = run_main("build-pack", "--input", str(path))
    assert one_line(result)["code"] == "ERR_VALIDATION" and result.returncode == 2


def test_missing_input_file_is_exit_2(tmp_path):
    result = run_main("build-pack", "--input", str(tmp_path / "gone.json"))
    assert one_line(result)["code"] == "ERR_VALIDATION" and result.returncode == 2


def test_valid_order_prints_one_pack_archive_line_exit_0(tmp_path):
    order = vad_order(tmp_path)
    result = run_main("build-pack", "--input", str(write_order(tmp_path, order)))
    body = one_line(result)
    assert result.returncode == 0, result.stderr
    assert list(body) == ["zip_path", "pack_id", "version", "sha256", "size_bytes"]
    assert zipfile.is_zipfile(body["zip_path"])


def test_order_with_extra_field_is_exit_2(tmp_path):
    order = vad_order(tmp_path)
    order["surplus"] = 1
    result = run_main("build-pack", "--input", str(write_order(tmp_path, order)))
    assert one_line(result)["code"] == "ERR_VALIDATION" and result.returncode == 2


def test_missing_source_is_exit_3(tmp_path):
    order = vad_order(tmp_path, pack_id="gone-pack")
    order["source_dir"] = str(tmp_path / "gone")
    result = run_main("build-pack", "--input", str(write_order(tmp_path, order)))
    assert one_line(result)["code"] == "ERR_NOT_FOUND" and result.returncode == 3


def test_working_directory_does_not_matter(tmp_path):
    other = tmp_path / "elsewhere"
    other.mkdir()
    result = run_main("build-pack", "--input", str(write_order(tmp_path, vad_order(tmp_path))), cwd=other)
    assert result.returncode == 0, result.stderr


def test_importing_main_does_not_load_torch():
    code = "import sys; sys.path.insert(0, r'%s'); import main; assert 'torch' not in sys.modules; " \
           "assert 'transformers' not in sys.modules; print('ok')" % BENCH_DIR
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    assert result.stdout.strip() == "ok", result.stderr


def test_a_full_build_in_process_does_not_load_torch(tmp_path):
    order_path = write_order(tmp_path, vad_order(tmp_path))
    code = (
        "import sys; sys.path.insert(0, r'%s'); import main; "
        "rc = main.run(['build-pack', '--input', r'%s']); "
        "assert rc == 0 and 'torch' not in sys.modules and 'transformers' not in sys.modules; print('ok')"
    ) % (BENCH_DIR, order_path)
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=120)
    assert result.stdout.strip().endswith("ok"), (result.stdout, result.stderr)
