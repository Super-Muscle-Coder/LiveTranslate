"""B-009: `read_text_eval_manifest` (in_process, hợp đồng 2.2.0) và ca chọn câu theo ngôn ngữ (ghi chú F3 của audit 37)."""
from __future__ import annotations

import json

import pytest
from te_support import make_stack, read_calls, sentence_row, write_sentences

LABEL_OK, LABEL_NOT_FOUND = 200, 404


def run_once(tmp_path, **over):
    stack = make_stack(tmp_path)
    label, body = stack.router.run_cli(stack.order(**over))
    assert label == 200, body
    return stack, body, tmp_path / "out" / body["run_id"]


# ---------------------------------------------------------------- read_manifest
def test_read_manifest_returns_the_manifest_written_by_run_cli(tmp_path, fake_env):
    stack, body, run_dir = run_once(tmp_path)
    label, read = stack.router.read_manifest({"run_dir": str(run_dir)})
    assert label == LABEL_OK and read == body
    assert list(read) == list(body)


def test_read_manifest_without_a_manifest_file_is_404_with_no_400_branch(tmp_path, fake_env):
    stack = make_stack(tmp_path)
    (tmp_path / "empty").mkdir()
    label, body = stack.router.read_manifest({"run_dir": str(tmp_path / "empty")})
    assert (label, body["code"], body["details"]) == (LABEL_NOT_FOUND, "ERR_NOT_FOUND", "text_eval_manifest.json")
    label, _ = stack.router.read_manifest({"run_dir": str(tmp_path / "does-not-exist")})
    assert label == LABEL_NOT_FOUND


@pytest.mark.parametrize("query", [None, [], "x", {}, {"run_dir": ""}, {"run_dir": 3}, {"run_dir": "E:\\x", "extra": 1}])
def test_read_manifest_with_a_wrong_query_is_a_value_error(tmp_path, query):
    stack = make_stack(tmp_path)
    with pytest.raises(ValueError):
        stack.router.read_manifest(query)


@pytest.mark.parametrize("mutate", [
    lambda m: m.pop("load_ms"), lambda m: m.update(extra=1), lambda m: m.update(direction={"source_lang": "vi"}),
    lambda m: m.update(direction="vi-en"), lambda m: m.update(sentence_ids="s-001"), lambda m: m.update(sentence_ids=[1]),
    lambda m: m.update(load_ms=True), lambda m: m.update(started_wall_ms="1"), lambda m: m.update(run_id=None),
    lambda m: m.update(pack_ids=[3]),
])
def test_read_manifest_with_a_wrongly_shaped_manifest_is_a_value_error(tmp_path, fake_env, mutate):
    stack, _, run_dir = run_once(tmp_path)
    path = run_dir / "text_eval_manifest.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    mutate(data)
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError):
        stack.router.read_manifest({"run_dir": str(run_dir)})


def test_read_manifest_with_a_file_that_is_not_json_is_a_value_error(tmp_path, fake_env):
    stack, _, run_dir = run_once(tmp_path)
    (run_dir / "text_eval_manifest.json").write_text("{nope", encoding="utf-8")
    with pytest.raises(ValueError):
        stack.router.read_manifest({"run_dir": str(run_dir)})


def test_read_manifest_does_not_run_the_engine_or_touch_the_directory(tmp_path, fake_env):
    stack, _, run_dir = run_once(tmp_path)
    calls_before = len(read_calls(fake_env.calls))
    before = {p.name: p.read_bytes() for p in run_dir.iterdir()}
    stack.router.read_manifest({"run_dir": str(run_dir)})
    assert len(read_calls(fake_env.calls)) == calls_before
    assert {p.name: p.read_bytes() for p in run_dir.iterdir()} == before


# ---------------------------------------------------------------- chọn câu theo ngôn ngữ (F3)
INTERLEAVED = [
    ("a-1", "en", "english one", None, None),
    ("a-2", "vi", "vi mot", None, None),
    ("a-3", "fr", "francais trois", None, None),
    ("a-4", "vi", "vi bon", None, None),
    ("a-5", "en", "english five", None, None),
    ("a-6", "vi", "vi sau", None, None),
]


@pytest.mark.parametrize("source,target,expected", [
    ("vi", "en", ["a-2", "a-4", "a-6"]), ("en", "vi", ["a-1", "a-5"]), ("fr", "en", ["a-3"]),
])
def test_sentences_of_the_source_language_are_chosen_in_file_order_with_no_reference_in_the_file(
        tmp_path, fake_env, source, target, expected):
    """Không câu nào có tham chiếu nên kiểm `translation_target_lang` không bao giờ chạy: chỉ ngôn ngữ nguồn quyết định."""
    stack = make_stack(tmp_path, write=False)
    write_sentences(tmp_path / "sentences.jsonl", INTERLEAVED)
    label, body = stack.router.run_cli(stack.order(direction={"source_lang": source, "target_lang": target}))
    assert label == 200 and body["sentence_ids"] == expected
    texts = {r[0]: r[2] for r in INTERLEAVED}
    sent = next(c["order"] for c in read_calls(fake_env.calls) if c["order"] and "sentences" in c["order"])
    assert sent["sentences"] == [texts[i] for i in expected]


def test_the_choice_does_not_depend_on_the_target_of_sentences_in_other_languages(tmp_path, fake_env):
    rows = [
        ("b-1", "en", "english one", "ref vi", "vi"),
        ("b-2", "vi", "vi hai", "ref en", "en"),
        ("b-3", "en", "english three", "ref fr", "fr"),          # đích lạ nhưng khác ngôn ngữ nguồn: không bị kiểm
        ("b-4", "vi", "vi bon", None, None),
    ]
    stack = make_stack(tmp_path, write=False)
    write_sentences(tmp_path / "sentences.jsonl", rows)
    label, body = stack.router.run_cli(stack.order())
    assert label == 200 and body["sentence_ids"] == ["b-2", "b-4"]


def test_the_same_language_sentence_with_a_wrong_target_is_still_refused(tmp_path, fake_env):
    rows = [sentence_row("b-1", "vi", "vi mot", "ref", "fr"), sentence_row("b-2", "vi", "vi hai", None, None)]
    stack = make_stack(tmp_path, write=False)
    write_sentences(tmp_path / "sentences.jsonl", raw_lines=[json.dumps(r) for r in rows])
    label, body = stack.router.run_cli(stack.order())
    assert label == 422 and body["details"].endswith("b-1")
