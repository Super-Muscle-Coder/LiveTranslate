"""P1: kiểm pack_build_order. Mọi lệnh sai trả nhãn 400 ERR_VALIDATION và không tạo gì trong output_dir."""
from __future__ import annotations

import pytest
from bp_support import FakeConverter, asr_order, make_stack, mt_order, vad_order

ORDER_KEYS = [
    "source_dir", "output_dir", "pack_id", "version", "kind", "languages", "directions", "engine_type",
    "commit_mode", "needs_punctuation", "min_tier", "recommended_threads", "min_engine_version", "license",
    "glossary_source_file", "convert_from", "quantization",
]


def build(order):
    _, router, _ = make_stack()
    return router.build_cli(order)


def assert_rejected(tmp_path, order):
    label, body = build(order)
    assert label == 400, body
    assert body["code"] == "ERR_VALIDATION"
    assert not (tmp_path / "out").exists() or not any((tmp_path / "out").iterdir())


def test_valid_vad_order_builds(tmp_path):
    label, body = build(vad_order(tmp_path))
    assert label == 200, body


def test_order_has_exactly_the_seventeen_contract_keys(tmp_path):
    assert list(vad_order(tmp_path)) == ORDER_KEYS


@pytest.mark.parametrize("key", ORDER_KEYS)
def test_missing_key_is_rejected(tmp_path, key):
    order = vad_order(tmp_path)
    del order[key]
    assert_rejected(tmp_path, order)


def test_extra_key_is_rejected(tmp_path):
    order = vad_order(tmp_path)
    order["extra"] = 1
    assert_rejected(tmp_path, order)


def test_order_that_is_not_an_object_is_rejected():
    assert build(["x"])[0] == 400
    assert build(None)[0] == 400


@pytest.mark.parametrize("key,value", [
    ("source_dir", 3), ("source_dir", ""), ("output_dir", None), ("pack_id", 5), ("version", None),
    ("kind", "tts"), ("languages", "vi"), ("languages", ["vie"]), ("languages", ["VI"]), ("directions", {}),
    ("engine_type", "whisper"), ("commit_mode", "streaming_x"), ("needs_punctuation", "no"),
    ("needs_punctuation", 0), ("min_tier", "high"), ("recommended_threads", 0), ("recommended_threads", True),
    ("recommended_threads", 1.5), ("min_engine_version", "v1"), ("min_engine_version", ""),
    ("glossary_source_file", 7), ("convert_from", "hf"), ("quantization", "int4"),
])
def test_wrong_value_or_type_is_rejected(tmp_path, key, value):
    order = vad_order(tmp_path)
    order[key] = value
    assert_rejected(tmp_path, order)


@pytest.mark.parametrize(
    "pack_id", ["Upper", ".hidden", "ends.", "has space", "a/b", "", "x" * 65, "con", "NUL", "com1.x"])
def test_bad_pack_id_is_rejected(tmp_path, pack_id):
    assert_rejected(tmp_path, vad_order(tmp_path, pack_id=pack_id))


@pytest.mark.parametrize("version", ["", ".1", "-1", "1 0", "1/0", "v" * 65])
def test_bad_version_is_rejected(tmp_path, version):
    assert_rejected(tmp_path, vad_order(tmp_path, version=version))


@pytest.mark.parametrize("key", ["name", "attribution_text", "license_text_file", "upstream_url", "upstream_revision"])
def test_license_missing_key_or_wrong_type_is_rejected(tmp_path, key):
    order = vad_order(tmp_path)
    del order["license"][key]
    assert_rejected(tmp_path, order)
    order = vad_order(tmp_path)
    order["license"][key] = 5
    assert_rejected(tmp_path, order)


def test_license_extra_key_is_rejected(tmp_path):
    order = vad_order(tmp_path)
    order["license"]["spdx"] = "MIT"
    assert_rejected(tmp_path, order)


@pytest.mark.parametrize("key", ["attribution_text", "license_text_file"])
def test_empty_attribution_or_license_file_is_rejected(tmp_path, key):
    order = vad_order(tmp_path)
    order["license"][key] = ""
    assert_rejected(tmp_path, order)


def test_direction_with_extra_key_or_bad_language_is_rejected(tmp_path):
    order = mt_order(tmp_path)
    order["directions"][0]["extra"] = 1
    assert_rejected(tmp_path, order)
    order = mt_order(tmp_path)
    order["directions"][0]["source_lang"] = "english"
    assert_rejected(tmp_path, order)


# ---- luật theo kind (D7 của plan E-002)
def test_vad_with_languages_directions_or_commit_mode_is_rejected(tmp_path):
    assert_rejected(tmp_path, vad_order(tmp_path, languages=["vi"]))
    assert_rejected(tmp_path, vad_order(tmp_path, directions=[{"source_lang": "en", "target_lang": "vi"}]))
    assert_rejected(tmp_path, vad_order(tmp_path, commit_mode="streaming"))


def test_asr_rules(tmp_path):
    assert_rejected(tmp_path, asr_order(tmp_path, languages=[]))
    assert_rejected(tmp_path, asr_order(tmp_path, commit_mode=None))
    assert_rejected(tmp_path, asr_order(tmp_path, directions=[{"source_lang": "en", "target_lang": "vi"}]))


def test_mt_rules(tmp_path):
    assert_rejected(tmp_path, mt_order(tmp_path, directions=[]))
    assert_rejected(tmp_path, mt_order(tmp_path, commit_mode="streaming"))


def test_mt_languages_must_equal_the_languages_in_directions(tmp_path):
    assert_rejected(tmp_path, mt_order(tmp_path, languages=["en"]))
    assert_rejected(tmp_path, mt_order(tmp_path, languages=["en", "vi", "fr"]))
    assert_rejected(tmp_path, mt_order(tmp_path, languages=[]))


def test_direction_with_equal_languages_is_rejected(tmp_path):
    order = mt_order(tmp_path, languages=["en"], directions=[{"source_lang": "en", "target_lang": "en"}])
    assert_rejected(tmp_path, order)


def test_engine_type_must_match_kind(tmp_path):
    assert_rejected(tmp_path, vad_order(tmp_path, engine_type="ct2_seq2seq"))
    assert_rejected(tmp_path, asr_order(tmp_path, engine_type="silero_vad"))
    assert_rejected(tmp_path, mt_order(tmp_path, engine_type="sherpa_streaming"))


def test_convert_from_hf_needs_the_ct2_engine_type(tmp_path):
    assert_rejected(tmp_path, asr_order(tmp_path, convert_from="ctranslate2_from_hf"))
    assert_rejected(tmp_path, vad_order(tmp_path, convert_from="ctranslate2_from_hf"))


def test_glossary_only_for_translation_packs(tmp_path):
    order = vad_order(tmp_path)
    order["glossary_source_file"] = order["license"]["license_text_file"]
    assert_rejected(tmp_path, order)


def test_rejected_order_never_reaches_the_converter(tmp_path):
    converter = FakeConverter()
    _, router, _ = make_stack(converter=converter)
    order = mt_order(tmp_path, languages=["en"])
    assert router.build_cli(order)[0] == 400
    assert converter.calls == []
