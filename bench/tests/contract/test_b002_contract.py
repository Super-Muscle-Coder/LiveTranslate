"""Đối chiếu validate_dataset và run_replay với .contracts (chỉ đọc): khóa của các kiểu, nhãn của điểm giao tiếp."""
from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from contract_types import common_types, load_api_contract, object_keys, shared_values

from workflows.run_replay import entities as run_entities
from workflows.run_replay import routers as run_routers
from workflows.validate_dataset import routers as validate_routers

BENCH_DIR = Path(__file__).resolve().parents[2]


def toml(relative: str) -> dict:
    with open(BENCH_DIR / relative, "rb") as handle:
        return tomllib.load(handle)


@pytest.mark.parametrize("type_name,constant", [
    ("dataset_report", validate_routers.REPORT_KEYS),
    ("dataset_issue", validate_routers.ISSUE_KEYS),
    ("dataset_check_order", validate_routers.ORDER_KEYS),
    ("replay_order", run_routers.ORDER_KEYS),
    ("run_query", run_routers.QUERY_KEYS),
    ("run_manifest", run_entities.RUN_MANIFEST_KEYS),
    ("clip_offset", run_entities.CLIP_OFFSET_KEYS),
    ("resource_sample", run_entities.RESOURCE_SAMPLE_KEYS),
    ("session_summary", run_entities.SESSION_SUMMARY_KEYS),
    ("session_tuning", run_entities.TUNING_KEYS),
    ("direction", run_entities.DIRECTION_KEYS),
])
def test_keys_equal_the_contract(type_name, constant):
    assert list(constant) == object_keys(type_name)


def test_dataset_clip_and_manifest_keys_in_both_configs_equal_the_contract():
    for relative in ("workflows/validate_dataset/configs.toml", "workflows/run_replay/configs.toml"):
        raw = toml(relative)
        assert raw["clip_keys"] == object_keys("dataset_clip"), relative
        assert raw["manifest_keys"] == object_keys("dataset_manifest"), relative
    assert toml("workflows/validate_dataset/configs.toml")["term_keys"] == object_keys("term_reference")


def test_enum_values_in_configs_equal_the_contract():
    types = common_types()
    kinds = [x.strip().strip("'") for x in types["dataset_kind"].split("|")]
    assert toml("workflows/validate_dataset/configs.toml")["dataset_kinds"] == kinds
    reasons = types["session_summary"].split("ended_reason:")[1].split(",")[0].split("|")
    assert toml("workflows/run_replay/configs.toml")["ended_reasons"] == [r.strip().strip("'") for r in reasons]


def test_the_run_replay_sample_rate_is_the_shared_audio_format():
    contract = shared_values()["audio_pcm_format"]["value"]
    assert contract["sample_rate_hz"] == 16000
    assert toml("configs/shared_values.toml")["audio_pcm_format"] == contract


def endpoint(workflow: str, name: str) -> dict:
    return load_api_contract()["clause_c_bench"][workflow]["endpoints"][name]


def outputs(workflow: str, name: str) -> dict:
    return {int(label): spec for label, spec in endpoint(workflow, name)["output"].items()}


def test_validate_cli_labels_and_codes_equal_the_contract():
    spec = outputs("validate_dataset", "validate_cli")
    assert endpoint("validate_dataset", "validate_cli")["address"] == "bench validate-dataset"
    assert set(spec) == {200, 400, 404}
    assert validate_routers.LABELS_BY_CODE[spec[400]["code"]] == 400
    assert validate_routers.LABELS_BY_CODE[spec[404]["code"]] == 404


def test_run_cli_labels_and_codes_equal_the_contract():
    spec = outputs("run_replay", "run_cli")
    assert endpoint("run_replay", "run_cli")["address"] == "bench run"
    assert set(spec) == {200, 400, 404, 422, 502}
    for label in (400, 404, 422, 502):
        assert run_routers.LABELS_BY_CODE[spec[label]["code"]] == label


def test_read_run_has_only_200_and_404_and_is_in_process():
    spec = outputs("run_replay", "read_run")
    assert set(spec) == {200, 404} and endpoint("run_replay", "read_run")["form"] == "in_process"
    assert endpoint("run_replay", "read_run")["address"] == "read_run_manifest"


def test_error_codes_used_by_the_workflows_exist_in_the_contract_text():
    text = (BENCH_DIR.parent / ".contracts" / "api_contract.yaml").read_text(encoding="utf-8")
    for code in (run_entities.ERR_DATASET_INVALID, run_entities.ERR_ENGINE_FAILED, run_entities.ERR_NOT_FOUND,
                 run_entities.ERR_VALIDATION):
        assert code in text


def test_issue_codes_are_prefixed_e_or_w_and_unique():
    codes = list(toml("workflows/validate_dataset/configs.toml")["issue_codes"].values())
    assert len(set(codes)) == len(codes) and all(c.startswith(("E_", "W_")) for c in codes)
    assert "W_SPEAKER_IN_BOTH_SPLITS" in codes and "E_SPEAKER_IN_BOTH_SPLITS" not in codes


def test_replay_input_fields_match_file_session_request_and_audio_source():
    from workflows.run_replay.services import RunReplayService  # noqa: F401 - bảo đảm nhập được

    assert object_keys("file_session_request") == ["source", "direction", "log_text", "tuning"]
    assert object_keys("audio_source") == ["kind", "device_name", "host_api", "file_path", "realtime_factor"]
