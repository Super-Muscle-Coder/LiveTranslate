"""Việc 4: khóa chống bịa và chống sót — bảng tuyến của máy chủ đối chiếu với api_contract.yaml."""
from __future__ import annotations

import importlib
import inspect

import pytest
from starlette.routing import WebSocketRoute

from contract_types import load_api_contract
from cross_cutting.web_server.app import STATIC_ROUTE_NAME
from cross_cutting.web_server.routes import FORM_DOWNLOAD, INPUT_JSON, INPUT_NONE, INPUT_QUERY, INPUT_UPLOAD, ROUTES, WS_ROUTES

from web_support import DOWNLOAD_SAMPLE, auth, call_route, fake_routers, json_of, make_client

NETWORK_FORMS = {"http", "http_upload", "http_download", "websocket", "ws_message"}

# Điểm external chưa làm: sau E-009 không còn điểm nào (mọi điểm external của hợp đồng đều có tuyến).
DEFERRED: dict = {}

ROUTER_CLASSES = {
    "translate_live": ("workflows.translate_live.routers", "TranslateLiveRouter"),
    "manage_packs": ("workflows.manage_packs.routers", "ManagePacksRouter"),
    "manage_settings": ("workflows.manage_settings.routers", "ManageSettingsRouter"),
    "manage_glossary": ("workflows.manage_glossary.routers", "ManageGlossaryRouter"),
    "inspect_audio_input": ("workflows.inspect_audio_input.routers", "InspectAudioInputRouter"),
    "publish_subtitles": ("workflows.publish_subtitles.routers", "PublishSubtitlesRouter"),
    "inspect_hardware": ("workflows.inspect_hardware.routers", "InspectHardwareRouter"),
    "assess_machine": ("workflows.assess_machine.routers", "AssessMachineRouter"),
    "export_diagnostics": ("workflows.export_diagnostics.routers", "ExportDiagnosticsRouter"),
}


def ws_addresses() -> set:
    return {route.address for route in WS_ROUTES} | {route.ack_address for route in WS_ROUTES}


def contract_endpoints() -> dict:
    """address -> (workflow, endpoint_key, endpoint) cho mọi điểm external dạng mạng của Điều khoản B."""
    found = {}
    for workflow, body in load_api_contract()["clause_b_engine"].items():
        if not isinstance(body, dict) or "endpoints" not in body:
            continue
        for key, endpoint in body["endpoints"].items():
            if "external" in endpoint["called_by"] and endpoint["form"] in NETWORK_FORMS:
                assert endpoint["address"] not in found
                found[endpoint["address"]] = (workflow, key, endpoint)
    return found


def route_by_key() -> dict:
    return {route.key: route for route in ROUTES}


def test_every_network_endpoint_is_done_or_deferred_exactly_once():
    contract = set(contract_endpoints())
    done, deferred = set(route_by_key()) | ws_addresses(), set(DEFERRED)
    assert not (done & deferred)
    assert done | deferred == contract, (
        f"missing from both: {sorted(contract - done - deferred)}; invented: {sorted((done | deferred) - contract)}"
    )
    assert not DEFERRED
    assert len(ROUTES) == 25 and len(done) == 27  # 2.0.0: thêm POST /session/lane và GET /packs/languages


def test_each_route_row_matches_the_contract_endpoint():
    endpoints = contract_endpoints()
    for route in ROUTES:
        workflow, key, endpoint = endpoints[route.key]
        assert route.router == workflow and route.method_name == key, route.key
        assert route.form == endpoint["form"], route.key
        assert route.labels == tuple(sorted(endpoint["output"])), route.key
        if endpoint["input"] in ("none", None):
            expected = INPUT_NONE
        elif endpoint["form"] == "http_upload":
            expected = INPUT_UPLOAD
        else:
            expected = INPUT_QUERY if route.method == "GET" else INPUT_JSON
        assert route.input_kind == expected, route.key


