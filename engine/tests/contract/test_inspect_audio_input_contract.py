"""Đối chiếu inspect_audio_input với hợp đồng hiện hành (test viết từ 1.0.0) (hình dạng, nhãn, khóa), backend giả."""
from __future__ import annotations

import inspect
import re

from contract_types import common_types, load_api_contract, object_keys

from workflows.inspect_audio_input import entities, routers
from workflows.inspect_audio_input.adapters import read_workflow_configs
from workflows.inspect_audio_input.entities import DeviceInfo, InspectAudioInputConfig, ProbeOpenFailed
from workflows.inspect_audio_input.routers import InspectAudioInputRouter

IMPLICIT_LABELS = {401, 500}


class _Backend:
    def __init__(self, devices, errors=()):
        self._devices = devices
        self._errors = list(errors)

    def list_input_devices(self):
        return list(self._devices)

    def record(self, device_index, samplerate, channels, frames, timeout_s):
        if self._errors:
            raise self._errors.pop(0)
        return (b"\x10\x00" * channels) * frames


def _router(devices=None, errors=()):
    devices = [DeviceInfo(0, "Mic", "Windows WASAPI", 1, 48000.0, True)] if devices is None else devices
    return InspectAudioInputRouter(InspectAudioInputConfig.from_values(read_workflow_configs()), _Backend(devices, errors))


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["inspect_audio_input"]["endpoints"]


def test_endpoint_keys_are_router_methods_and_http_addresses_match():
    endpoints = _endpoints()
    public = {n for n, m in inspect.getmembers(InspectAudioInputRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"list_devices", "probe_device"}
    assert endpoints["list_devices"]["address"] == "GET /audio/devices"
    assert endpoints["probe_device"]["address"] == "POST /audio/probe"
    assert all(e["form"] == "http" and e["called_by"] == ["external"] for e in endpoints.values())
    assert endpoints["list_devices"]["input"] == "none"
    assert endpoints["probe_device"]["input"] == ["probe_request"]


def test_entity_keys_match_contract_object_keys():
    assert list(entities.AUDIO_DEVICE_KEYS) == object_keys("audio_device")
    assert list(entities.PROBE_REQUEST_KEYS) == object_keys("probe_request")
    assert list(entities.MIC_PROBE_RESULT_KEYS) == object_keys("mic_probe_result")


def test_returned_labels_are_declared_and_bodies_have_contract_shape():
    endpoints = _endpoints()
    declared = {key: set(ep["output"]) | IMPLICIT_LABELS for key, ep in endpoints.items()}
    error_keys = {"code", "message", "details"}
    status_values = set(re.findall(r"'(\w+)'", common_types()["mic_probe_result"].split("status:")[1].split(",")[0]))

    code, devices = _router().list_devices()
    assert code in declared["list_devices"] and devices and all(list(d) == object_keys("audio_device") for d in devices)

    request = {"device_name": None, "host_api": None, "duration_ms": 1000}
    code, body = _router().probe_device(request)
    assert code == 200 and list(body) == object_keys("mic_probe_result") and body["status"] in status_values

    code, body = _router(errors=[ProbeOpenFailed("x")]).probe_device(request)
    assert code == 200 and body["status"] == "open_failed"

    for payload, expected in [({**request, "duration_ms": 1}, 400), ({"x": 1}, 400)]:
        code, body = _router().probe_device(payload)
        assert code == expected and code in declared["probe_device"] and set(body) == error_keys
        assert body["code"] == endpoints["probe_device"]["output"][400]["code"]

    code, body = _router(devices=[]).probe_device(request)
    assert code == 424 and code in declared["probe_device"] and set(body) == error_keys
    assert body["code"] == endpoints["probe_device"]["output"][424]["code"]


def test_list_devices_only_declares_label_200():
    assert set(_endpoints()["list_devices"]["output"]) == {200}


def test_error_codes_used_exist_in_contract():
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    assert {routers.ERR_VALIDATION, routers.ERR_DEVICE_UNAVAILABLE, routers.ERR_INTERNAL} <= codes


def test_workflow_takes_no_event_log():
    # Hợp đồng không có tên sự kiện nhật ký cho thăm dò (log_event_names.capture không có probe).
    assert "event_log" not in inspect.signature(InspectAudioInputRouter.__init__).parameters
