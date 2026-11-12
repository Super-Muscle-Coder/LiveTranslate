"""Tests of scripts/context_survey/context_runner.py. No model: fakes stand in for SentencePiece and CTranslate2."""
import datetime
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import context_runner as cr  # noqa: E402

NOW = datetime.datetime(2026, 11, 12, 9, 0, 0)
OPTIONS = {"source_prefix_template": "{source_lang}: ",
           "strip_output_prefix_templates": ["{source_lang}: ", "{target_lang}: "]}


def row(sid, lang, text, ref=None, target=None):
    return {"sentence_id": sid, "language": lang, "text": text, "reference_translation": ref,
            "translation_target_lang": target}


ROWS = [
    row("t1-01-1", "vi", "mot", "one", "en"),
    row("t1-01-2", "vi", "hai", "two", "en"),
    row("t1-02-1", "en", "english one", "mot", "vi"),
    row("t1-01-3", "vi", "ba", "three", "en"),
    row("t2-01-1", "vi", "bon", "four", "en"),
    row("t2-01-2", "vi", "nam", "five", "en"),
]


class FakeSp:
    def encode(self, text, out_type=str):
        return text.replace(":", " :").split()

    def decode(self, tokens):
        return " ".join(tokens).replace(" :", ":")


class FakeHyp:
    def __init__(self, hyp):
        self.hypotheses = [hyp]


class FakeCt2:
    """Echoes: forced prefix + 'T' + the last source word before </s>. Records every call."""

    def __init__(self):
        self.calls = []

    def translate_batch(self, batch, beam_size, max_decoding_length, target_prefix=None):
        self.calls.append({"tokens": batch[0], "prefix": target_prefix[0] if target_prefix else None,
                           "max_len": max_decoding_length, "beam": beam_size})
        prefix = list(target_prefix[0]) if target_prefix else ["en", ":"]
        last = batch[0][-2]
        return [FakeHyp(prefix + ["T" + last])]


def make_translator(ct2=None):
    ct2 = ct2 or FakeCt2()
    return cr.ContextTranslator(ct2, FakeSp(), FakeSp(), OPTIONS, 1, 256, "</s>", 2), ct2


# ---------------------------------------------------------------- context selection
def test_previous_indices_stay_inside_the_topic():
    selected = [r for r in ROWS if r["language"] == "vi"]  # t1 x3, t2 x2
    assert cr.previous_indices(selected, 1) == [[], [0], [1], [], [3]]
    assert cr.previous_indices(selected, 2) == [[], [0], [0, 1], [], [3]]
    assert cr.previous_indices(selected, 0) == [[]] * 5


def test_first_sentence_of_each_topic_has_no_context():
    selected = [r for r in ROWS if r["language"] == "vi"]
    for count in (1, 2):
        ctx = cr.previous_indices(selected, count)
        assert ctx[0] == [] and ctx[3] == []


def test_topic_of_requires_prefix():
    assert cr.topic_of("t12-03-4") == "t12"
    with pytest.raises(cr.RunnerError):
        cr.topic_of("x1-01-1")


# ---------------------------------------------------------------- request building
def test_x0_request_has_language_prefix_and_no_forced_prefix():
    tokens, prefix = cr.build_request(FakeSp(), FakeSp(), source="vi", target="en", text="hai", context_sources=[],
                                      context_translations=[], source_prefix_template="{source_lang}: ",
                                      target_prefix_template="{target_lang}: ", end_of_sequence="</s>")
    assert tokens == ["vi", ":", "hai", "</s>"] and prefix is None


def test_x1_request_single_source_prefix_and_target_prefix_of_previous_translation():
    tokens, prefix = cr.build_request(FakeSp(), FakeSp(), source="vi", target="en", text="hai", context_sources=["mot"],
                                      context_translations=["one"], source_prefix_template="{source_lang}: ",
                                      target_prefix_template="{target_lang}: ", end_of_sequence="</s>")
    assert tokens == ["vi", ":", "mot", "hai", "</s>"]  # one language prefix, then prev + cur
    assert prefix == ["en", ":", "one"]  # target language, not the source one


def test_x2_request_orders_oldest_first_on_both_sides():
    tokens, prefix = cr.build_request(FakeSp(), FakeSp(), source="en", target="vi", text="c", context_sources=["a", "b"],
                                      context_translations=["A", "B"], source_prefix_template="{source_lang}: ",
                                      target_prefix_template="{target_lang}: ", end_of_sequence="</s>")
    assert tokens == ["en", ":", "a", "b", "c", "</s>"] and prefix == ["vi", ":", "A", "B"]


def test_mismatched_context_lengths_rejected():
    with pytest.raises(cr.RunnerError):
        cr.build_request(FakeSp(), FakeSp(), source="vi", target="en", text="x", context_sources=["a"],
                         context_translations=[], source_prefix_template="{source_lang}: ",
                         target_prefix_template="{target_lang}: ", end_of_sequence="</s>")


