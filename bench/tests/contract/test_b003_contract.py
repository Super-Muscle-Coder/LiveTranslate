"""Đối chiếu score_run và summarize_runs với .contracts (chỉ đọc): khóa các kiểu, nhãn điểm giao tiếp, tên sự kiện nhật ký."""
from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from contract_types import common_types, load_api_contract, object_fields, object_keys, shared_values

from workflows.score_run import entities as score_entities
from workflows.score_run import routers as score_routers
from workflows.summarize_runs import entities as summarize_entities
from workflows.summarize_runs import routers as summarize_routers

BENCH_DIR = Path(__file__).resolve().parents[2]


def toml(relative: str) -> dict:
    with open(BENCH_DIR / relative, "rb") as handle:
        return tomllib.load(handle)


@pytest.mark.parametrize("type_name,constant", [
    ("run_score", score_entities.RUN_SCORE_KEYS),
    ("clip_score", score_entities.CLIP_SCORE_KEYS),
    ("latency_stats", score_entities.LATENCY_KEYS),
    ("percentile_pair", score_entities.PERCENTILE_KEYS),
    ("resource_stats", score_entities.RESOURCE_KEYS),
    ("score_query", score_entities.QUERY_KEYS),
    ("direction", score_entities.DIRECTION_KEYS),
    ("summary_order", summarize_entities.ORDER_KEYS),
    ("findings_report", summarize_entities.REPORT_KEYS),
    ("suggestion", summarize_entities.SUGGESTION_KEYS),
])
def test_keys_equal_the_contract(type_name, constant):
    assert list(constant) == object_keys(type_name)


def test_config_shapes_equal_the_contract():
    score = toml("workflows/score_run/configs.toml")["shapes"]
    assert score["manifest_keys"] == object_keys("dataset_manifest")
    assert score["clip_keys"] == object_keys("dataset_clip")
    assert score["term_keys"] == object_keys("term_reference")
    summarize = toml("workflows/summarize_runs/configs.toml")["shapes"]
    assert summarize["order_keys"] == object_keys("summary_order")
    assert summarize["report_keys"] == object_keys("findings_report")
    assert summarize["suggestion_keys"] == object_keys("suggestion")


def test_the_log_events_the_workflows_read_exist_in_the_contract():
    names = shared_values()["log_event_names"]["value"]
    flat = {event for events in names.values() for event in events}
    score = toml("workflows/score_run/configs.toml")["events"]
    assert set(score.values()) <= flat, set(score.values()) - flat
    assert toml("workflows/summarize_runs/configs.toml")["session_start_event"] in flat


def test_the_event_stage_of_each_event_matches_the_contract():
    stages = shared_values()["log_event_names"]["value"]
    events = toml("workflows/score_run/configs.toml")["events"]
    where = {event: stage for stage, names in stages.items() for event in names}
    assert where[events["partial"]] == where[events["final"]] == "asr"
    assert where[events["speech_start"]] == where[events["speech_end"]] == "vad"
    assert where[events["translate_done"]] == where[events["placeholder_broken"]] == "mt"
    assert where[events["message_sent"]] == "publish" and where[events["ui_rendered"]] == "ui"


def test_fields_of_log_event_that_score_run_reads_exist():
    keys = object_keys("log_event")
    for name in ("event", "stage", "segment_id", "stream_ms", "value_ms", "count", "text", "detail", "mono_ms"):
        assert name in keys


def endpoint(workflow: str, name: str) -> dict:
    return load_api_contract()["clause_c_bench"][workflow]["endpoints"][name]


def outputs(workflow: str, name: str) -> dict:
    return {int(label): spec for label, spec in endpoint(workflow, name)["output"].items()}


def test_score_in_process_has_only_200_404_422_and_is_in_process():
    spec = outputs("score_run", "score_in_process")
    assert set(spec) == {200, 404, 422}
    assert endpoint("score_run", "score_in_process")["form"] == "in_process"
    assert endpoint("score_run", "score_in_process")["address"] == "score_run"
    assert endpoint("score_run", "score_in_process")["called_by"] == ["summarize_runs"]
    for label in (404, 422):
        assert score_routers.LABELS_BY_CODE[spec[label]["code"]] == label


def test_summarize_cli_labels_and_codes_equal_the_contract():
    spec = outputs("summarize_runs", "summarize_cli")
    assert endpoint("summarize_runs", "summarize_cli")["address"] == "bench summarize"
    assert endpoint("summarize_runs", "summarize_cli")["form"] == "cli"
    assert set(spec) == {200, 400, 404, 422}
    for label in (400, 404, 422):
        assert summarize_routers.LABELS_BY_CODE[spec[label]["code"]] == label


def test_error_codes_exist_in_the_contract_text():
    text = (BENCH_DIR.parent / ".contracts" / "api_contract.yaml").read_text(encoding="utf-8")
    for code in (score_entities.ERR_NOT_FOUND, score_entities.ERR_DATASET_INVALID, summarize_entities.ERR_VALIDATION):
        assert code in text


def test_bootstrap_minimum_and_pack_types_follow_the_contract_description():
    text = (BENCH_DIR.parent / ".contracts" / "data_schema.yaml").read_text(encoding="utf-8")
    assert "từ 1000 vòng" in text
    assert toml("workflows/summarize_runs/configs.toml")["min_bootstrap_rounds"] == 1000


def test_rule_steps_the_tool_may_suggest_are_3_to_5():
    comment = [line for line in (BENCH_DIR.parent / ".contracts" / "data_schema.yaml").read_text(encoding="utf-8").splitlines()
               if "rule_step:" in line and line.lstrip().startswith("#")]
    assert comment and "từ 3 đến 5" in comment[0]


def test_percentile_pair_uses_the_two_stats_the_contract_names():
    fields = dict(object_fields(common_types()["percentile_pair"]))
    assert list(fields) == ["median", "p95", "sample_count"]


def test_the_number_tables_are_per_language_data_files():
    directory = BENCH_DIR / "workflows" / "score_run" / "number_words"
    assert {p.stem for p in directory.glob("*.toml")} >= {"vi", "en"}
