"""Đối chiếu B-009 với .contracts (chỉ đọc; hợp đồng hiện hành 2.8.0): `bench text-score`, `read_text_eval_manifest`, các kiểu text_score_*."""
from __future__ import annotations

import dataclasses
import tomllib
from pathlib import Path

from contract_types import common_types, load_api_contract, object_fields, object_keys

from workflows.run_text_eval import entities as te
from workflows.run_text_eval import routers as te_routers
from workflows.score_text_eval import entities as ts
from workflows.score_text_eval import routers as ts_routers

BENCH_DIR = Path(__file__).resolve().parents[2]
CONTRACT_VERSION = "2.8.0"


def toml() -> dict:
    with open(BENCH_DIR / "workflows" / "score_text_eval" / "configs.toml", "rb") as handle:
        return tomllib.load(handle)


def score_endpoint() -> dict:
    return load_api_contract()["clause_c_bench"]["score_text_eval"]["endpoints"]["score_cli"]


def read_endpoint() -> dict:
    return load_api_contract()["clause_c_bench"]["run_text_eval"]["endpoints"]["read_manifest"]


def test_the_contract_is_still_2_4_0():
    assert load_api_contract()["api_version"] == CONTRACT_VERSION


def test_the_six_new_types_have_the_keys_the_code_uses():
    assert list(ts.ORDER_KEYS) == object_keys("text_score_order")
    assert list(ts.SENTENCE_SCORE_KEYS) == object_keys("text_sentence_score")
    assert list(ts.STATS_KEYS) == object_keys("text_score_stats")
    assert list(ts.TEXT_SCORE_KEYS) == object_keys("text_score")
    assert list(ts.PERCENTILE_KEYS) == object_keys("percentile_pair")
    assert list(ts.DIRECTION_KEYS) == object_keys("direction")
    assert list(te.QUERY_KEYS) == object_keys("text_eval_query")
    shapes = toml()["shapes"]
    assert shapes["order_keys"] == object_keys("text_score_order")
    assert shapes["meta_keys"] == object_keys("text_score_meta")
    assert shapes["term_keys"] == object_keys("term_reference")
    assert shapes["sentence_keys"] == object_keys("text_eval_sentence")
    assert shapes["result_keys"] == object_keys("text_translation_result")
    assert shapes["item_keys"] == object_keys("text_translation_item")


def test_the_dataclass_fields_follow_the_contract_key_order_where_they_mirror_a_type():
    assert [f.name for f in dataclasses.fields(ts.MetaRow)] == object_keys("text_score_meta")
    assert [f.name for f in dataclasses.fields(ts.TermRef)][0] == object_keys("term_reference")[0]


def test_the_field_types_are_the_ones_the_code_checks():
    meta = dict(object_fields(common_types()["text_score_meta"]))
    assert meta["sentence_id"] == "string" and meta["owner_reference"] == "boolean" and meta["terms"] == "list[term_reference]"
    order = dict(object_fields(common_types()["text_score_order"]))
    assert order == {"run_dir": "string", "meta_path": "string"}
    sentence = dict(object_fields(common_types()["text_sentence_score"]))
    assert sentence["chrf_plus_plus"] == "number|null" and sentence["comet"] == "number|null"
    assert sentence["translate_ms"] == "integer" and sentence["owner_reference"] == "boolean"
    assert sentence["terms_total"] == "integer" and sentence["terms_correct"] == "integer"
    stats = dict(object_fields(common_types()["text_score_stats"]))
    assert stats["chrf_plus_plus_mean"] == "number|null" and stats["comet_mean"] == "number|null"
    assert stats["translate_ms"] == "percentile_pair" and stats["translate_ms_without_first"] == "percentile_pair"
    assert stats["sentences"] == "integer"
    score = dict(object_fields(common_types()["text_score"]))
    assert score["sentence_scores"] == "list[text_sentence_score]" and score["overall"] == "text_score_stats"
    assert score["owner_rewritten"] == "text_score_stats|null" and score["comet_model"] == "string"
    assert score["direction"] == "direction"
    query = dict(object_fields(common_types()["text_eval_query"]))
    assert query == {"run_dir": "string"}


def test_score_cli_is_the_bench_text_score_command_with_the_text_score_order_input():
    spec = score_endpoint()
    assert spec["form"] == "cli" and spec["address"] == "bench text-score"
    assert spec["input"] == ["text_score_order"] and spec["called_by"] == ["external"]
    assert spec["output"][200] == {"ref": "text_score"}


def test_score_labels_and_codes_equal_the_contract():
    outputs = {int(label): value for label, value in score_endpoint()["output"].items()}
    assert set(outputs) == {200, 400, 404, 422}
    for label in (400, 404, 422):
        assert ts_routers.LABELS_BY_CODE[outputs[label]["code"]] == label


def test_read_manifest_is_the_in_process_endpoint_called_by_score_text_eval():
    spec = read_endpoint()
    assert spec["form"] == "in_process" and spec["address"] == "read_text_eval_manifest"
    assert spec["called_by"] == ["score_text_eval"] and spec["input"] == ["text_eval_query"]
    assert spec["output"][200] == {"ref": "text_eval_manifest"} and spec["output"][404] == {"code": "ERR_NOT_FOUND"}
    assert set(spec["output"]) == {200, 404}
    assert te_routers.LABELS_BY_CODE["ERR_NOT_FOUND"] == 404


def test_the_workflow_reads_the_run_only_through_the_endpoint_the_contract_lets_it_call():
    ws = load_api_contract()["clause_c_bench"]["score_text_eval"]
    assert set(ws["endpoints"]) == {"score_cli"}                          # không điểm giao tiếp nào khác
    flows = str(load_api_contract()["clause_c_bench"]["score_text_eval"])
    assert "text_score" in flows


def test_the_output_file_name_is_text_score_json_and_the_scale_is_zero_to_hundred_for_chrf():
    raw = toml()
    assert raw["output_name"] == "text_score.json" and raw["chrf_word_order"] == 2 and raw["p95_percent"] == 95
    assert raw["first_index"] == 0


def test_the_score_workflow_does_not_import_another_workflow():
    for path in (BENCH_DIR / "workflows" / "score_text_eval").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "workflows.run_text_eval" not in text and "workflows.score_run" not in text, path.name
        assert "from run_text_eval" not in text and "from score_run" not in text, path.name
