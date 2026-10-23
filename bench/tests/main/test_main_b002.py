"""Main của bench cho B-002: hai lệnh con mới, tách lệnh engine, mã thoát. Không dùng engine giả (không có đường chọn nó)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = BENCH_DIR / "main.py"
sys.path.insert(0, str(BENCH_DIR / "tests" / "validate_dataset"))
sys.path.insert(0, str(BENCH_DIR / "tests" / "run_replay"))

from rr_support import DIRECTION, TUNING, make_dataset  # noqa: E402
from vd_support import build, clip  # noqa: E402


def run_main(*args: str):
    return subprocess.run([sys.executable, str(MAIN_PY), *args], capture_output=True, text=True, encoding="utf-8", timeout=120)


def one_line(result) -> object:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, (result.stdout, result.stderr)
    assert result.stdout.isascii()
    return json.loads(lines[0])


def write_json(path: Path, payload) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_command_table_has_the_three_b002_commands():
    import main

    assert {"build-pack", "validate-dataset", "run"} <= set(main.CLI_COMMANDS)      # B-003 thêm summarize (test_main_b003)


def test_environment_config_has_engine_executable():
    import main

    value = main.read_toml(main.BENCH_TOML)["environment_config"]["engine_executable"]
    assert value.split()[0].endswith("python.exe") and value.split()[1] == "engine/main.py"


def test_engine_command_is_split_and_resolved_under_the_repo_root(tmp_path):
    import main

    (tmp_path / "engine").mkdir()
    (tmp_path / "engine" / "main.py").write_text("", encoding="utf-8")
    (tmp_path / "my python").mkdir()
    (tmp_path / "my python" / "py.exe").write_text("", encoding="utf-8")
    command = main.engine_command("engine/main.py", tmp_path)
    assert command == [str(tmp_path / "engine" / "main.py")]
    quoted = main.engine_command('"my python/py.exe" engine/main.py --flag', tmp_path)
    assert quoted == [str(tmp_path / "my python" / "py.exe"), str(tmp_path / "engine" / "main.py"), "--flag"]


def test_the_default_engine_command_points_at_real_files():
    import main

    command = main.engine_command(main.read_toml(main.BENCH_TOML)["environment_config"]["engine_executable"], main.REPO_ROOT)
    assert all(Path(token).exists() for token in command), command


def test_main_never_selects_a_fake_engine():
    source = MAIN_PY.read_text(encoding="utf-8")
    assert "fake" not in source.lower()


def test_validate_dataset_prints_one_report_line_exit_0(tmp_path):
    directory = build(tmp_path, [clip("c1")])
    result = run_main("validate-dataset", "--input", str(write_json(tmp_path / "o.json", {"dataset_dir": str(directory)})))
    body = one_line(result)
    assert result.returncode == 0, result.stderr
    assert list(body) == ["dataset_id", "ok", "clip_count", "speaker_count", "issues"] and body["ok"] is True


def test_validate_dataset_with_errors_still_exits_0_and_says_ok_false(tmp_path):
    directory = build(tmp_path, [clip("c1", audio_file="audio/gone.wav")], write_audio=False)
    result = run_main("validate-dataset", "--input", str(write_json(tmp_path / "o.json", {"dataset_dir": str(directory)})))
    body = one_line(result)
    assert result.returncode == 0 and body["ok"] is False and body["issues"][0]["code"] == "E_AUDIO_MISSING"


def test_validate_dataset_missing_dir_is_exit_3(tmp_path):
    result = run_main("validate-dataset", "--input", str(write_json(tmp_path / "o.json", {"dataset_dir": str(tmp_path / "x")})))
    assert one_line(result)["code"] == "ERR_NOT_FOUND" and result.returncode == 3


@pytest.mark.parametrize("command", ["validate-dataset", "run"])
def test_missing_or_unreadable_input_is_exit_2(tmp_path, command):
    assert run_main(command).returncode == 2
    result = run_main(command, "--input", str(tmp_path / "gone.json"))
    assert one_line(result)["code"] == "ERR_VALIDATION" and result.returncode == 2
    bad = tmp_path / "bad.json"
    bad.write_text("[1]", encoding="utf-8")
    assert run_main(command, "--input", str(bad)).returncode == 2


def test_run_with_a_bad_order_is_exit_2(tmp_path):
    order = {"dataset_dir": str(tmp_path), "surplus": 1}
    result = run_main("run", "--input", str(write_json(tmp_path / "o.json", order)))
    assert one_line(result)["code"] == "ERR_VALIDATION" and result.returncode == 2


def test_run_with_a_missing_dataset_is_exit_3_without_touching_the_engine(tmp_path):
    order = {
        "dataset_dir": str(tmp_path / "nowhere"), "clip_ids": [], "direction": DIRECTION, "tuning": TUNING,
        "engine_data_root": str(tmp_path / "data"), "pack_archives": [], "cpu_core_limit": None, "repeat_count": 1,
        "out_dir": str(tmp_path / "out"), "label": "synthetic-cfg",
    }
    result = run_main("run", "--input", str(write_json(tmp_path / "o.json", order)))
    assert one_line(result)["code"] == "ERR_NOT_FOUND" and result.returncode == 3
    assert not (tmp_path / "data").exists() and not (tmp_path / "out").exists()


def test_run_with_an_unusable_dataset_is_exit_5(tmp_path):
    dataset = make_dataset(tmp_path)
    (dataset / "audio" / "synthetic-a.wav").write_bytes(b"broken")
    order = {
        "dataset_dir": str(dataset), "clip_ids": [], "direction": DIRECTION, "tuning": TUNING,
        "engine_data_root": str(tmp_path / "data"), "pack_archives": [], "cpu_core_limit": None, "repeat_count": 1,
        "out_dir": str(tmp_path / "out"), "label": "synthetic-cfg",
    }
    result = run_main("run", "--input", str(write_json(tmp_path / "o.json", order)))
    assert one_line(result)["code"] == "ERR_DATASET_INVALID" and result.returncode == 5


def test_a_full_command_does_not_load_torch(tmp_path):
    directory = build(tmp_path)
    order = write_json(tmp_path / "o.json", {"dataset_dir": str(directory)})
    code = ("import sys; sys.path.insert(0, r'%s'); import main; rc = main.run(['validate-dataset', '--input', r'%s']); "
            "assert rc == 0 and 'torch' not in sys.modules and 'transformers' not in sys.modules; print('ok')") % (BENCH_DIR, order)
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=120)
    assert result.stdout.strip().endswith("ok"), (result.stdout, result.stderr)
