"""Tests of scripts/core_survey/core_baseline.py. No model needed: fakes stand in for the tokenizer and CT2."""
import datetime
import json
import sys
import tomllib
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import core_baseline as cb  # noqa: E402

NOW = datetime.datetime(2026, 11, 11, 12, 0, 0)


class FakeTranslator:
    def __init__(self):
        self.calls = []

    def translate(self, text, source, target):
        self.calls.append((text, source, target))
        return "T:" + text


class FakeTok:
    """encode -> words (as 'ids'); convert_ids_to_tokens is the identity, so request() output is readable."""

    def encode(self, text):
        return text.split()

    def convert_ids_to_tokens(self, ids):
        return list(ids)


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


def do_run(tmp_path, sentences_file, rows=ROWS, source="vi", target="en", label="madlad3b-b1-t2-vi", translator=None,
           peak=1234, **extra):
    translator = translator or FakeTranslator()
    manifest = cb.run(translator, rows, source=source, target=target, label=label, sentences_path=str(sentences_file),
                      out_dir=str(tmp_path / "out"), engine_version="test@abcd1234", pack_id="test-pack", load_ms=5,
                      environment_fn=lambda: cb.environment_report(2, 1, str(tmp_path), 5, peak_fn=lambda: peak),
                      now=NOW, **extra)
    return manifest, translator


def read_result(manifest):
    return json.loads(Path(manifest["result_path"]).read_text(encoding="utf-8"))


# ---- families
def test_nllb_family_puts_the_language_token_in_the_target_prefix_per_direction():
    fam = cb.family_from_config("nllb")
    tokens, prefix = fam.request(FakeTok(), "xin chào", "vi", "en")
    assert tokens == ["xin", "chào"] and prefix == ["eng_Latn"]
    _, prefix = fam.request(FakeTok(), "hello there", "en", "vi")
    assert prefix == ["vie_Latn"]
    assert fam.hypothesis(["eng_Latn", "hi", "there"]) == ["hi", "there"]  # forced language token dropped


def test_madlad_family_puts_the_direction_token_in_front_of_the_source_and_has_no_target_prefix():
    fam = cb.family_from_config("madlad")
    tokens, prefix = fam.request(FakeTok(), "xin chào", "vi", "en")
    assert tokens == ["<2en>", "xin", "chào"] and prefix is None
    tokens, prefix = fam.request(FakeTok(), "hello there", "en", "vi")
    assert tokens == ["<2vi>", "hello", "there"] and prefix is None
    assert fam.hypothesis(["hi", "there"]) == ["hi", "there"]  # nothing to drop


def test_the_config_tables_name_the_right_tokens():
    cfg = tomllib.loads((HERE.parent / "core_config.toml").read_text(encoding="utf-8"))
    assert cfg["families"]["nllb"]["codes"] == {"vi": "vie_Latn", "en": "eng_Latn"}
    assert cfg["families"]["madlad"]["codes"] == {"vi": "<2vi>", "en": "<2en>"}
    assert cfg["max_decoding_length"] == 256


# ---- sentences
def test_only_source_language_sentences_are_translated_in_file_order(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file)
    assert manifest["sentence_ids"] == ["a-1", "a-2", "a-3"]
    assert [i["source"] for i in read_result(manifest)["items"]] == ["xin chào", "tạm biệt", "cảm ơn"]


def test_other_direction_selects_the_other_language(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file, source="en", target="vi", label="madlad3b-b1-t2-en")
    assert manifest["sentence_ids"] == ["b-1", "b-2"]


def test_a_reference_for_another_target_language_is_rejected(tmp_path, sentences_file):
    with pytest.raises(cb.CoreError):
        do_run(tmp_path, sentences_file, source="vi", target="fr")
    assert not (tmp_path / "out").exists()


# ---- shape
def test_manifest_has_exactly_the_ten_keys_in_order_with_absolute_paths(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file)
    on_disk = json.loads((Path(manifest["result_path"]).parent / "text_eval_manifest.json").read_text(encoding="utf-8"))
    assert list(on_disk) == ["run_id", "label", "direction", "sentences_path", "sentence_ids", "result_path",
                             "engine_version", "pack_ids", "load_ms", "started_wall_ms"]
    assert on_disk == manifest
    assert Path(on_disk["sentences_path"]).is_absolute() and Path(on_disk["result_path"]).is_absolute()
    assert on_disk["run_id"] == "madlad3b-b1-t2-vi-r0-20261111T120000"
    assert on_disk["pack_ids"] == ["test-pack"]


