"""Luồng đúng của `bench text-eval` với engine giả: chọn câu, thứ tự, bản chép, manifest, thư mục lần chạy, nhập gói."""
from __future__ import annotations

import json
import re
from pathlib import Path

from te_support import ROWS, argument_after, make_stack, read_calls, write_sentences

MANIFEST_KEYS = ["run_id", "label", "direction", "sentences_path", "sentence_ids", "result_path", "engine_version",
                 "pack_ids", "load_ms", "started_wall_ms"]
RUN_ID = re.compile(r"^synthetic-cfg-r0-\d{8}t\d{6}$")


def run_ok(stack, **order) -> dict:
    label, body = stack.router.run_cli(stack.order(**order))
    assert label == 200, body
    return body


def test_the_manifest_has_exactly_the_ten_contract_keys_in_order(tmp_path, fake_env):
    body = run_ok(make_stack(tmp_path))
    assert list(body) == MANIFEST_KEYS
    assert RUN_ID.match(body["run_id"]) and body["label"] == "synthetic-cfg"
    assert body["direction"] == {"source_lang": "vi", "target_lang": "en"}
    assert (body["engine_version"], body["pack_ids"], body["load_ms"]) == ("0.0.0-fake", ["mt-fake"], 11)
    assert isinstance(body["started_wall_ms"], int) and body["started_wall_ms"] > 1_700_000_000_000


def test_only_sentences_of_the_source_language_are_translated_in_file_order(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    body = run_ok(stack)
    assert body["sentence_ids"] == ["s-001", "s-003", "s-004"]
    sent = read_calls(fake_env.calls)[-1]["order"]["sentences"]
    assert sent == ["synthetic vi one", "synthetic vi three", "synthetic vi four"]
    reverse = run_ok(stack, direction={"source_lang": "en", "target_lang": "vi"}, label="synthetic-rev")
    assert reverse["sentence_ids"] == ["s-002", "s-005"]
    assert read_calls(fake_env.calls)[-1]["order"]["sentences"] == ["synthetic en two", "synthetic en five"]


def test_the_order_file_given_to_the_engine_has_exactly_the_four_keys(tmp_path, fake_env):
    body = run_ok(make_stack(tmp_path))
    call = read_calls(fake_env.calls)[-1]
    assert list(call["order"]) == ["direction", "mt_threads", "sentences", "output_path"]
    assert call["order"]["mt_threads"] == 2 and call["order"]["output_path"] == body["result_path"]
    assert call["order"]["direction"] == {"source_lang": "vi", "target_lang": "en"}


def test_the_engine_is_called_in_cli_mode_with_the_data_root_and_the_order_in_the_run_directory(tmp_path, fake_env):
    body = run_ok(make_stack(tmp_path))
    argv = read_calls(fake_env.calls)[-1]["argv"]
    assert argv[:2] == ["--mode", "cli"] and argument_after(argv, "--data-root") == str(tmp_path / "engine_data")
    assert argv[4] == "translate-text"
    run_dir = Path(body["result_path"]).parent
    assert Path(argument_after(argv, "--input")) == run_dir / "text_translation_order.json"


def test_the_sentences_file_is_copied_into_the_run_directory_and_the_manifest_points_at_the_copy(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    body = run_ok(stack)
    copy = Path(body["sentences_path"])
    assert copy.parent == Path(body["result_path"]).parent and copy.name == "sentences.jsonl"
    original = tmp_path / "sentences.jsonl"
    assert copy != original and copy.read_bytes() == original.read_bytes()
    original.write_text("changed later\n", encoding="utf-8")          # sửa kịch bản sau không làm lệch lần chạy cũ
    assert len(copy.read_text(encoding="utf-8").splitlines()) == len(ROWS)


def test_the_run_directory_holds_the_copy_order_result_manifest_and_environment(tmp_path, fake_env):
    body = run_ok(make_stack(tmp_path))
    run_dir = tmp_path / "out" / body["run_id"]
    assert sorted(p.name for p in run_dir.iterdir()) == [
        "environment.json", "sentences.jsonl", "text_eval_manifest.json", "text_translation_order.json",
        "text_translation_result.json"]
    assert json.loads((run_dir / "text_eval_manifest.json").read_text(encoding="utf-8")) == body
    assert Path(body["result_path"]) == run_dir / "text_translation_result.json"
    assert len(json.loads(Path(body["result_path"]).read_text(encoding="utf-8"))["items"]) == 3


def test_environment_json_records_machine_python_libraries_and_engine_version(tmp_path, fake_env):
    body = run_ok(make_stack(tmp_path))
    env = json.loads((tmp_path / "out" / body["run_id"] / "environment.json").read_text(encoding="utf-8"))
    assert set(env) == {"cpu", "logical_cores", "physical_cores", "ram_mb", "os", "python", "libraries", "engine_version"}
    assert env["engine_version"] == "0.0.0-fake" and env["logical_cores"] >= 1 and env["ram_mb"] > 0
    assert env["cpu"] and env["python"].startswith("3.") and "psutil" in env["libraries"]


def test_empty_pack_archives_never_calls_import_pack(tmp_path, fake_env):
    run_ok(make_stack(tmp_path))
    argvs = [c["argv"] for c in read_calls(fake_env.calls)]
    assert len(argvs) == 1 and argvs[0][4] == "translate-text"


def test_pack_archives_are_imported_in_order_into_the_data_root_before_translating(tmp_path, fake_env):
    archives = []
    for name in ("vad-1.0.0.zip", "mt-1.0.0.zip"):
        path = tmp_path / name
        path.write_bytes(b"zip")
        archives.append(str(path))
    run_ok(make_stack(tmp_path), pack_archives=archives)
    argvs = [c["argv"] for c in read_calls(fake_env.calls)]
    assert [a[4] for a in argvs] == ["import-pack", "import-pack", "translate-text"]
    assert [argument_after(a, "--archive_path") for a in argvs[:2]] == archives
    assert all(argument_after(a, "--data-root") == str(tmp_path / "engine_data") for a in argvs)
    assert (tmp_path / "engine_data" / "packs" / "vad-1.0.0").is_dir()


def test_a_second_run_with_the_same_label_gets_its_own_directory_or_is_refused_never_overwritten(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    first = run_ok(stack)
    label, body = stack.router.run_cli(stack.order())
    assert (tmp_path / "out" / first["run_id"] / "text_eval_manifest.json").is_file()
    assert label == 200 and body["run_id"] != first["run_id"] or (label, body["code"]) == (400, "ERR_VALIDATION")


def test_non_ascii_sentences_pass_through_unchanged(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    write_sentences(tmp_path / "sentences.jsonl", [("s-001", "vi", "Xin chào, tôi tên là Nghi.", None, None)])
    body = run_ok(stack)
    assert read_calls(fake_env.calls)[-1]["order"]["sentences"] == ["Xin chào, tôi tên là Nghi."]
    result = json.loads(Path(body["result_path"]).read_text(encoding="utf-8"))
    assert result["items"][0]["translation"] == "T:Xin chào, tôi tên là Nghi."
