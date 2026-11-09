"""E-018 (hợp đồng 2.1.0): lệnh `engine translate-text` ở Main. Không cần mô hình (gói giả hoặc thiếu gói)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
TRANSLATE_LIVE_TESTS = ENGINE_DIR / "tests" / "translate_live"


def one_json_line(result: subprocess.CompletedProcess) -> dict:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"stdout={result.stdout!r} stderr={result.stderr!r}"
    return json.loads(lines[0])


def valid_order(tmp_path: Path, **overrides) -> Path:
    order = {
        "direction": {"source_lang": "vi", "target_lang": "en"}, "mt_threads": 1,
        "sentences": ["Xin chào."], "output_path": str(tmp_path / "result.json"),
    }
    order.update(overrides)
    path = tmp_path / "order.json"
    path.write_text(json.dumps(order), encoding="utf-8")
    return path


def import_main():
    sys.path.insert(0, str(ENGINE_DIR))
    try:
        import main

        return main
    finally:
        sys.path.remove(str(ENGINE_DIR))


def test_translate_text_is_registered_as_a_cli_command():
    assert "translate-text" in import_main().CLI_COMMANDS


@pytest.mark.parametrize("args", [
    [],
    ["--input"],
    ["--input", "missing.json"],
    ["--input", "a.json", "--bogus", "1"],
    ["--archive_path", "x.zip"],
])
def test_bad_arguments_are_a_validation_error(run_main, data_root, args):
    result = run_main("--mode", "cli", "--data-root", str(data_root), "translate-text", *args)
    assert result.returncode == 2
    body = one_json_line(result)
    assert body["code"] == "ERR_VALIDATION" and list(body) == ["code", "message", "details"]


def test_an_input_that_is_not_an_object_is_a_validation_error(run_main, data_root, tmp_path):
    path = tmp_path / "list.json"
    path.write_text("[1, 2]", encoding="utf-8")
    result = run_main("--mode", "cli", "--data-root", str(data_root), "translate-text", "--input", str(path))
    assert result.returncode == 2 and one_json_line(result)["code"] == "ERR_VALIDATION"


@pytest.mark.parametrize("override", [
    {"extra": 1},
    {"mt_threads": "2"},
    {"sentences": []},
    {"sentences": ["ok", "  "]},
    {"direction": {"source_lang": "vi"}},
    {"output_path": "relative.json"},
])
def test_a_bad_order_is_a_validation_error_before_any_session_or_model(run_main, data_root, tmp_path, override):
    path = valid_order(tmp_path, **override)
    result = run_main("--mode", "cli", "--data-root", str(data_root), "translate-text", "--input", str(path))
    assert result.returncode == 2
    assert one_json_line(result)["code"] == "ERR_VALIDATION"
    assert not list((data_root / "logs").glob("s*.jsonl"))
    assert not (tmp_path / "result.json").exists()


def test_without_the_packs_it_is_pack_missing_and_writes_nothing(run_main, data_root, tmp_path):
    result = run_main("--mode", "cli", "--data-root", str(data_root), "translate-text", "--input", str(valid_order(tmp_path)))
    assert result.returncode == 3
    assert one_json_line(result)["code"] == "ERR_PACK_MISSING"
    assert not (tmp_path / "result.json").exists() and not list(tmp_path.glob("*.tmp"))
    assert not list((data_root / "logs").glob("s*.jsonl"))


@pytest.mark.parametrize("mode_args", [[], ["--mode", "desktop"]])
def test_the_web_and_desktop_modes_refuse_the_subcommand_without_starting_anything(run_main, data_root, tmp_path, mode_args):
    result = run_main(*mode_args, "--data-root", str(data_root), "translate-text", "--input", str(valid_order(tmp_path)))
    assert result.returncode == 2 and result.stdout == ""
    assert "ERR_VALIDATION" in result.stderr and "subcommand" in result.stderr
    assert not (tmp_path / "result.json").exists()


def test_the_command_does_not_load_audio_or_recognition_libraries(decoy_local_appdata, tmp_path):
    order = valid_order(tmp_path)
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]); import main, json\n"
        "rc = main.run(['--mode', 'cli', '--data-root', sys.argv[2], 'translate-text', '--input', sys.argv[3]])\n"
        "heavy = [m for m in ('sounddevice', 'sherpa_onnx', 'soxr') if m in sys.modules]\n"
        "sys.stderr.write(json.dumps({'rc': rc, 'heavy': heavy}) + '\\n')\n"
    )
    env = dict(os.environ, LOCALAPPDATA=str(decoy_local_appdata))
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [sys.executable, "-c", code, str(ENGINE_DIR), str(tmp_path / "dr"), str(order)],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=120,
    )
    report = json.loads(result.stderr.strip().splitlines()[-1])
    assert report == {"rc": 3, "heavy": []}  # 3 = ERR_PACK_MISSING: dừng ở bước chọn đường gói, sau khi đã ráp Router


def test_the_builder_does_not_use_the_audio_pipeline_builder():
    import ast

    tree = ast.parse((ENGINE_DIR / "main.py").read_text(encoding="utf-8"))
    builder = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "build_text_translation_router")
    called = {n.func.id for n in ast.walk(builder) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    assert "build_pipeline_routers" not in called and "build_session_router" not in called
    imported = {a.module for n in ast.walk(builder) if isinstance(n, ast.ImportFrom) for a in [n]}
    assert not {m for m in imported if m and (m.startswith("workflows.capture_audio") or m.startswith("workflows.recognize_speech"))}


def test_stdout_is_one_json_line_equal_to_the_summary_and_exit_code_zero(tmp_path, monkeypatch, capsys):
    """Main in thân bằng một lần print_result; thân là đúng text_translation_summary và khớp tệp kết quả (Router giả cổng, Main thật)."""
    sys.path.insert(0, str(TRANSLATE_LIVE_TESTS))
    try:
        from tl_support import Harness
    finally:
        sys.path.remove(str(TRANSLATE_LIVE_TESTS))
    main = import_main()
    harness = Harness()
    monkeypatch.setattr(main, "build_text_translation_router", lambda context: harness.router)
    order_path = valid_order(tmp_path, sentences=["Âm lượng tivi giảm.", "Hai"])
    label, body = main.translate_text_command(["--input", str(order_path)], context=None)
    main.print_result(body)
    out = capsys.readouterr().out
    assert label == 200 and out.count("\n") == 1
    printed = json.loads(out)
    result = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert printed == body
    assert printed == {
        "output_path": str(tmp_path / "result.json"), "sentence_count": 2, "engine_version": result["engine_version"],
        "pack_ids": result["pack_ids"], "load_ms": result["load_ms"],
    }
    assert out.isascii()  # luật cli: stdout ASCII (ensure_ascii), chữ có dấu chỉ ở tệp kết quả


def test_a_bad_order_reaches_the_router_as_400_and_exit_code_is_two(tmp_path, monkeypatch):
    sys.path.insert(0, str(TRANSLATE_LIVE_TESTS))
    try:
        from tl_support import Harness
    finally:
        sys.path.remove(str(TRANSLATE_LIVE_TESTS))
    main = import_main()
    harness = Harness()
    monkeypatch.setattr(main, "build_text_translation_router", lambda context: harness.router)
    label, body = main.translate_text_command(["--input", str(valid_order(tmp_path, sentences=[]))], context=None)
    assert label == 400 and body["code"] == "ERR_VALIDATION"
    assert harness.timeline.names({"port"}) == []
