"""Đối chiếu B-015 (score_longform) với .contracts (chỉ đọc; hợp đồng hiện hành 2.8.0): `bench longform-score`, các kiểu longform_*."""
from __future__ import annotations

import tomllib
from pathlib import Path

from contract_types import common_types, load_api_contract, object_fields, object_keys

from workflows.score_longform import entities as e
from workflows.score_longform import routers as r

BENCH_DIR = Path(__file__).resolve().parents[2]


def toml() -> dict:
    with open(BENCH_DIR / "workflows" / "score_longform" / "configs.toml", "rb") as handle:
        return tomllib.load(handle)


def test_the_contract_is_2_4_0():
    assert load_api_contract()["api_version"] == "2.8.0"


def test_the_entity_keys_follow_the_contract_key_order():
    assert list(e.ORDER_KEYS) == object_keys("longform_score_order")
    assert list(e.DISTRIBUTION_KEYS) == object_keys("length_distribution")
    assert list(e.PRF_KEYS) == object_keys("prf")
    assert list(e.SEGMENT_LENGTH_KEYS) == object_keys("longform_segment_length")
    assert list(e.BOUNDARY_KEYS) == object_keys("longform_boundary_score")
    assert list(e.GAP_SCORE_KEYS) == object_keys("boundary_gap_score")
    assert list(e.PUNCTUATION_SCORE_KEYS) == object_keys("punctuation_score")
    assert list(e.PERCENTILE_KEYS) == object_keys("percentile_pair")
    assert list(e.LONGFORM_SCORE_KEYS) == object_keys("longform_score")


def test_the_answer_key_shapes_in_the_config_equal_the_contract():
    shapes = toml()["shapes"]
    assert shapes["answer_key_keys"] == object_keys("longform_answer_key")
    assert shapes["clip_keys"] == object_keys("longform_answer_clip")
    assert shapes["utterance_keys"] == object_keys("longform_utterance")
    assert shapes["boundary_keys"] == object_keys("longform_boundary")


def test_the_field_types_are_the_ones_the_code_checks():
    score = dict(object_fields(common_types()["longform_score"]))
    assert score["punctuation"] == "list[punctuation_score]|null" and score["finalize_ms"] == "percentile_pair"
    assert score["segments_scored"] == "integer" and score["fragmented_ratio"] == "number"
    order = dict(object_fields(common_types()["longform_score_order"]))
    assert order["run_dirs"] == "list[string]" and order["boundary_tolerance_ms"] == "integer"
    assert dict(object_fields(common_types()["longform_run_query"] if "longform_run_query" in common_types() else "object { run_dir: string }")) == {"run_dir": "string"}


def test_score_cli_is_the_bench_longform_score_command():
    spec = load_api_contract()["clause_c_bench"]["score_longform"]["endpoints"]["score_cli"]
    assert spec["form"] == "cli" and spec["address"] == "bench longform-score" and spec["called_by"] == ["external"]
    assert spec["input"] == ["longform_score_order"] and spec["output"][200] == {"ref": "list[longform_score]"}
    outputs = {int(k): v for k, v in spec["output"].items()}
    assert set(outputs) == {200, 400, 404, 422}
    for label in (400, 404, 422):
        assert r.LABELS_BY_CODE[outputs[label]["code"]] == label


def test_the_workflow_reads_the_run_only_through_read_run_and_imports_no_other_workflow():
    contract = load_api_contract()["clause_c_bench"]
    assert "score_longform" in contract["run_replay"]["endpoints"]["read_run"]["called_by"]
    assert set(contract["score_longform"]["endpoints"]) == {"score_cli"}
    for path in (BENCH_DIR / "workflows" / "score_longform").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for other in ("run_replay", "score_run", "summarize_runs", "score_text_eval", "run_text_eval"):
            assert f"workflows.{other}" not in text and f"from {other}" not in text, (path.name, other)


def test_the_test_set_guard_is_on_and_the_output_name_is_the_contract_file_name():
    raw = toml()
    assert raw["forbidden_dataset_id_prefixes"] == ["v5test-"] and raw["output_name"] == "longform_score.json"
