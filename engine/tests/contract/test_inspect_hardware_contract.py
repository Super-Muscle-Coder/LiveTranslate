"""Đối chiếu inspect_hardware với hợp đồng hiện hành (test viết từ 1.1.0): điểm giao tiếp, khóa, nhãn."""
from __future__ import annotations

import inspect
import re

from contract_types import common_types, load_api_contract, object_keys

from workflows.inspect_hardware import entities
from workflows.inspect_hardware.routers import InspectHardwareRouter


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["inspect_hardware"]["endpoints"]


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(InspectHardwareRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"get_report_http", "get_report_local"}
    assert (endpoints["get_report_http"]["form"], endpoints["get_report_http"]["address"]) == ("http", "GET /machine/hardware")
    assert (endpoints["get_report_local"]["form"], endpoints["get_report_local"]["address"]) == ("in_process", "get_hardware_report")
    assert endpoints["get_report_http"]["called_by"] == ["external"] and endpoints["get_report_local"]["called_by"] == ["assess_machine"]
    for endpoint in endpoints.values():
        assert endpoint["input"] == "none" and set(endpoint["output"]) == {200} and endpoint["output"][200] == {"ref": "hardware_report"}


def test_report_keys_equal_the_contract_and_enums_equal_the_contract_text():
    assert list(entities.HARDWARE_REPORT_KEYS) == object_keys("hardware_report")
    text = common_types()["hardware_report"]
    assert set(re.findall(r"ram_channel_mode: ([^,]+),", text)[0].replace("'", "").split(" | ")) == set(entities.CHANNEL_MODES)
    assert set(re.findall(r"power_source: ([^}]+) \}", text)[0].replace("'", "").split(" | ")) == set(entities.POWER_SOURCES)
