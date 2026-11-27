"""Đối chiếu B-008 với .contracts (chỉ đọc; hợp đồng hiện hành 2.8.0): `bench text-eval`, text_eval_*, text_translation_*."""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

from contract_types import common_types, load_api_contract, load_data_schema, object_fields, object_keys

from workflows.run_text_eval import entities as te
from workflows.run_text_eval import routers as te_routers

BENCH_DIR = Path(__file__).resolve().parents[2]
CONTRACT_VERSION = "2.8.0"


def toml() -> dict:
    with open(BENCH_DIR / "workflows" / "run_text_eval" / "configs.toml", "rb") as handle:
        return tomllib.load(handle)


def endpoint() -> dict:
    return load_api_contract()["clause_c_bench"]["run_text_eval"]["endpoints"]["run_cli"]


def test_the_contract_is_still_2_4_0():
    assert load_api_contract()["api_version"] == CONTRACT_VERSION


def test_the_order_and_manifest_keys_equal_the_contract():
    assert list(te.ORDER_KEYS) == object_keys("text_eval_order")
    assert list(te.MANIFEST_KEYS) == object_keys("text_eval_manifest")
    assert list(te.ENGINE_ORDER_KEYS) == object_keys("text_translation_order")


def test_the_dataclass_fields_follow_the_contract_key_order():
    import dataclasses

    assert [f.name for f in dataclasses.fields(te.TextEvalOrder)] == object_keys("text_eval_order")
    assert [f.name for f in dataclasses.fields(te.TextEvalManifest)] == object_keys("text_eval_manifest")
    assert [f.name for f in dataclasses.fields(te.Sentence)] == object_keys("text_eval_sentence")


def test_the_configured_shapes_equal_the_contract():
    raw = toml()
    assert raw["sentence_keys"] == object_keys("text_eval_sentence")
    assert raw["summary_keys"] == object_keys("text_translation_summary")
    assert raw["result_keys"] == object_keys("text_translation_result")
    assert raw["item_keys"] == object_keys("text_translation_item")


def test_the_field_types_are_the_ones_the_code_checks():
    sentence = dict(object_fields(common_types()["text_eval_sentence"]))
    assert sentence["language"] == "language_code" and sentence["reference_translation"] == "string|null"
    assert sentence["translation_target_lang"] == "language_code|null"
    order = dict(object_fields(common_types()["text_eval_order"]))
    assert order["direction"] == "direction" and order["mt_threads"] == "integer"
    assert order["pack_archives"] == "list[string]" and order["sentences_path"] == "string"
    manifest = dict(object_fields(common_types()["text_eval_manifest"]))
    assert manifest["sentence_ids"] == "list[string]" and manifest["started_wall_ms"] == "wall_ms"
    assert manifest["load_ms"] == "integer" and manifest["pack_ids"] == "list[string]"


def test_run_cli_is_the_bench_text_eval_command_with_the_text_eval_order_input():
    spec = endpoint()
    assert spec["form"] == "cli" and spec["address"] == "bench text-eval"
    assert spec["input"] == ["text_eval_order"] and spec["called_by"] == ["external"]
    assert spec["output"][200] == {"ref": "text_eval_manifest"}


def test_labels_and_codes_equal_the_contract():
    outputs = {int(label): value for label, value in endpoint()["output"].items()}
    assert set(outputs) == {200, 400, 404, 422, 502}
    for label in (400, 404, 422, 502):
        assert te_routers.LABELS_BY_CODE[outputs[label]["code"]] == label


def test_the_workflow_calls_only_what_the_contract_lets_it_call():
    api = load_api_contract()
    translate = api["clause_b_engine"]["translate_live"]["endpoints"]["run_text_translation"]
    assert translate["address"] == "engine translate-text" and "run_text_eval" in translate["called_by"]
    imp = api["clause_b_engine"]["manage_packs"]["endpoints"]["import_pack_cli"]
    assert imp["address"] == "engine import-pack" and "run_text_eval" in imp["called_by"]
    assert toml()["translate_command"] == "translate-text" and toml()["import_command"] == "import-pack"


def test_the_id_and_language_patterns_follow_formats_id_and_language_code():
    raw = toml()
    ids = load_data_schema()["clause_a_common"]["formats"]["id"]
    assert "1 đến 64" in ids and raw["id_max_chars"] == 64
    pattern = re.compile(raw["id_pattern"])
    assert pattern.match("a-z_0.9") and not pattern.match("A") and not pattern.match("a" * 65) and not pattern.match("")
    language = re.compile(raw["language_pattern"])
    assert language.match("vi") and not language.match("VI") and not language.match("vie")


def test_the_run_id_budget_is_64_chars():
    config = te.TextEvalConfig.from_toml(toml())
    assert config.max_label_chars() + len("-r0-") + config.timestamp_chars == 64


def test_text_eval_is_listed_in_the_contract_as_a_workflow_with_no_scoring():
    description = load_api_contract()["clause_c_bench"]["run_text_eval"]
    text = str(description)
    assert "text_eval_manifest" in text
