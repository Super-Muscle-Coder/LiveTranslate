"""Tests of scripts/baseline/nllb_baseline.py. No model needed: a fake translator stands in for NLLB."""
import ast
import datetime
import json
import sys
import tomllib
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import nllb_baseline as nb  # noqa: E402

ROOT = HERE.parents[2]
NOW = datetime.datetime(2026, 11, 10, 12, 0, 0)


class FakeTranslator:
    def __init__(self):
        self.calls = []

    def translate(self, text, source, target):
        self.calls.append((text, source, target))
        return "T:" + text


def row(sid, lang, text, ref=None, target=None):
    return {"sentence_id": sid, "language": lang, "text": text, "reference_translation": ref,
            "translation_target_lang": target}


ROWS = [
    row("a-1", "vi", "xin chào", "hello", "en"),
    row("b-1", "en", "good morning", "chào buổi sáng", "vi"),
    row("a-2", "vi", "tạm biệt", None, None),
    row("a-3", "vi", "cảm ơn", "thanks", "en"),
    row("b-2", "en", "thank you", None, None),
]


@pytest.fixture
def sentences_file(tmp_path):
    path = tmp_path / "eval_sentences.jsonl"
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in ROWS) + "\n", encoding="utf-8")
    return path


def do_run(tmp_path, sentences_file, rows=ROWS, source="vi", target="en", label="nllb-test", translator=None):
    translator = translator or FakeTranslator()
    manifest = nb.run(translator, rows, source=source, target=target, label=label, sentences_path=str(sentences_file),
                      out_dir=str(tmp_path / "out"), engine_version="nllb-test@abcd1234", load_ms=5,
                      environment={"cpu": "fake"}, now=NOW)
    return manifest, translator


def read_result(manifest):
    return json.loads(Path(manifest["result_path"]).read_text(encoding="utf-8"))


def test_only_source_language_sentences_are_translated_in_file_order(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file)
    assert manifest["sentence_ids"] == ["a-1", "a-2", "a-3"]
    assert [i["source"] for i in read_result(manifest)["items"]] == ["xin chào", "tạm biệt", "cảm ơn"]


def test_other_direction_selects_the_other_language(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file, source="en", target="vi")
    assert manifest["sentence_ids"] == ["b-1", "b-2"]


def test_a_reference_for_another_target_language_is_rejected(tmp_path, sentences_file):
    with pytest.raises(nb.BaselineError):
        do_run(tmp_path, sentences_file, source="vi", target="fr")
    assert not (tmp_path / "out").exists()


def test_no_sentence_in_the_source_language_is_rejected(tmp_path, sentences_file):
    with pytest.raises(nb.BaselineError):
        do_run(tmp_path, sentences_file, rows=[r for r in ROWS if r["language"] == "en"])


def test_the_sentences_file_is_copied_and_the_manifest_points_at_the_copy(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file)
    copy = Path(manifest["sentences_path"])
    assert copy.parent == Path(manifest["result_path"]).parent
    assert copy.read_bytes() == sentences_file.read_bytes()


def test_manifest_has_exactly_the_ten_keys_in_order_with_absolute_paths(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file)
    on_disk = json.loads((Path(manifest["result_path"]).parent / "text_eval_manifest.json").read_text(encoding="utf-8"))
    assert list(on_disk) == ["run_id", "label", "direction", "sentences_path", "sentence_ids", "result_path",
                             "engine_version", "pack_ids", "load_ms", "started_wall_ms"]
    assert on_disk == manifest
    assert Path(on_disk["sentences_path"]).is_absolute() and Path(on_disk["result_path"]).is_absolute()
    assert on_disk["direction"] == {"source_lang": "vi", "target_lang": "en"}
    assert on_disk["run_id"] == "nllb-test-r0-20261110T120000"
    assert on_disk["pack_ids"] == ["nllb-200-distilled-600m"]
    assert isinstance(on_disk["started_wall_ms"], int) and isinstance(on_disk["load_ms"], int)


def test_result_items_have_consecutive_index_and_integer_non_negative_ms(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file)
    result = read_result(manifest)
    assert list(result) == ["items", "engine_version", "pack_ids", "load_ms"]
    assert [i["index"] for i in result["items"]] == [0, 1, 2]
    for item in result["items"]:
        assert list(item) == ["index", "source", "translation", "translate_ms"]
        assert type(item["translate_ms"]) is int and item["translate_ms"] >= 0
    assert [i["translation"] for i in result["items"]] == ["T:xin chào", "T:tạm biệt", "T:cảm ơn"]


def test_the_warm_up_sentence_is_translated_first_and_never_recorded(tmp_path, sentences_file):
    manifest, translator = do_run(tmp_path, sentences_file)
    warmup = nb.CFG["warmup_text"]
    assert translator.calls[0][0] == warmup
    assert len(translator.calls) == 4
    items = read_result(manifest)["items"]
    assert len(items) == 3 and warmup not in [i["source"] for i in items]
    env = json.loads((Path(manifest["result_path"]).parent / "environment.json").read_text(encoding="utf-8"))
    assert env["warmup_sentence_translated_before_timing"] is True


@pytest.mark.parametrize("label", ["Bad Label", "", "x" * 46, "UPPER", "a b"])
def test_a_bad_label_is_rejected_before_anything_is_written(tmp_path, sentences_file, label):
    with pytest.raises(nb.BaselineError):
        do_run(tmp_path, sentences_file, label=label)
    assert not (tmp_path / "out").exists()


def test_a_run_directory_is_never_overwritten(tmp_path, sentences_file):
    do_run(tmp_path, sentences_file)
    with pytest.raises(FileExistsError):
        do_run(tmp_path, sentences_file)


def test_malformed_sentence_lines_are_rejected(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps({"sentence_id": "x"}) + "\n", encoding="utf-8")
    with pytest.raises(nb.BaselineError):
        nb.load_sentences(str(path))


def test_key_sets_match_the_ones_bench_text_eval_reads():
    """The bench side is the source of truth: compare with its entities.py and configs.toml, read as text."""
    base = ROOT / "bench" / "workflows" / "run_text_eval"
    tree = ast.parse((base / "entities.py").read_text(encoding="utf-8"))
    bench_manifest = next(ast.literal_eval(n.value) for n in tree.body
                          if isinstance(n, ast.Assign) and n.targets[0].id == "MANIFEST_KEYS")
    cfg = tomllib.loads((base / "configs.toml").read_text(encoding="utf-8"))
    assert tuple(nb.KEYS["manifest"]) == bench_manifest
    assert nb.KEYS["sentence"] == cfg["sentence_keys"]
    assert nb.KEYS["result"] == cfg["result_keys"]
    assert nb.KEYS["item"] == cfg["item_keys"]
    assert [nb.FILES[k] for k in ("sentences_copy", "result", "manifest", "environment")] == [
        cfg["sentences_copy_name"], cfg["result_name"], cfg["manifest_name"], cfg["environment_name"]]
