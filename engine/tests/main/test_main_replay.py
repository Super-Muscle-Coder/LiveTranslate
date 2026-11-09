from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]


def one_json_line(result: subprocess.CompletedProcess) -> dict:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    return json.loads(lines[0])


def valid_request(tmp_path: Path, **overrides) -> Path:
    request = {
        "source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(tmp_path / "in.wav"), "realtime_factor": 1.0},
        "direction": {"source_lang": "vi", "target_lang": "en"},
        "log_text": False,
        "tuning": {"asr_threads": 1, "mt_threads": 1, "partials_enabled": True, "partial_interval_min_ms": 500, "partial_interval_max_ms": 1500},
    }
    request.update(overrides)
    path = tmp_path / "request.json"
    path.write_text(json.dumps(request), encoding="utf-8")
    return path


def test_command_table_is_exactly_import_pack_and_replay():
    sys.path.insert(0, str(ENGINE_DIR))
    try:
        import main

        assert set(main.CLI_COMMANDS) == {"import-pack", "replay", "replay-web", "translate-text"}
    finally:
        sys.path.remove(str(ENGINE_DIR))


def test_main_does_not_import_any_workflow_at_module_level():
    tree = ast.parse((ENGINE_DIR / "main.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            assert not (node.module or "").startswith("workflows"), node.module
        if isinstance(node, ast.Import):
            assert not any(a.name.startswith("workflows") for a in node.names)


@pytest.mark.parametrize("args", [
    [],
    ["--input"],
    ["--input", "missing.json"],
    ["--input", "a.json", "--input", "b.json", "--bogus", "1"],
    ["--archive_path", "x.zip"],
])
def test_replay_with_bad_arguments_is_a_validation_error(run_main, data_root, args):
    result = run_main("--mode", "cli", "--data-root", str(data_root), "replay", *args)
    assert result.returncode == 2
    body = one_json_line(result)
    assert body["code"] == "ERR_VALIDATION" and list(body) == ["code", "message", "details"]


def test_replay_with_input_that_is_not_an_object_is_a_validation_error(run_main, data_root, tmp_path):
    path = tmp_path / "list.json"
    path.write_text("[1, 2]", encoding="utf-8")
    result = run_main("--mode", "cli", "--data-root", str(data_root), "replay", "--input", str(path))
    assert result.returncode == 2 and one_json_line(result)["code"] == "ERR_VALIDATION"


@pytest.mark.parametrize("override", [
    {"extra": 1},
    {"log_text": "yes"},
    {"direction": {"source_lang": "vi"}},
    {"source": {"kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0}},
])
def test_replay_with_a_bad_request_is_a_validation_error(run_main, data_root, tmp_path, override):
    path = valid_request(tmp_path, **override)
    result = run_main("--mode", "cli", "--data-root", str(data_root), "replay", "--input", str(path))
    assert result.returncode == 2
    assert one_json_line(result)["code"] == "ERR_VALIDATION"
    assert not list((data_root / "logs").glob("s*.jsonl"))


def test_replay_without_the_packs_is_pack_missing(run_main, data_root, tmp_path):
    result = run_main("--mode", "cli", "--data-root", str(data_root), "replay", "--input", str(valid_request(tmp_path)))
    assert result.returncode == 3
    body = one_json_line(result)
    assert body["code"] == "ERR_PACK_MISSING"
    assert not list((data_root / "logs").glob("s*.jsonl"))  # không mở phiên khi chưa có đường gói


def test_replay_is_cli_only(run_main, data_root, tmp_path):
    # Chế độ web (mặc định) từ E-007a là máy chủ, không có lệnh con: từ chối ngay, không bao giờ khởi động máy chủ.
    result = run_main("--data-root", str(data_root), "replay", "--input", str(valid_request(tmp_path)))
    assert result.returncode == 2 and result.stdout == ""
    assert "ERR_VALIDATION" in result.stderr and "subcommand" in result.stderr


def test_import_pack_does_not_load_audio_or_model_libraries(decoy_local_appdata, tmp_path):
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]); import main, json\n"
        "rc = main.run(['--mode', 'cli', '--data-root', sys.argv[2], 'import-pack', '--input', 'missing.json'])\n"
        "heavy = [m for m in ('sounddevice', 'sherpa_onnx', 'ctranslate2', 'soxr', 'sentencepiece') if m in sys.modules]\n"
        "sys.stderr.write(json.dumps({'rc': rc, 'heavy': heavy}) + '\\n')\n"
    )
    env = dict(os.environ, LOCALAPPDATA=str(decoy_local_appdata))
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, "-c", code, str(ENGINE_DIR), str(tmp_path / "dr")], capture_output=True, text=True, encoding="utf-8", env=env, timeout=60,
    )
    report = json.loads(result.stderr.strip().splitlines()[-1])
    assert report == {"rc": 2, "heavy": []}
