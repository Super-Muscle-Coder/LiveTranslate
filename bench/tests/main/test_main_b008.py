"""Main của bench cho B-008: lệnh con `text-eval`, ráp nối, mã thoát. Không chạy engine thật."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parents[2]
MAIN_PY = BENCH_DIR / "main.py"
sys.path.insert(0, str(BENCH_DIR / "tests" / "run_text_eval"))

from te_support import DIRECTION, write_sentences  # noqa: E402


def run_main(*args: str):
    return subprocess.run([sys.executable, str(MAIN_PY), *args], capture_output=True, text=True, encoding="utf-8", timeout=120)


def one_line(result) -> object:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, (result.stdout, result.stderr)
    return json.loads(lines[0])


def order(tmp_path: Path, **over) -> dict:
    write_sentences(tmp_path / "sentences.jsonl")
    value = {
        "label": "synthetic-cfg", "sentences_path": str(tmp_path / "sentences.jsonl"), "direction": dict(DIRECTION),
        "mt_threads": 2, "engine_data_root": str(tmp_path / "engine_data"), "pack_archives": [],
        "out_dir": str(tmp_path / "out"),
    }
    value.update(over)
    return value


def test_text_eval_is_a_registered_command():
    import main

    assert main.CLI_COMMANDS["text-eval"] is main.text_eval_command


def test_text_eval_without_input_is_400_exit_2():
    result = run_main("text-eval")
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"


def test_text_eval_with_an_unreadable_input_is_400_exit_2(tmp_path):
    result = run_main("text-eval", "--input", str(tmp_path / "missing.json"))
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"


def test_text_eval_with_an_extra_key_is_400_exit_2_and_creates_nothing(tmp_path):
    path = tmp_path / "order.json"
    path.write_text(json.dumps(order(tmp_path, extra=1)), encoding="utf-8")
    result = run_main("text-eval", "--input", str(path))
    assert result.returncode == 2 and one_line(result)["code"] == "ERR_VALIDATION"
    assert not (tmp_path / "engine_data").exists() and not (tmp_path / "out").exists()


def test_text_eval_with_a_missing_sentences_file_is_404_exit_3(tmp_path):
    path = tmp_path / "order.json"
    path.write_text(json.dumps(order(tmp_path, sentences_path=str(tmp_path / "nope.jsonl"))), encoding="utf-8")
    result = run_main("text-eval", "--input", str(path))
    assert result.returncode == 3 and one_line(result)["code"] == "ERR_NOT_FOUND"


def test_text_eval_with_no_sentence_for_the_direction_is_422_exit_5_before_the_engine_starts(tmp_path):
    path = tmp_path / "order.json"
    path.write_text(json.dumps(order(tmp_path, direction={"source_lang": "fr", "target_lang": "en"})), encoding="utf-8")
    result = run_main("text-eval", "--input", str(path))
    assert result.returncode == 5 and one_line(result)["code"] == "ERR_DATASET_INVALID"
    assert not (tmp_path / "out").exists()


def test_importing_main_does_not_load_the_heavy_libraries():
    code = "import sys; sys.path.insert(0, 'bench'); import main; " \
           "print(sorted(m for m in ('torch', 'psutil', 'numpy', 'soxr', 'playwright') if m in sys.modules))"
    result = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, cwd=str(BENCH_DIR.parent))
    assert result.stdout.strip() == "[]", result


def test_the_router_takes_its_values_from_the_workflow_configs():
    import main
    from workflows.run_text_eval.entities import TextEvalConfig

    context = main.BenchContext(bench_dir=BENCH_DIR, engine_executable="engine/.venv/Scripts/python.exe engine/main.py")
    router = main.run_text_eval_router(context)
    assert router._c == TextEvalConfig.from_toml(main.read_toml(main.RUN_TEXT_EVAL_TOML))
