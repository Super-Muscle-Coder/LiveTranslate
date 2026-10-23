"""P2-P5: tìm tệp nguồn, chọn biến thể, SentencePiece, ct2_options, giấy phép, thuật ngữ."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

from bp_support import (GLOSSARY, LICENSE_TEXT, FakeConverter, asr_order, make_ct2_source, make_sherpa_source,
                        make_stack, mt_order, sub, vad_order, write_license, zip_manifest, zip_names)


def build(order, **stack):
    _, router, _ = make_stack(**stack)
    return router.build_cli(order)


def member(zip_path: str, root: str, name: str) -> bytes:
    with zipfile.ZipFile(zip_path) as archive:
        return archive.read(f"{root}/{name}")


# ---- P2 đường dẫn
def test_missing_source_dir_is_404_without_full_path(tmp_path):
    order = vad_order(tmp_path)
    order["source_dir"] = str(tmp_path / "secret_location" / "gone")
    label, body = build(order)
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")
    assert "gone" in body["details"] and "secret_location" not in body["details"]


def test_missing_license_file_is_404_without_full_path(tmp_path):
    order = vad_order(tmp_path)
    order["license"]["license_text_file"] = str(tmp_path / "hidden_dir" / "NOPE.txt")
    label, body = build(order)
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")
    assert "NOPE.txt" in body["details"] and "hidden_dir" not in body["details"]


def test_relative_license_path_resolves_against_source_dir(tmp_path):
    order = vad_order(tmp_path)
    (Path(order["source_dir"]) / "LICENSE-up").write_bytes(b"lic")
    order["license"]["license_text_file"] = "LICENSE-up"
    label, body = build(order)
    assert label == 200, body
    assert member(body["zip_path"], "demo-pack-1.0.0", "LICENSE-up") == b"lic"


def test_missing_glossary_file_is_404(tmp_path):
    order = mt_order(tmp_path, glossary_source_file=str(tmp_path / "nope.json"))
    assert build(order)[0] == 404


def test_output_dir_is_created(tmp_path):
    order = vad_order(tmp_path, output_dir=str(tmp_path / "a" / "b" / "out"))
    assert build(order)[0] == 200
    assert (tmp_path / "a" / "b" / "out").is_dir()


def test_work_directory_is_removed_after_success_and_failure(tmp_path):
    out = tmp_path / "out"
    assert build(vad_order(tmp_path))[0] == 200
    assert sorted(p.name for p in out.iterdir()) == ["demo-pack-1.0.0.zip"]
    bad = vad_order(tmp_path, pack_id="other")
    (Path(bad["source_dir"]) / "silero_vad_v5.onnx").unlink()
    assert build(bad)[0] == 400
    assert sorted(p.name for p in out.iterdir()) == ["demo-pack-1.0.0.zip"]


# ---- P3 chọn tệp nguồn
def test_vad_file_is_renamed_to_layout_name_and_junk_is_dropped(tmp_path):
    order = vad_order(tmp_path)
    (Path(order["source_dir"]) / "README.md").write_bytes(b"junk")
    label, body = build(order)
    assert label == 200
    assert sorted(zip_names(body["zip_path"])) == [
        "demo-pack-1.0.0/LICENSE.txt", "demo-pack-1.0.0/manifest.json", "demo-pack-1.0.0/silero_vad.onnx"]


def test_vad_with_two_onnx_candidates_that_are_not_an_int8_pair_is_400(tmp_path):
    order = vad_order(tmp_path)
    (Path(order["source_dir"]) / "second.onnx").write_bytes(b"x")
    label, body = build(order)
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert "silero_vad.onnx" in body["details"]


def test_vad_without_any_onnx_is_400(tmp_path):
    order = vad_order(tmp_path)
    (Path(order["source_dir"]) / "silero_vad_v5.onnx").unlink()
    assert build(order)[0] == 400


def test_asr_int8_picks_int8_where_both_exist_and_the_only_candidate_otherwise(tmp_path):
    label, body = build(asr_order(tmp_path, quantization="int8"))
    assert label == 200, body
    root = "demo-asr-1.0.0"
    assert member(body["zip_path"], root, "encoder.onnx") == b"encoder-int8" * 10
    assert member(body["zip_path"], root, "joiner.onnx") == b"joiner-int8" * 10
    assert member(body["zip_path"], root, "decoder.onnx") == b"decoder-plain" * 10
    assert member(body["zip_path"], root, "tokens.txt") == b"<blk> 0\n"
    names = zip_names(body["zip_path"])
    assert not any("bpe" in n or "README" in n or "test_wavs" in n for n in names)


def test_asr_none_picks_the_plain_variant_where_both_exist(tmp_path):
    label, body = build(asr_order(tmp_path, quantization="none"))
    assert label == 200, body
    root = "demo-asr-1.0.0"
    assert member(body["zip_path"], root, "encoder.onnx") == b"encoder-fp32" * 10
    assert member(body["zip_path"], root, "joiner.onnx") == b"joiner-fp32" * 10
    assert member(body["zip_path"], root, "decoder.onnx") == b"decoder-plain" * 10


def test_asr_single_int8_candidate_is_used_even_when_quantization_is_none(tmp_path):
    source = make_sherpa_source(sub(tmp_path, "one_variant"), both_encoder_variants=False)
    (source / "joiner-e12.onnx").unlink()
    label, body = build(asr_order(tmp_path, quantization="none", source_dir=str(source)))
    assert label == 200, body
    assert member(body["zip_path"], "demo-asr-1.0.0", "encoder.onnx") == b"encoder-int8" * 10


def test_asr_three_candidates_for_a_role_is_400(tmp_path):
    order = asr_order(tmp_path)
    (Path(order["source_dir"]) / "encoder-other.onnx").write_bytes(b"x")
    label, body = build(order)
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert "encoder.onnx" in body["details"]


def test_asr_two_candidates_that_are_not_an_int8_pair_is_400(tmp_path):
    source = make_sherpa_source(sub(tmp_path, "pair"))
    (source / "encoder-e12.int8.onnx").unlink()
    (source / "encoder-e13.onnx").write_bytes(b"x")
    assert build(asr_order(tmp_path, source_dir=str(source)))[0] == 400


def test_asr_missing_role_is_400(tmp_path):
    source = make_sherpa_source(sub(tmp_path, "norole"))
    (source / "decoder-e12.onnx").unlink()
    assert build(asr_order(tmp_path, source_dir=str(source)))[0] == 400


def test_asr_missing_tokens_is_404(tmp_path):
    source = make_sherpa_source(sub(tmp_path, "notokens"), tokens=False)
    label, body = build(asr_order(tmp_path, source_dir=str(source)))
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")
    assert "tokens.txt" in body["details"]


# ---- P4 dịch
def test_mt_conversion_runs_once_with_the_order_values_and_places_ct2_files(tmp_path):
    converter = FakeConverter()
    label, body = build(mt_order(tmp_path), converter=converter)
    assert label == 200, body
    assert converter.calls == [("workflows.build_pack.convert_ct2", "src_mt", "int8", "spiece.model")]
    root = "demo-mt-1.0.0"
    assert sorted(zip_names(body["zip_path"])) == sorted(f"{root}/{n}" for n in [
        "LICENSE.txt", "config.json", "ct2_options.json", "manifest.json", "model.bin", "shared_vocabulary.json",
        "source.spm", "target.spm"])
    assert member(body["zip_path"], root, "source.spm") == b"spm-shared"
    assert member(body["zip_path"], root, "target.spm") == b"spm-shared"


def test_mt_convert_none_uses_source_dir_as_ct2_directory(tmp_path):
    converter = FakeConverter()
    label, body = build(mt_order(tmp_path, convert=False), converter=converter)
    assert label == 200, body
    assert converter.calls == []
    assert member(body["zip_path"], "demo-mt-1.0.0", "model.bin") == b"ct2-model" * 20


def test_mt_pair_of_spm_files_is_used_as_is(tmp_path):
    source = make_ct2_source(sub(tmp_path, "pair"), spm="pair")
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert label == 200, body
    assert member(body["zip_path"], "demo-mt-1.0.0", "source.spm") == b"spm-src"
    assert member(body["zip_path"], "demo-mt-1.0.0", "target.spm") == b"spm-tgt"


def test_mt_half_pair_or_no_spm_is_400(tmp_path):
    half = make_ct2_source(sub(tmp_path, "half"), spm="half")
    none = make_ct2_source(sub(tmp_path, "none"), spm="none")
    assert build(mt_order(tmp_path, convert=False, source_dir=str(half)))[0] == 400
    assert build(mt_order(tmp_path, convert=False, source_dir=str(none)))[0] == 400


def test_mt_pair_together_with_single_spm_uses_the_pair(tmp_path):
    source = make_ct2_source(sub(tmp_path, "both"), spm="pair")
    (source / "spiece.model").write_bytes(b"also")
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert label == 200
    assert member(body["zip_path"], "demo-mt-1.0.0", "source.spm") == b"spm-src"


def test_mt_missing_options_file_is_404(tmp_path):
    source = make_ct2_source(sub(tmp_path, "noopt"), options=None)
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")
    assert "ct2_options.json" in body["details"]


def test_mt_options_file_with_wrong_shape_is_400(tmp_path):
    bad_options = [
        {"source_prefix_template": "x"},
        {"source_prefix_template": "x", "strip_output_prefix_templates": [], "extra": 1},
        {"source_prefix_template": 3, "strip_output_prefix_templates": []},
        {"source_prefix_template": "x", "strip_output_prefix_templates": "y"},
        {"source_prefix_template": "x", "strip_output_prefix_templates": [1]},
        {"source_prefix_template": "{other}: ", "strip_output_prefix_templates": []},
        {"source_prefix_template": "{source_lang", "strip_output_prefix_templates": []},
        ["list"],
    ]
    for i, bad in enumerate(bad_options):
        source = make_ct2_source(sub(tmp_path, f"bad{i}"), options=bad)
        label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
        assert (label, body["code"]) == (400, "ERR_VALIDATION"), bad


def test_mt_options_file_that_is_not_json_is_400(tmp_path):
    source = make_ct2_source(sub(tmp_path, "garbage"))
    (source / "ct2_options.json").write_bytes(b"\xff not json")
    assert build(mt_order(tmp_path, convert=False, source_dir=str(source)))[0] == 400


def test_options_file_is_copied_verbatim(tmp_path):
    source = make_ct2_source(sub(tmp_path, "verbatim"))
    original = (source / "ct2_options.json").read_bytes()
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert label == 200
    assert member(body["zip_path"], "demo-mt-1.0.0", "ct2_options.json") == original


def test_conversion_failure_is_500_and_leaves_no_zip(tmp_path):
    label, body = build(mt_order(tmp_path), converter=FakeConverter(fail=True))
    assert (label, body["code"]) == (500, "ERR_INTERNAL")
    assert not list((tmp_path / "out").glob("*.zip"))


def test_missing_model_file_in_ct2_source_is_404(tmp_path):
    source = make_ct2_source(sub(tmp_path, "nomodel"))
    (source / "model.bin").unlink()
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")


# ---- Việc 0b của B-003: CTranslate2 chỉ nạp được khi có từ vựng
def test_mt_source_without_any_vocabulary_is_400_and_no_zip(tmp_path):
    source = make_ct2_source(sub(tmp_path, "novocab"), vocabulary=())
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert "vocabulary" in body["message"] and "shared_vocabulary" in body["details"]
    assert not list((tmp_path / "out").glob("*.zip"))


def test_mt_source_with_a_shared_vocabulary_still_builds(tmp_path):
    source = make_ct2_source(sub(tmp_path, "shared"), vocabulary=("shared_vocabulary.json",))
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert label == 200, body


def test_mt_source_with_a_complete_source_and_target_vocabulary_pair_builds(tmp_path):
    source = make_ct2_source(sub(tmp_path, "pairvocab"), vocabulary=("source_vocabulary.json", "target_vocabulary.json"))
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert label == 200, body
    assert {"source_vocabulary.json", "target_vocabulary.json"} <= {n.split("/")[1] for n in zip_names(body["zip_path"])}


def test_mt_source_with_only_a_source_vocabulary_is_400_and_no_zip(tmp_path):
    source = make_ct2_source(sub(tmp_path, "halfvocab"), vocabulary=("source_vocabulary.json",))
    label, body = build(mt_order(tmp_path, convert=False, source_dir=str(source)))
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert not list((tmp_path / "out").glob("*.zip"))


def test_mt_conversion_output_without_a_vocabulary_is_400_and_no_zip(tmp_path):
    label, body = build(mt_order(tmp_path), converter=FakeConverter(vocabulary=()))
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert not list((tmp_path / "out").glob("*.zip"))


# ---- P5 giấy phép và thuật ngữ
def test_license_text_is_copied_with_its_original_name_and_named_in_manifest(tmp_path):
    order = vad_order(tmp_path)
    order["license"]["license_text_file"] = str(write_license(tmp_path, "apache-2.0.txt"))
    label, body = build(order)
    assert label == 200
    assert member(body["zip_path"], "demo-pack-1.0.0", "apache-2.0.txt") == LICENSE_TEXT
    manifest = zip_manifest(body["zip_path"])
    assert manifest["license"]["license_text_file"] == "apache-2.0.txt"
    assert "apache-2.0.txt" in [f["path"] for f in manifest["files"]]


def test_license_name_the_engine_would_reject_is_400(tmp_path):
    order = vad_order(tmp_path)
    order["license"]["license_text_file"] = str(write_license(tmp_path, "my license.txt"))
    assert build(order)[0] == 400


def test_license_name_colliding_with_a_required_file_or_manifest_is_400(tmp_path):
    for clash in ("silero_vad.onnx", "MANIFEST.JSON"):
        order = vad_order(sub(tmp_path, clash))
        order["license"]["license_text_file"] = str(write_license(sub(tmp_path, clash + "_l"), clash))
        assert build(order)[0] == 400, clash


def test_glossary_is_copied_as_glossary_json_and_named_in_manifest(tmp_path):
    glossary = tmp_path / "terms.json"
    glossary.write_text(json.dumps(GLOSSARY), encoding="utf-8")
    label, body = build(mt_order(tmp_path, glossary_source_file=str(glossary)))
    assert label == 200, body
    assert member(body["zip_path"], "demo-mt-1.0.0", "glossary.json") == glossary.read_bytes()
    manifest = zip_manifest(body["zip_path"])
    assert manifest["glossary_file"] == "glossary.json"
    assert "glossary.json" in [f["path"] for f in manifest["files"]]


def test_glossary_with_wrong_shape_or_foreign_direction_is_400(tmp_path):
    bad_tables = [
        {"not": "a list"},
        [{"direction": {"source_lang": "en", "target_lang": "vi"}}],
        [{"direction": {"source_lang": "en", "target_lang": "vi"}, "entries": [{"source_term": "a"}]}],
        [{"direction": {"source_lang": "en", "target_lang": "vi"}, "entries": [{"source_term": "a", "target_term": 1}]}],
        [{"direction": {"source_lang": "en", "target_lang": "fr"}, "entries": []}],
        [{"direction": {"source_lang": "en"}, "entries": []}],
    ]
    for i, tables in enumerate(bad_tables):
        path = tmp_path / f"g{i}.json"
        path.write_text(json.dumps(tables), encoding="utf-8")
        label, body = build(mt_order(sub(tmp_path, f"m{i}"), glossary_source_file=str(path)))
        assert (label, body["code"]) == (400, "ERR_VALIDATION"), tables
    broken = tmp_path / "broken.json"
    broken.write_bytes(b"\xff\xfe not json")
    assert build(mt_order(sub(tmp_path, "m_broken"), glossary_source_file=str(broken)))[0] == 400


def test_empty_glossary_list_is_accepted(tmp_path):
    path = tmp_path / "empty.json"
    path.write_text("[]", encoding="utf-8")
    assert build(mt_order(tmp_path, glossary_source_file=str(path)))[0] == 200


def test_without_glossary_manifest_has_null_and_no_glossary_file(tmp_path):
    label, body = build(mt_order(tmp_path))
    assert label == 200
    assert zip_manifest(body["zip_path"])["glossary_file"] is None
    assert not any(n.endswith("glossary.json") for n in zip_names(body["zip_path"]))
