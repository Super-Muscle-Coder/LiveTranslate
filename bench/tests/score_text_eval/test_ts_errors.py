"""Mọi nhánh lỗi 400 / 404 / 422 của score_text_eval (hợp đồng 2.2.0), trên lần chạy tổng hợp."""
from __future__ import annotations

import json

import pytest
from ts_support import FakeComet, make_run, make_stack, meta_line, sentence_line, write_meta, SENTENCES, DEFAULT_META

LABEL_VALIDATION, LABEL_NOT_FOUND, LABEL_INVALID = 400, 404, 422


def call(stack, order):
    return stack.router.score_cli(order)


def expect(result, label, code, details=None):
    got, body = result
    assert got == label, body
    assert body["code"] == code and set(body) == {"code", "message", "details"}
    if details is not None:
        assert body["details"] == details or str(body["details"]).startswith(details), body
    return body


# ---------------------------------------------------------------- 400
def test_an_order_that_is_not_an_object_is_400(tmp_path):
    stack = make_stack(tmp_path)
    for bad in (None, [], "x", 3):
        expect(call(stack, bad), LABEL_VALIDATION, "ERR_VALIDATION")


@pytest.mark.parametrize("change", ["missing_meta", "missing_run", "extra"])
def test_wrong_keys_are_400_and_nothing_is_read(tmp_path, change):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    order = stack.order(run)
    if change == "missing_meta":
        del order["meta_path"]
    elif change == "missing_run":
        del order["run_dir"]
    else:
        order["extra"] = "x"
    expect(call(stack, order), LABEL_VALIDATION, "ERR_VALIDATION")
    assert not (run / "text_score.json").exists() and stack.comet.batches == []


@pytest.mark.parametrize("key", ["run_dir", "meta_path"])
@pytest.mark.parametrize("value", ["relative/path", "", 5, None, ["E:\\x"]])
def test_a_path_that_is_not_an_absolute_string_is_400(tmp_path, key, value):
    stack = make_stack(tmp_path)
    order = stack.order(make_run(tmp_path))
    order[key] = value
    expect(call(stack, order), LABEL_VALIDATION, "ERR_VALIDATION", key)


# ---------------------------------------------------------------- 404
def test_a_run_dir_without_a_manifest_is_404(tmp_path):
    stack = make_stack(tmp_path)
    empty = tmp_path / "empty"
    empty.mkdir()
    expect(call(stack, stack.order(empty)), LABEL_NOT_FOUND, "ERR_NOT_FOUND", "text_eval_manifest")
    expect(call(stack, stack.order(tmp_path / "no-such-dir")), LABEL_NOT_FOUND, "ERR_NOT_FOUND")


def test_a_missing_meta_file_is_404_before_any_scoring(tmp_path):
    stack = make_stack(tmp_path, write_meta_file=False)
    run = make_run(tmp_path)
    expect(call(stack, stack.order(run, tmp_path / "absent.jsonl")), LABEL_NOT_FOUND, "ERR_NOT_FOUND", "meta_path")
    assert not (run / "text_score.json").exists() and stack.comet.batches == []