# ---------------------------------------------------------------- forced-prefix stripping
def test_forced_prefix_is_stripped_from_output():
    tr, ct2 = make_translator()
    out = tr.translate("hai", "vi", "en", ["mot"], ["one"])
    assert out == "Thai"  # generated part only: no "en: one"
    assert ct2.calls[0]["prefix"] == ["en", ":", "one"]


def test_x0_output_still_loses_the_engine_prefix():
    tr, _ = make_translator()
    assert tr.translate("hai", "vi", "en") == "Thai"  # "en:" emitted by the model is stripped as the engine does


def test_hypothesis_without_the_forced_prefix_is_an_error():
    with pytest.raises(cr.RunnerError):
        cr.generated_after_prefix(["x", "y", "z"], ["en", ":"])
    assert cr.generated_after_prefix(["en", ":", "a"], ["en", ":"]) == ["a"]
    assert cr.generated_after_prefix(["a"], None) == ["a"]


def test_decoding_budget_for_current_sentence_equals_x0():
    tr, ct2 = make_translator()
    tr.translate("hai", "vi", "en")
    tr.translate("hai", "vi", "en", ["mot"], ["one"])
    assert ct2.calls[0]["max_len"] == 256
    assert ct2.calls[1]["max_len"] == 256 + 3  # forced prefix has 3 tokens
    assert ct2.calls[0]["beam"] == ct2.calls[1]["beam"] == 1


# ---------------------------------------------------------------- run shape
class RecordingTranslator:
    def __init__(self):
        self.calls = []

    def translate(self, text, source, target, context_sources=(), context_translations=()):
        self.calls.append((text, list(context_sources), list(context_translations)))
        return "T:" + text


def do_run(tmp_path, variant, x0, translator=None, label="envit5-x1-b1-t2-vi"):
    sentences = tmp_path / "eval_sentences.jsonl"
    sentences.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in ROWS) + "\n", encoding="utf-8")
    translator = translator or RecordingTranslator()
    manifest = cr.run(translator, ROWS, variant=variant, source="vi", target="en", label=label,
                      sentences_path=str(sentences), out_dir=str(tmp_path), engine_version="mt-envit5-test", pack_id="mt-envit5",
                      load_ms=5, environment_fn=lambda: {"cpu": "x"}, x0_translations=x0, now=NOW)
    return manifest, translator


def test_x1_run_passes_same_topic_context_and_x0_translations(tmp_path):
    x0 = ["X-mot", "X-hai", "X-ba", "X-bon", "X-nam"]
    manifest, tr = do_run(tmp_path, "x1", x0)
    real = tr.calls[2:]  # two warm-up calls first (plain, then with context)
    assert real[0] == ("mot", [], []) and real[1] == ("hai", ["mot"], ["X-mot"])
    assert real[2] == ("ba", ["hai"], ["X-hai"]) and real[3] == ("bon", [], [])  # topic boundary: nothing carried over
    assert real[4] == ("nam", ["bon"], ["X-bon"])


def test_manifest_and_result_shape(tmp_path):
    manifest, _ = do_run(tmp_path, "x0", None, label="envit5-x0-b1-t2-vi")
    assert list(manifest) == ["run_id", "label", "direction", "sentences_path", "sentence_ids", "result_path",
                              "engine_version", "pack_ids", "load_ms", "started_wall_ms"]
    assert manifest["sentence_ids"] == ["t1-01-1", "t1-01-2", "t1-01-3", "t2-01-1", "t2-01-2"]
    result = json.loads(Path(manifest["result_path"]).read_text(encoding="utf-8"))
    assert list(result) == ["items", "engine_version", "pack_ids", "load_ms"]
    assert [list(i) for i in result["items"]] == [["index", "source", "translation", "translate_ms"]] * 5
    assert (Path(manifest["result_path"]).parent / "environment.json").is_file()


def test_x0_has_one_warmup_and_context_variant_two(tmp_path):
    _, tr0 = do_run(tmp_path, "x0", None, label="envit5-x0-b1-t2-vi")
    assert len(tr0.calls) == 1 + 5
    _, tr2 = do_run(tmp_path, "x2", ["a"] * 5, label="envit5-x2-b1-t2-vi")
    assert len(tr2.calls) == 2 + 5


def test_context_variant_without_x0_translations_rejected(tmp_path):
    with pytest.raises(cr.RunnerError):
        do_run(tmp_path, "x1", None)


def test_x0_translations_length_must_match(tmp_path):
    with pytest.raises(cr.RunnerError):
        do_run(tmp_path, "x1", ["only one"])


def test_existing_run_directory_is_never_overwritten(tmp_path):
    do_run(tmp_path, "x0", None, label="envit5-x0-b1-t2-vi")
    with pytest.raises(FileExistsError):
        do_run(tmp_path, "x0", None, label="envit5-x0-b1-t2-vi")


def test_bad_label_rejected(tmp_path):
    with pytest.raises(cr.RunnerError):
        do_run(tmp_path, "x0", None, label="Bad Label")
