"""Kiểm đơn (400), tệp không có (404), tệp câu sai (422) của `bench text-eval`; không việc nặng nào chạy trước các cổng này."""
from __future__ import annotations

import json

import pytest
from te_support import ROWS, make_stack, read_calls, sentence_row, write_sentences


def code_of(result) -> tuple[int, str]:
    label, body = result
    return label, body["code"]


# ------------------------------------------------------------------ 400
@pytest.mark.parametrize("change", [
    {"extra": 1}, {"label": "Bad Label"}, {"label": "x" * 60}, {"direction": {"source_lang": "vi"}},
    {"direction": {"source_lang": "vi", "target_lang": "vi"}}, {"direction": {"source_lang": "vie", "target_lang": "en"}},
    {"direction": "vi-en"}, {"mt_threads": 0}, {"mt_threads": True}, {"mt_threads": "2"}, {"mt_threads": 1.5},
    {"sentences_path": "relative.jsonl"}, {"engine_data_root": "relative"}, {"out_dir": "relative"},
    {"pack_archives": "none"}, {"pack_archives": ["relative.zip"]}, {"pack_archives": [3]},
])
def test_a_wrong_order_is_400_before_anything_runs(tmp_path, fake_env, change):
    stack = make_stack(tmp_path)
    order = stack.order(**change)
    if change == {"extra": 1}:
        order["extra"] = 1
    assert code_of(stack.router.run_cli(order)) == (400, "ERR_VALIDATION")
    assert not (tmp_path / "out").exists() and read_calls(fake_env.calls) == []


def test_a_missing_key_and_a_non_object_order_are_400(tmp_path):
    stack = make_stack(tmp_path)
    order = stack.order()
    del order["label"]
    assert code_of(stack.router.run_cli(order)) == (400, "ERR_VALIDATION")
    assert code_of(stack.router.run_cli([])) == (400, "ERR_VALIDATION")


def test_a_missing_parent_of_the_data_root_or_out_dir_is_400(tmp_path):
    stack = make_stack(tmp_path)
    for key in ("engine_data_root", "out_dir"):
        order = stack.order(**{key: str(tmp_path / "no" / "such" / "dir")})
        assert code_of(stack.router.run_cli(order)) == (400, "ERR_VALIDATION")


def test_the_longest_label_that_keeps_the_run_id_within_64_chars_is_accepted_and_one_more_is_not(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    longest = "a" * stack.config.max_label_chars()
    label, body = stack.router.run_cli(stack.order(label=longest))
    assert label == 200 and len(body["run_id"]) == 64
    assert code_of(stack.router.run_cli(stack.order(label=longest + "a"))) == (400, "ERR_VALIDATION")


# ------------------------------------------------------------------ 404
def test_a_missing_sentences_file_is_404(tmp_path, fake_env):
    stack = make_stack(tmp_path, write=False)
    assert code_of(stack.router.run_cli(stack.order())) == (404, "ERR_NOT_FOUND")
    assert read_calls(fake_env.calls) == []


def test_a_missing_pack_archive_is_404_and_nothing_is_imported(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    label, body = stack.router.run_cli(stack.order(pack_archives=[str(tmp_path / "missing-1.0.0.zip")]))
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND") and body["details"] == "missing-1.0.0.zip"
    assert read_calls(fake_env.calls) == [] and not (tmp_path / "out").exists()


# ------------------------------------------------------------------ 422
def bad_file(tmp_path, lines: list[str]):
    stack = make_stack(tmp_path, write=False)
    write_sentences(tmp_path / "sentences.jsonl", raw_lines=lines)
    return stack


def good(**over) -> str:
    row = sentence_row("s-001", "vi", "synthetic text", None, None)
    row.update(over)
    return json.dumps(row)


@pytest.mark.parametrize("lines", [
    ["not json"], ["[1, 2]"], [json.dumps({"sentence_id": "s-001"})],
    [good(sentence_id="Bad Id")], [good(sentence_id=5)], [good(), good()], [good(language="vie")], [good(language=None)],
    [good(text="")], [good(text="   ")], [good(text=5)],
    [good(reference_translation="")], [good(reference_translation=7, translation_target_lang="en")],
    [good(reference_translation="ref", translation_target_lang=None)], [good(translation_target_lang="en")],
    [good(reference_translation="ref", translation_target_lang="english")],
    [good(extra=1)],
])
def test_a_bad_sentence_line_is_422(tmp_path, fake_env, lines):
    stack = bad_file(tmp_path, lines)
    assert code_of(stack.router.run_cli(stack.order())) == (422, "ERR_DATASET_INVALID")
    assert read_calls(fake_env.calls) == [] and not (tmp_path / "out").exists()


def test_a_file_that_is_not_utf8_is_422(tmp_path):
    stack = make_stack(tmp_path, write=False)
    (tmp_path / "sentences.jsonl").write_bytes(b"\xff\xfe\x00bad")
    assert code_of(stack.router.run_cli(stack.order())) == (422, "ERR_DATASET_INVALID")


def test_a_file_with_no_sentence_in_the_source_language_is_422(tmp_path):
    stack = make_stack(tmp_path)
    only_english = [r for r in ROWS if r[1] == "en"]
    write_sentences(tmp_path / "sentences.jsonl", only_english)
    assert code_of(stack.router.run_cli(stack.order())) == (422, "ERR_DATASET_INVALID")
    assert code_of(stack.router.run_cli(stack.order(direction={"source_lang": "fr", "target_lang": "en"}))) \
        == (422, "ERR_DATASET_INVALID")


def test_an_empty_file_is_422(tmp_path):
    stack = bad_file(tmp_path, [""])
    assert code_of(stack.router.run_cli(stack.order())) == (422, "ERR_DATASET_INVALID")


def test_a_selected_sentence_whose_reference_is_for_another_target_language_is_422(tmp_path):
    stack = bad_file(tmp_path, [good(reference_translation="ref", translation_target_lang="fr")])
    label, body = stack.router.run_cli(stack.order())
    assert (label, body["code"]) == (422, "ERR_DATASET_INVALID") and "s-001" in body["details"]


def test_a_sentence_of_another_language_is_not_checked_against_the_target(tmp_path, fake_env):
    """Chỉ câu được chọn bị kiểm đích; câu en có đích vi (đúng cho chiều en→vi) không làm hỏng chiều vi→en."""
    stack = make_stack(tmp_path)
    assert stack.router.run_cli(stack.order())[0] == 200


def test_blank_lines_in_the_file_are_skipped(tmp_path, fake_env):
    stack = bad_file(tmp_path, [good(), "", "   ", good(sentence_id="s-002")])
    label, body = stack.router.run_cli(stack.order())
    assert label == 200 and body["sentence_ids"] == ["s-001", "s-002"]