def test_result_items_have_consecutive_index_and_integer_non_negative_ms(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file)
    result = read_result(manifest)
    assert list(result) == ["items", "engine_version", "pack_ids", "load_ms"]
    assert [i["index"] for i in result["items"]] == [0, 1, 2]
    for item in result["items"]:
        assert list(item) == ["index", "source", "translation", "translate_ms"]
        assert type(item["translate_ms"]) is int and item["translate_ms"] >= 0


def test_the_warm_up_sentence_is_translated_first_and_never_recorded(tmp_path, sentences_file):
    manifest, translator = do_run(tmp_path, sentences_file)
    warmup = cb.CFG["warmup_text"]
    assert translator.calls[0][0] == warmup
    assert len(translator.calls) == 4
    items = read_result(manifest)["items"]
    assert len(items) == 3 and warmup not in [i["source"] for i in items]
    env = json.loads((Path(manifest["result_path"]).parent / "environment.json").read_text(encoding="utf-8"))
    assert env["warmup_sentence_translated_before_timing"] is True


@pytest.mark.parametrize("label", ["Bad Label", "", "x" * 46, "UPPER", "a b"])
def test_a_bad_label_is_rejected_before_anything_is_written(tmp_path, sentences_file, label):
    with pytest.raises(cb.CoreError):
        do_run(tmp_path, sentences_file, label=label)
    assert not (tmp_path / "out").exists()


def test_the_plan_example_label_is_valid(tmp_path, sentences_file):
    manifest, _ = do_run(tmp_path, sentences_file, label="madlad3b-b1-t2-vi")
    assert manifest["label"] == "madlad3b-b1-t2-vi"


def test_environment_records_peak_memory_load_time_disk_size_beam_and_threads(tmp_path, sentences_file):
    (tmp_path / "ct2").mkdir()
    (tmp_path / "ct2" / "model.bin").write_bytes(b"x" * 2048)
    env = cb.environment_report(4, 4, str(tmp_path / "ct2"), 777, peak_fn=lambda: 4321)
    assert env["peak_working_set_mb"] == 4321 and type(env["peak_working_set_mb"]) is int
    assert env["model_load_ms"] == 777 and env["beam_size"] == 4 and env["threads"] == 4
    assert env["ct2_dir_bytes"] == 2048
    manifest, _ = do_run(tmp_path, sentences_file, peak=999)
    on_disk = json.loads((Path(manifest["result_path"]).parent / "environment.json").read_text(encoding="utf-8"))
    assert on_disk["peak_working_set_mb"] == 999 and type(on_disk["peak_working_set_mb"]) is int


def test_the_real_peak_working_set_reader_returns_a_positive_integer():
    value = cb.peak_working_set_mb()
    assert type(value) is int and value > 0


# ---- time box and memory limit
class SlowTranslator(FakeTranslator):
    def translate(self, text, source, target):
        super().translate(text, source, target)
        import time
        time.sleep(0.01)
        return "slow"


def test_a_run_projected_over_the_time_box_is_stopped_and_leaves_no_directory(tmp_path, sentences_file):
    rows = [row(f"a-{i}", "vi", f"câu {i}", None, None) for i in range(40)]
    with pytest.raises(cb.TooSlowError):
        do_run(tmp_path, sentences_file, rows=rows, translator=SlowTranslator(), slow_run_minutes=1e-6)
    assert list((tmp_path / "out").iterdir()) == []


def test_a_run_over_the_peak_ram_limit_is_stopped(tmp_path, sentences_file):
    rows = [row(f"a-{i}", "vi", f"câu {i}", None, None) for i in range(12)]
    with pytest.raises(cb.PeakRamError):
        do_run(tmp_path, sentences_file, rows=rows, peak_fn=lambda: 20000, peak_stop_mb=16384)
    assert list((tmp_path / "out").iterdir()) == []


def test_a_run_directory_is_never_overwritten(tmp_path, sentences_file):
    do_run(tmp_path, sentences_file)
    with pytest.raises(FileExistsError):
        do_run(tmp_path, sentences_file)


def test_malformed_sentence_lines_are_rejected(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps({"sentence_id": "x"}) + "\n", encoding="utf-8")
    with pytest.raises(cb.CoreError):
        cb.load_sentences(str(path))
