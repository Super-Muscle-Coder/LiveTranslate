"""Đối chiếu assess_machine với hợp đồng hiện hành (test viết từ 1.1.0): điểm giao tiếp, nhãn, khóa, tập liệt kê."""
from __future__ import annotations

import inspect
import re

from contract_types import common_types, load_api_contract, object_keys

from workflows.assess_machine import entities, routers
from workflows.assess_machine.routers import AssessMachineRouter

IMPLICIT_LABELS = {401, 500}


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["assess_machine"]["endpoints"]


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(AssessMachineRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"run_assessment", "get_profile", "set_tier"}
    assert {k: (e["form"], e["address"]) for k, e in endpoints.items()} == {
        "run_assessment": ("http", "POST /machine/assess"), "get_profile": ("http", "GET /machine/profile"),
        "set_tier": ("http", "PUT /machine/tier"),
    }
    assert all(e["called_by"] == ["external"] for e in endpoints.values())
    assert {k: e["input"] for k, e in endpoints.items()} == {
        "run_assessment": ["assessment_request"], "get_profile": "none", "set_tier": ["tier_choice"],
    }
    assert {k: set(e["output"]) for k, e in endpoints.items()} == {
        "run_assessment": {200, 400, 404, 409, 422}, "get_profile": {200, 404}, "set_tier": {200, 400, 409},
    }
    assert all(e["output"][200] == {"ref": "machine_profile"} for e in endpoints.values())


def test_error_codes_equal_the_contract_declaration():
    endpoints = _endpoints()
    assert endpoints["run_assessment"]["output"][404]["code"] == "ERR_PACK_MISSING"
    assert endpoints["run_assessment"]["output"][409]["code"] == routers.ERR_CONFLICT
    assert endpoints["run_assessment"]["output"][422]["code"] == "ERR_PACK_INVALID"  # 1.2.0
    assert endpoints["run_assessment"]["output"][400]["code"] == routers.ERR_VALIDATION
    assert endpoints["get_profile"]["output"][404]["code"] == routers.ERR_NOT_FOUND
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    assert {routers.ERR_VALIDATION, routers.ERR_NOT_FOUND, routers.ERR_CONFLICT, routers.ERR_INTERNAL} <= codes


def test_entity_keys_match_contract_object_keys():
    assert list(entities.MACHINE_PROFILE_KEYS) == object_keys("machine_profile")
    assert list(entities.SESSION_TUNING_KEYS) == object_keys("session_tuning")
    assert list(entities.ASSESSMENT_REQUEST_KEYS) == object_keys("assessment_request")
    assert list(entities.TIER_CHOICE_KEYS) == object_keys("tier_choice")
    assert list(entities.CALIBRATION_REQUEST_KEYS) == object_keys("calibration_request")
    assert list(entities.CALIBRATION_RESULT_KEYS) == object_keys("calibration_result")
    assert list(entities.CALIBRATION_CLIP_KEYS) == object_keys("calibration_clip_result")


def _enum(text: str) -> set:
    return set(re.findall(r"'([a-z_0-9]+)'", text))


def test_enumerations_equal_the_contract_text():
    types = common_types()
    assert set(entities.TIER_NAMES) == _enum(types["tier_name"])
    assert set(entities.ADVICE_CODES) == _enum(types["advice_code"])
    assert set(entities.TIER_SOURCES) == _enum(re.search(r"tier_source: ([^,]+),", types["machine_profile"]).group(1))
    assert _enum(re.search(r"power_source: ([^}]+) \}", types["hardware_report"]).group(1)) >= {"battery"}


def test_the_machine_event_names_used_exist_in_the_contract():
    from contract_types import shared_values

    machine = set(shared_values()["log_event_names"]["value"]["machine"])
    assert {"tier_chosen"} <= machine