def test_each_websocket_row_matches_the_contract_endpoints():
    endpoints = contract_endpoints()
    for route in WS_ROUTES:
        workflow, key, endpoint = endpoints[route.address]
        assert (route.router, route.key, endpoint["form"]) == (workflow, key, "websocket"), route.address
        assert endpoint["input"] == ["subscribe_request"] and sorted(endpoint["output"]) == [200, 400]
        assert route.address == f"WS {route.path}"
        ack_workflow, ack_key, ack = endpoints[route.ack_address]
        assert (route.router, route.ack_key, ack["form"]) == (ack_workflow, ack_key, "ws_message"), route.ack_address
        assert route.ack_method_name == ack_key and ack["input"] == ["render_ack"] and list(ack["output"]) == [200]


def test_registered_routes_are_exactly_the_tables_and_all_in_the_contract():
    client, _ = make_client()
    registered, sockets = set(), set()
    for r in client.app.routes:
        if getattr(r, "name", None) == STATIC_ROUTE_NAME:
            continue
        if isinstance(r, WebSocketRoute):
            sockets.add(f"WS {r.path}")
            continue
        for method in r.methods:
            registered.add(f"{method} {r.path}")
    assert registered == set(route_by_key()) and sockets == {route.address for route in WS_ROUTES}
    assert registered | sockets <= set(contract_endpoints())


@pytest.mark.parametrize("route", ROUTES, ids=[r.key for r in ROUTES])
def test_real_router_class_has_the_method_with_the_right_arity(route):
    module, name = ROUTER_CLASSES[route.router]
    method = getattr(getattr(importlib.import_module(module), name), route.method_name)
    parameters = [p for p in inspect.signature(method).parameters if p != "self"]
    assert len(parameters) == (0 if route.input_kind == INPUT_NONE else 1), route.key


def test_router_names_in_the_tables_are_exactly_the_nine_workflows():
    assert {r.router for r in ROUTES} | {r.router for r in WS_ROUTES} == set(ROUTER_CLASSES)


@pytest.mark.parametrize("route", ROUTES, ids=[r.key for r in ROUTES])
def test_every_declared_label_maps_to_the_same_http_status_and_error_code(route):
    endpoint = contract_endpoints()[route.key][2]
    client, routers = make_client()
    router = routers[route.router]
    for label, spec in endpoint["output"].items():
        if label == 200:
            router.script[route.method_name] = (200, DOWNLOAD_SAMPLE if route.form == FORM_DOWNLOAD else {"sample": 1})
        else:
            router.script[route.method_name] = (label, {"code": spec["code"], "message": "m", "details": None})
        response = call_route(client, route)
        assert response.status_code == label, (route.key, label)
        if label == 200 and route.form == FORM_DOWNLOAD:
            assert response.content == DOWNLOAD_SAMPLE["content"]
            continue
        body = json_of(response)
        if label != 200:
            assert set(body) == {"code", "message", "details"} and body["code"] == spec["code"]


@pytest.mark.parametrize("route", ROUTES, ids=[r.key for r in ROUTES])
def test_a_label_the_contract_does_not_declare_is_500(route):
    undeclared = next(label for label in (409, 404, 422, 424, 503, 400, 502) if label not in route.labels)
    client, routers = make_client()
    routers[route.router].script[route.method_name] = (undeclared, {"code": "ERR_CONFLICT", "message": "m", "details": None})
    response = call_route(client, route)
    assert response.status_code == 500 and json_of(response)["code"] == "ERR_INTERNAL"


@pytest.mark.parametrize("route", ROUTES, ids=[r.key for r in ROUTES])
def test_router_is_called_with_the_right_shape_of_arguments(route):
    client, routers = make_client()
    assert call_route(client, route).status_code == 200
    (name, args), = routers[route.router].calls
    assert name == route.method_name
    if route.input_kind == INPUT_NONE:
        assert args == ()
    elif route.input_kind == INPUT_QUERY:
        # token (điểm tải về) thuộc cổng kiểm: không bao giờ tới Router
        assert args == ({"source_lang": "aa", "target_lang": "bb"},)
    elif route.input_kind == INPUT_JSON:
        assert args == ({"k": "v"},)
    else:
        assert args == ({"file_name": "x.zip", "content": b"PK-bytes"},)


