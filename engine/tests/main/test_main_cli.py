from __future__ import annotations

import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from contract_types import load_api_contract, object_keys_of

ENGINE_DIR = Path(__file__).resolve().parents[2]


def one_json_line(result: subprocess.CompletedProcess) -> dict:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    return json.loads(lines[0])


def assert_error_body(body: dict, code: str):
    assert list(body) == object_keys_of(load_api_contract()["clause_a_common"]["error_body"])
    assert body["code"] == code
    assert isinstance(body["message"], str) and body["message"]
    assert body["details"] is None


def test_cli_without_subcommand_is_validation_error(run_main, data_root):
    result = run_main("--mode", "cli", "--data-root", str(data_root))
    assert result.returncode == 2
    assert_error_body(one_json_line(result), "ERR_VALIDATION")
    assert (data_root / "logs").is_dir()


def test_cli_unknown_subcommand_is_validation_error(run_main, data_root):
    result = run_main("--mode", "cli", "--data-root", str(data_root), "frobnicate", "--x", "1")
    assert result.returncode == 2
    assert_error_body(one_json_line(result), "ERR_VALIDATION")


def test_cli_import_pack_with_unreadable_input_is_validation_error(run_main, data_root):
    result = run_main("--mode", "cli", "--data-root", str(data_root), "import-pack", "--input", "x.json")
    assert result.returncode == 2
    assert_error_body(one_json_line(result), "ERR_VALIDATION")


def test_cli_bad_option_value_is_validation_error_on_stdout(run_main, data_root):
    result = run_main("--mode=cli", "--data-root")
    assert result.returncode == 2
    assert_error_body(one_json_line(result), "ERR_VALIDATION")


def test_default_mode_is_web_and_not_available(run_main, data_root):
    result = run_main("--data-root", str(data_root))
    assert result.returncode == 1
    assert result.stdout == ""
    assert "E-007" in result.stderr


def test_desktop_mode_not_available(run_main, data_root):
    result = run_main("--mode", "desktop", "--data-root", str(data_root))
    assert result.returncode == 1
    assert result.stdout == ""
    assert "E-010" in result.stderr


def test_no_process_log_file_is_created_without_events(run_main, data_root):
    run_main("--mode", "cli", "--data-root", str(data_root))
    assert list((data_root / "logs").iterdir()) == []


def test_decoy_local_appdata_untouched(run_main, data_root, decoy_local_appdata):
    run_main("--mode", "cli", "--data-root", str(data_root))
    run_main("--data-root", str(data_root))
    assert list(decoy_local_appdata.iterdir()) == []


def test_default_data_root_uses_local_appdata(run_main, decoy_local_appdata):
    result = run_main("--mode", "cli")
    assert result.returncode == 2
    assert (decoy_local_appdata / "LiveTranslate" / "logs").is_dir()


def test_torch_on_pythonpath_is_refused_then_normal_again(run_main, data_root, tmp_path):
    fake = tmp_path / "fake_site"
    (fake / "torch").mkdir(parents=True)
    (fake / "torch" / "__init__.py").write_text("")
    result = run_main("--mode", "cli", "--data-root", str(data_root), pythonpath=[fake])
    assert result.returncode == 1
    body = one_json_line(result)
    assert_error_body(body, "ERR_INTERNAL")
    assert "torch" in body["message"]

    web = run_main("--data-root", str(data_root), pythonpath=[fake])
    assert web.returncode == 1 and web.stdout == "" and "torch" in web.stderr

    again = run_main("--mode", "cli", "--data-root", str(data_root))
    assert again.returncode == 2
    assert_error_body(one_json_line(again), "ERR_VALIDATION")


@pytest.mark.parametrize("name", ["faster_whisper", "whisper"])
def test_other_forbidden_modules_are_refused(run_main, data_root, tmp_path, name):
    fake = tmp_path / "fake_site"
    (fake / name).mkdir(parents=True)
    (fake / name / "__init__.py").write_text("")
    result = run_main("--mode", "cli", "--data-root", str(data_root), pythonpath=[fake])
    assert result.returncode == 1
    assert name in one_json_line(result)["message"]


def test_unexpected_error_is_internal_without_traceback_on_stdout(run_main, tmp_path):
    blocker = tmp_path / "a_file"
    blocker.write_text("x")
    result = run_main("--mode", "cli", "--data-root", str(blocker / "child"))
    assert result.returncode == 1
    assert_error_body(one_json_line(result), "ERR_INTERNAL")
    assert "Traceback" in result.stderr


def test_main_only_pulls_stdlib_and_engine_modules(data_root, tmp_path):
    script = textwrap.dedent(
        f"""
        import contextlib, io, json, sys
        sys.path.insert(0, {str(ENGINE_DIR)!r})
        baseline = set(sys.modules)
        import main
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main.run(["--mode", "cli", "--data-root", {str(data_root)!r}])
        engine_names = {{p.stem for p in main.ENGINE_DIR.glob("*.py")}} | {{p.name for p in main.ENGINE_DIR.iterdir() if p.is_dir()}}
        new = {{name.split(".")[0] for name in set(sys.modules) - baseline}}
        foreign = sorted(n for n in new if n not in sys.stdlib_module_names and n not in engine_names)
        print(json.dumps({{"code": code, "foreign": foreign, "torch": "torch" in sys.modules, "stdout": buffer.getvalue()}}))
        """
    )
    script_path = tmp_path / "probe.py"
    script_path.write_text(script, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(script_path)], capture_output=True, text=True, encoding="utf-8", timeout=60
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout.splitlines()[-1])
    assert report["code"] == 2
    assert report["foreign"] == []
    assert report["torch"] is False
    assert len(report["stdout"].splitlines()) == 1


def test_registered_subcommand_runs_and_prints_one_line(data_root, capsys):
    import main

    seen = {}

    def handler(args, context):
        seen["args"] = args
        context.event_log.emit("machine", "hardware_inspected")
        return 200, {"ok": True}

    main.CLI_COMMANDS["probe"] = handler
    try:
        code = main.run(["--mode", "cli", "--data-root", str(data_root), "probe", "--input", "f.json"])
    finally:
        del main.CLI_COMMANDS["probe"]
    out = capsys.readouterr().out
    assert code == 0
    assert out.splitlines() == ['{"ok":true}']
    assert seen["args"] == ["--input", "f.json"]
    (log_file,) = (data_root / "logs").glob("engine-*.jsonl")
    assert json.loads(log_file.read_text().splitlines()[0])["event"] == "hardware_inspected"
