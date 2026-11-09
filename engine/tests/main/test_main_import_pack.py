from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "manage_packs"))

from contract_types import load_api_contract, object_keys  # noqa: E402
from mp_support import make_pack  # noqa: E402

ENGINE_DIR = Path(__file__).resolve().parents[2]


def one_json_line(result: subprocess.CompletedProcess) -> dict:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    return json.loads(lines[0])


def run_import(run_main, data_root, *args):
    return run_main("--mode", "cli", "--data-root", str(data_root), "import-pack", *args)


def test_command_table_has_import_pack_and_replay():
    # E-006 thêm `replay` (plan E-006, Việc 4); import-pack giữ nguyên.
    import main

    assert set(main.CLI_COMMANDS) == {"import-pack", "replay", "replay-web", "translate-text"}


def test_import_valid_pack_by_flag(run_main, data_root, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    result = run_import(run_main, data_root, "--archive_path", str(pack.path))
    assert result.returncode == 0, result.stderr
    body = one_json_line(result)
    assert list(body) == object_keys("pack_import_result")
    assert body == {"pack_id": "vad-a", "version": "1.0.0", "replaced_version": None, "files_verified": 3}
    assert (data_root / "packs" / "vad-a" / "manifest.json").is_file()
    assert not any((data_root / "packs" / ".staging").iterdir())


def test_import_valid_pack_by_input_file_and_replace(run_main, data_root, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    order = tmp_path / "order.json"
    order.write_text(json.dumps({"archive_path": str(pack.path)}), encoding="utf-8")
    assert run_import(run_main, data_root, "--input", str(order)).returncode == 0
    second = run_import(run_main, data_root, "--input", str(order))
    assert second.returncode == 0
    assert one_json_line(second)["replaced_version"] == "1.0.0"


def test_import_logs_pack_imported_without_paths(run_main, data_root, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    run_import(run_main, data_root, "--archive_path", str(pack.path))
    (log_file,) = (data_root / "logs").glob("engine-*.jsonl")
    record = json.loads(log_file.read_text(encoding="utf-8").splitlines()[0])
    assert (record["stage"], record["event"], record["detail"]) == ("pack", "pack_imported", "vad-a@1.0.0")
    assert str(tmp_path) not in log_file.read_text(encoding="utf-8")


def test_missing_archive_exits_3(run_main, data_root, tmp_path):
    result = run_import(run_main, data_root, "--archive_path", str(tmp_path / "missing.zip"))
    assert result.returncode == 3
    assert one_json_line(result)["code"] == "ERR_NOT_FOUND"


def test_invalid_pack_exits_5(run_main, data_root, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", tamper={"model.bin": b"wrong"})
    result = run_import(run_main, data_root, "--archive_path", str(pack.path))
    assert result.returncode == 5
    assert one_json_line(result)["code"] == "ERR_PACK_INVALID"
    assert not (data_root / "packs" / "vad-a").exists()


def test_no_argument_exits_2(run_main, data_root):
    result = run_import(run_main, data_root)
    assert result.returncode == 2
    assert one_json_line(result)["code"] == "ERR_VALIDATION"


def test_both_ways_of_giving_the_argument_exit_2(run_main, data_root, tmp_path):
    order = tmp_path / "o.json"
    order.write_text(json.dumps({"archive_path": "x"}))
    result = run_import(run_main, data_root, "--input", str(order), "--archive_path", "x")
    assert result.returncode == 2
    assert one_json_line(result)["code"] == "ERR_VALIDATION"


@pytest.mark.parametrize("content", ["{broken", "[1]", '"text"', '{"archive_path": "x", "extra": 1}', "{}"])
def test_bad_input_file_exits_2(run_main, data_root, tmp_path, content):
    order = tmp_path / "o.json"
    order.write_text(content)
    result = run_import(run_main, data_root, "--input", str(order))
    assert result.returncode == 2
    assert one_json_line(result)["code"] == "ERR_VALIDATION"


def test_unreadable_input_file_and_unknown_flag_exit_2(run_main, data_root, tmp_path):
    assert run_import(run_main, data_root, "--input", str(tmp_path / "nope.json")).returncode == 2
    assert run_import(run_main, data_root, "--archive_path", "x", "--bogus", "1").returncode == 2
    assert run_import(run_main, data_root, "--archive_path", "").returncode == 2


def test_packs_dir_is_under_data_root(run_main, data_root, tmp_path):
    run_import(run_main, data_root, "--archive_path", str(tmp_path / "missing.zip"))
    assert (data_root / "packs").is_dir()


def test_stdout_is_exactly_one_line_even_on_failure(run_main, data_root, tmp_path):
    for args in (("--archive_path", str(tmp_path / "missing.zip")), ()):
        result = run_import(run_main, data_root, *args)
        assert len(result.stdout.splitlines()) == 1


def test_contract_exit_code_table_covers_labels_of_import_pack_cli():
    import tomllib

    with open(ENGINE_DIR / "configs" / "engine.toml", "rb") as f:
        codes = tomllib.load(f)["cli_exit_codes"]
    declared = load_api_contract()["clause_b_engine"]["manage_packs"]["endpoints"]["import_pack_cli"]["output"]
    assert all(str(label) in codes for label in declared)
