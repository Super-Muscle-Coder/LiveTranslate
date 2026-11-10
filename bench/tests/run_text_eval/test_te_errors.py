"""Mọi nhánh 502 của `bench text-eval` (engine giả hỏng theo từng cách) và việc dọn thư mục lần chạy."""
from __future__ import annotations

import sys

import pytest
from te_support import make_stack, read_calls


def fail_with(tmp_path, fake_env, mode: str, **config) -> dict:
    fake_env.set("FAKE_ENGINE_MODE", mode)
    stack = make_stack(tmp_path, **config)
    label, body = stack.router.run_cli(stack.order())
    assert (label, body["code"]) == (502, "ERR_ENGINE_FAILED"), body
    return body


@pytest.mark.parametrize("mode, details", [
    ("translate_fail", "ERR_FAKE_FAILURE"), ("bad_summary", "bad_summary"), ("no_stdout", "bad_summary"),
    ("two_lines", "bad_summary"), ("count_mismatch", "summary_mismatch"), ("path_mismatch", "summary_mismatch"),
    ("no_result", "result_missing"), ("bad_result_count", "result_count"), ("bad_result_index", "result_item 0"),
])
def test_a_wrong_engine_answer_is_502_with_a_short_reason(tmp_path, fake_env, mode, details):
    assert fail_with(tmp_path, fake_env, mode)["details"] == details


def test_a_not_found_from_the_engine_is_502_with_the_four_pack_hint(tmp_path, fake_env):
    body = fail_with(tmp_path, fake_env, "translate_not_found")
    assert body["details"] == "ERR_NOT_FOUND" and "VAD and ASR" in body["message"]


def test_a_failing_import_pack_is_502_and_translate_text_is_never_called(tmp_path, fake_env):
    archive = tmp_path / "pack-1.0.0.zip"
    archive.write_bytes(b"zip")
    fake_env.set("FAKE_ENGINE_MODE", "import_fail")
    stack = make_stack(tmp_path)
    label, body = stack.router.run_cli(stack.order(pack_archives=[str(archive)]))
    assert (label, body["code"], body["details"]) == (502, "ERR_ENGINE_FAILED", "ERR_FAKE_FAILURE pack-1.0.0.zip")
    assert [c["argv"][4] for c in read_calls(fake_env.calls)] == ["import-pack"]


def test_an_engine_that_cannot_start_is_502(tmp_path, fake_env):
    stack = make_stack(tmp_path, command=[str(tmp_path / "no-such-engine.exe")])
    label, body = stack.router.run_cli(stack.order())
    assert (label, body["code"], body["details"]) == (502, "ERR_ENGINE_FAILED", "cannot_start")


def test_an_engine_that_runs_too_long_is_killed_and_is_502(tmp_path, fake_env):
    body = fail_with(tmp_path, fake_env, "hang", translate_base_timeout_s=1.5, translate_per_sentence_timeout_s=0.0)
    assert body["details"].startswith("timeout")


def test_a_failed_run_leaves_no_run_directory_but_keeps_the_data_root(tmp_path, fake_env):
    fail_with(tmp_path, fake_env, "translate_fail")
    assert list((tmp_path / "out").iterdir()) == [] and (tmp_path / "engine_data").is_dir()


def test_details_never_contain_a_full_path(tmp_path, fake_env):
    body = fail_with(tmp_path, fake_env, "path_mismatch")
    assert str(tmp_path) not in (body["details"] or "") and str(tmp_path) not in body["message"]


def test_the_fake_engine_is_the_only_thing_run(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    assert stack.service._engine._command[0] == sys.executable