def test_a_meta_path_that_is_a_directory_is_404(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    expect(call(stack, stack.order(run, tmp_path)), LABEL_NOT_FOUND, "ERR_NOT_FOUND", "meta_path")


def test_a_missing_comet_model_directory_is_404_only_when_a_sentence_needs_comet(tmp_path):
    stack = make_stack(tmp_path, comet=FakeComet(missing=True))
    run = make_run(tmp_path)
    expect(call(stack, stack.order(run)), LABEL_NOT_FOUND, "ERR_NOT_FOUND", "comet_model_dir")
    assert not (run / "text_score.json").exists()
    no_reference = make_run(tmp_path, sentences=[("v-1", "vi", "a", None, None)], translations=["x"], translate_ms=[5],
                            name="run-2")
    write_meta(tmp_path / "meta2.jsonl", {"v-1": (False, [])})
    label, _ = call(stack, stack.order(no_reference, tmp_path / "meta2.jsonl"))
    assert label == 200


# ---------------------------------------------------------------- 422: manifest
def test_a_manifest_that_is_not_json_is_422(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    (run / "text_eval_manifest.json").write_text("{not json", encoding="utf-8")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_MANIFEST_SHAPE")


@pytest.mark.parametrize("extra", [{"sentence_ids": "t1-1"}, {"direction": None}, {"run_id": 5}, {"result_path": None}])
def test_a_manifest_with_wrong_types_is_422(tmp_path, extra):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path, manifest_extra=extra)
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_MANIFEST_SHAPE")


# ---------------------------------------------------------------- 422: tệp câu
def test_a_missing_sentences_copy_is_422(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    (run / "sentences.jsonl").unlink()
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_SENTENCES_UNREADABLE")


def test_a_sentences_file_that_is_not_utf8_is_422(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    (run / "sentences.jsonl").write_bytes(b"\xff\xfe\x00bad")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_SENTENCES_UNREADABLE")


@pytest.mark.parametrize("bad_line", [
    "not json", "[]", json.dumps({"sentence_id": "t1-9"}),
    json.dumps({"sentence_id": "t1-9", "language": "vi", "text": "x", "reference_translation": None,
                "translation_target_lang": None, "extra": 1}),
    json.dumps({"sentence_id": 9, "language": "vi", "text": "x", "reference_translation": None,
                "translation_target_lang": None}),
    json.dumps({"sentence_id": "t1-9", "language": "vi", "text": 5, "reference_translation": None,
                "translation_target_lang": None}),
    json.dumps({"sentence_id": "t1-9", "language": "vi", "text": "x", "reference_translation": 7,
                "translation_target_lang": None}),
])
def test_a_bad_sentence_line_is_422_with_its_line_number_even_when_it_is_not_in_the_run(tmp_path, bad_line):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    with open(run / "sentences.jsonl", "a", encoding="utf-8") as handle:
        handle.write(bad_line + "\n")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_SENTENCE_SHAPE line 6")


def test_a_duplicate_sentence_id_in_the_sentences_file_is_422(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    with open(run / "sentences.jsonl", "a", encoding="utf-8") as handle:
        handle.write(sentence_line(SENTENCES[0]) + "\n")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_SENTENCE_SHAPE line 6")


def test_a_manifest_sentence_missing_from_the_sentences_file_is_422(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path, sentence_ids=["t1-1", "t1-3", "t1-4", "no-such"])
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_SENTENCE_MISSING no-such")


# ---------------------------------------------------------------- 422: kết quả
def test_a_missing_result_file_is_422(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    (run / "text_translation_result.json").unlink()
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_RESULT_UNREADABLE")


def test_a_result_file_that_is_not_json_is_422(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    (run / "text_translation_result.json").write_text("nope", encoding="utf-8")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_RESULT_UNREADABLE")


@pytest.mark.parametrize("mutate", [
    lambda d: d.pop("load_ms"), lambda d: d.update(extra=1), lambda d: d.update(items="x"), lambda d: d.update(items={}),
])
def test_a_result_with_wrong_top_level_shape_is_422(tmp_path, mutate):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    path = run / "text_translation_result.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data), encoding="utf-8")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_RESULT_SHAPE")


@pytest.mark.parametrize("drop", [1, -1])
def test_a_result_with_the_wrong_number_of_items_is_422(tmp_path, drop):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    path = run / "text_translation_result.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"] = data["items"][:-1] if drop == 1 else data["items"] + [dict(data["items"][0], index=4)]
    path.write_text(json.dumps(data), encoding="utf-8")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_RESULT_COUNT")


@pytest.mark.parametrize("mutate", [
    lambda i: i.update(index=1), lambda i: i.update(index=True), lambda i: i.update(translation=3),
    lambda i: i.update(translate_ms=1.5), lambda i: i.update(translate_ms="9"), lambda i: i.update(source=None),
    lambda i: i.pop("source"), lambda i: i.update(extra=1),
])
def test_a_result_item_with_a_wrong_value_is_422_naming_its_position(tmp_path, mutate):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path)
    path = run / "text_translation_result.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data["items"][0])
    path.write_text(json.dumps(data), encoding="utf-8")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_RESULT_SHAPE item 0")


# ---------------------------------------------------------------- 422: meta
def meta_stack(tmp_path, lines):
    stack = make_stack(tmp_path, write_meta_file=False)
    (tmp_path / "meta.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return stack, make_run(tmp_path)


def good_lines(skip=()):
    return [meta_line(sid, owner, terms) for sid, (owner, terms) in DEFAULT_META.items() if sid not in skip]


def test_a_meta_file_that_is_not_utf8_is_422(tmp_path):
    stack, run = meta_stack(tmp_path, good_lines())
    (tmp_path / "meta.jsonl").write_bytes(b"\xff\xfebad")
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_META_UNREADABLE")


@pytest.mark.parametrize("bad_line", [
    "not json", "[]", json.dumps({"sentence_id": "t1-9", "owner_reference": False}),
    json.dumps({"sentence_id": "t1-9", "owner_reference": False, "terms": [], "extra": 1}),
    json.dumps({"sentence_id": 9, "owner_reference": False, "terms": []}),
    json.dumps({"sentence_id": "t1-9", "owner_reference": "yes", "terms": []}),
    json.dumps({"sentence_id": "t1-9", "owner_reference": 1, "terms": []}),
    json.dumps({"sentence_id": "t1-9", "owner_reference": False, "terms": "x"}),
    json.dumps({"sentence_id": "t1-9", "owner_reference": False, "terms": [{"term": "a"}]}),
    json.dumps({"sentence_id": "t1-9", "owner_reference": False,
                "terms": [{"term": "a", "acceptable_translations": "b"}]}),
    json.dumps({"sentence_id": "t1-9", "owner_reference": False,
                "terms": [{"term": "a", "acceptable_translations": [1]}]}),
    json.dumps({"sentence_id": "t1-9", "owner_reference": False,
                "terms": [{"term": "a", "acceptable_translations": ["b"], "extra": 1}]}),
])
def test_a_bad_meta_line_is_422_with_its_line_number_even_for_a_sentence_outside_the_run(tmp_path, bad_line):
    stack, run = meta_stack(tmp_path, good_lines() + [bad_line])
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_META_SHAPE line 6")


def test_a_duplicate_meta_sentence_id_is_422(tmp_path):
    stack, run = meta_stack(tmp_path, good_lines() + [meta_line("t1-2", False)])
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_META_DUPLICATE_ID t1-2")


def test_a_run_sentence_without_a_meta_row_is_422(tmp_path):
    stack, run = meta_stack(tmp_path, good_lines(skip=("t1-3",)))
    expect(call(stack, stack.order(run)), LABEL_INVALID, "ERR_DATASET_INVALID", "E_META_MISSING t1-3")


def test_a_missing_meta_row_of_the_other_direction_is_fine(tmp_path):
    stack, run = meta_stack(tmp_path, good_lines(skip=("t1-2",)))
    label, _ = call(stack, stack.order(run))
    assert label == 200


def test_no_text_score_file_is_left_behind_by_any_422(tmp_path):
    stack, run = meta_stack(tmp_path, good_lines(skip=("t1-3",)))
    call(stack, stack.order(run))
    assert not (run / "text_score.json").exists()
    assert not [p for p in run.iterdir() if p.name.startswith(".tmp-")]


def test_error_details_never_carry_sentence_text_or_full_paths(tmp_path):
    stack = make_stack(tmp_path)
    run = make_run(tmp_path, sentence_ids=["t1-1", "t1-3", "t1-4", "x" * 500])
    _, body = call(stack, stack.order(run))
    assert len(body["details"]) <= stack.config.details_max_chars and "nguon" not in json.dumps(body)
