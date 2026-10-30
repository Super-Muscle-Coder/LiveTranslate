"""Main của bench cho B-004: lệnh con `run-ui`, ráp nối trình duyệt, mã thoát. Không mở trình duyệt, không chạy engine."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = BENCH_DIR / "main.py"
sys.path.insert(0, str(BENCH_DIR / "tests" / "run_replay"))

from rr_support import DIRECTION, TUNING, make_dataset  # noqa: E402


def run_main(*args: str):
    return subprocess.run([sys.executable, str(MAIN_PY), *args], capture_output=True, text=True, encoding="utf-8", timeout=120)


def one_line(result) -> object:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, (result.stdout, result.stderr)
    return json.loads(lines[0])


def order(tmp_path: Path, **over) -> dict:
    value = {
        "dataset_dir": str(make_dataset(tmp_path)), "clip_ids": [], "direction": dict(DIRECTION), "tuning": dict(TUNING),
        "engine_data_root": str(tmp_path / "engine_data"), "pack_archives": [], "cpu_core_limit": None,
        "repeat_count": 1, "out_dir": str(tmp_path / "out"), "label": "synthetic-cfg",
    }
    value.update(over)
    return value


def test_run_ui_is_a_registered_command_next_to_run():
    import main

    assert main.CLI_COMMANDS["run-ui"] is main.run_ui_command and main.CLI_COMMANDS["run"] is main.run_command


def test_run_ui_without_input_is_400_exit_2():
    result = run_main("run-ui")
    body = one_line(result)
    assert result.returncode == 2 and body["code"] == "ERR_VALIDATION"


def test_run_ui_with_an_unreadable_input_is_400_exit_2(tmp_path):
    result = run_main("run-ui", "--input", str(tmp_path / "missing.json"))
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"


def test_run_ui_with_an_order_that_has_an_extra_key_is_400(tmp_path):
    path = tmp_path / "order.json"
    path.write_text(json.dumps(order(tmp_path, extra=1)), encoding="utf-8")
    result = run_main("run-ui", "--input", str(path))
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"


def test_run_ui_with_a_missing_dataset_is_404_exit_3_before_any_browser_or_engine_starts(tmp_path):
    path = tmp_path / "order.json"
    path.write_text(json.dumps(order(tmp_path, dataset_dir=str(tmp_path / "nope"))), encoding="utf-8")
    result = run_main("run-ui", "--input", str(path))
    assert result.returncode == 3 and one_line(result)["code"] == "ERR_NOT_FOUND"
    assert not (tmp_path / "engine_data").exists()


def test_the_router_for_run_ui_has_a_browser_factory_and_the_one_for_run_has_none():
    import main

    context = main.BenchContext(bench_dir=BENCH_DIR, engine_executable="engine/.venv/Scripts/python.exe engine/main.py")
    with_browser = main.run_replay_router(context, with_browser=True)
    without = main.run_replay_router(context)
    assert with_browser._service._browsers is not None and without._service._browsers is None


def test_the_browser_factory_takes_its_values_from_the_run_replay_configs():
    import main
    from workflows.run_replay.entities import RunReplayConfig

    context = main.BenchContext(bench_dir=BENCH_DIR, engine_executable="engine/.venv/Scripts/python.exe engine/main.py")
    router = main.run_replay_router(context, with_browser=True)
    config: RunReplayConfig = router._c
    browser = router._service._browsers.new()
    assert (browser._channel, browser._headless) == (config.web.browser_channel, config.web.headless) == ("msedge", True)
    assert browser._viewport == {"width": 1280, "height": 720} and browser._timeout_ms == config.web.browser_timeout_ms


def test_importing_main_loads_neither_playwright_nor_torch():
    code = "import sys; sys.path.insert(0, r'%s'); import main; print('playwright' in sys.modules, 'torch' in sys.modules)" % BENCH_DIR
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=60)
    assert result.stdout.split() == ["False", "False"], result.stderr
