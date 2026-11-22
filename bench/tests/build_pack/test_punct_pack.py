"""B-018: gói punct (hợp đồng 2.6.0): ràng buộc lệnh, đổi tên tệp nguồn onnx/model_quantized.onnx thành model.onnx."""
from __future__ import annotations

import json
import zipfile

import pytest
from bp_support import make_punct_source, make_stack, punct_order


def build(order):
    _, router, _ = make_stack()
    return router.build_cli(order)


def test_valid_punct_order_builds_with_renamed_model(tmp_path):
    label, body = build(punct_order(tmp_path))
    assert label == 200, body
    with zipfile.ZipFile(body["zip_path"]) as z:
        names = sorted(n.split("/", 1)[1] for n in z.namelist())
        manifest = json.loads(z.read("demo-pack-1.0.0/manifest.json"))
    assert names == ["LICENSE.txt", "NOTICE", "config.json", "manifest.json", "model.onnx", "tokenizer.json"]
    assert manifest["kind"] == "punct" and manifest["engine_type"] == "onnx_token_classifier"
    assert manifest["directions"] == [] and manifest["commit_mode"] is None


def test_model_onnx_comes_from_the_quantized_file(tmp_path):
    label, body = build(punct_order(tmp_path))
    assert label == 200
    with zipfile.ZipFile(body["zip_path"]) as z:
        assert z.read("demo-pack-1.0.0/model.onnx") == b"punct-int8" * 40


@pytest.mark.parametrize("over", [
    {"directions": [{"source_lang": "vi", "target_lang": "en"}]},
    {"languages": []},
    {"commit_mode": "streaming"},
    {"needs_punctuation": True},
    {"convert_from": "ctranslate2_from_hf"},
    {"glossary_source_file": "g.json"},
    {"engine_type": "ct2_seq2seq"},
])
def test_punct_constraint_violation_is_400(tmp_path, over):
    label, body = build(punct_order(tmp_path, **over))
    assert label == 400, body
    assert body["code"] == "ERR_VALIDATION"


def test_onnx_token_classifier_is_only_valid_for_punct(tmp_path):
    label, body = build(punct_order(tmp_path, kind="vad", languages=[]))
    assert label == 400 and body["code"] == "ERR_VALIDATION"


def test_missing_tokenizer_is_404(tmp_path):
    order = punct_order(tmp_path)
    (make_punct_source(tmp_path) / "tokenizer.json").unlink()
    label, body = build(order)
    assert label == 404 and body["code"] == "ERR_NOT_FOUND"


def test_missing_notice_is_404(tmp_path):
    order = punct_order(tmp_path)
    (make_punct_source(tmp_path) / "NOTICE").unlink()
    label, body = build(order)
    assert label == 404 and body["code"] == "ERR_NOT_FOUND"
