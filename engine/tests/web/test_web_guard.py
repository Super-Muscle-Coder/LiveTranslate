"""Việc 3 mục 1-3: cổng kiểm Host/Origin/Sec-Fetch-Site/token trên mọi điểm của bảng."""
from __future__ import annotations

import pytest

from cross_cutting.web_server.guard import UNAUTHORIZED_BODY, Guard
from cross_cutting.web_server.routes import ROUTES

from web_support import FAKE_PORT, TOKEN, auth, call_route, json_of, make_client

OWN_ORIGIN = f"http://127.0.0.1:{FAKE_PORT}"
IDS = [route.key for route in ROUTES]

BAD_REQUEST_HEADERS = {
    "wrong token": {"X-LT-Token": "nope"},
    "empty token": {"X-LT-Token": ""},
    "wrong host": {"Host": "evil.example:8765"},
    "wrong host, right name other port": {"Host": "127.0.0.1:8766"},
    "host without port": {"Host": "127.0.0.1"},
    "host localhost other port": {"Host": "localhost:1"},
    "origin evil": {"Origin": "http://evil.example"},
    "origin null": {"Origin": "null"},
    "origin same host other port": {"Origin": "http://127.0.0.1:9999"},
    "origin https": {"Origin": f"https://127.0.0.1:{FAKE_PORT}"},
    "cross-site fetch": {"Sec-Fetch-Site": "cross-site"},
    "cross-site fetch upper": {"Sec-Fetch-Site": "Cross-Site"},
}


@pytest.fixture
def client():
    return make_client()[0]


@pytest.mark.parametrize("route", ROUTES, ids=IDS)
def test_missing_token_is_401(client, route):
    response = client.request(route.method, route.path)
    assert response.status_code == 401
    assert json_of(response)["code"] == "ERR_UNAUTHORIZED"


@pytest.mark.parametrize("route", ROUTES, ids=IDS)
@pytest.mark.parametrize("name", BAD_REQUEST_HEADERS)
def test_each_bad_header_is_401_on_every_route(client, route, name):
    headers = BAD_REQUEST_HEADERS[name]
    extra = {k: v for k, v in headers.items() if k != "X-LT-Token"}
    token = headers.get("X-LT-Token", TOKEN)
    response = call_route(client, route, token=token, **extra)
    assert response.status_code == 401, name
    assert response.content == UNAUTHORIZED_BODY


@pytest.mark.parametrize("route", ROUTES, ids=IDS)
def test_token_channel_is_the_header_for_http_forms_and_the_query_for_downloads(client, route):
    in_query = client.request(route.method, route.path, params={"token": TOKEN})
    in_header = client.request(route.method, route.path, headers=auth())
    if route.form == "http_download":
        assert in_header.status_code == 401
        assert in_query.status_code != 401
    else:
        assert in_query.status_code == 401


@pytest.mark.parametrize("route", ROUTES, ids=IDS)
def test_correct_token_host_and_origin_pass(client, route):
    for extra in ({}, {"Origin": OWN_ORIGIN}, {"Origin": f"http://localhost:{FAKE_PORT}"}, {"Sec-Fetch-Site": "same-origin"},
                  {"Sec-Fetch-Site": "same-site"}, {"Sec-Fetch-Site": "none"}):
        assert call_route(client, route, **extra).status_code == 200, extra


def test_all_401_bodies_are_identical_whatever_the_cause(client):
    route = next(r for r in ROUTES if r.key == "GET /settings")
    bodies = {client.get(route.path).content}
    for headers in BAD_REQUEST_HEADERS.values():
        bodies.add(client.get(route.path, headers={**auth(), **headers}).content)
    assert bodies == {UNAUTHORIZED_BODY}


def test_host_is_case_insensitive_and_localhost_is_allowed(client):
    assert client.get("/settings", headers={**auth(), "Host": f"LOCALHOST:{FAKE_PORT}"}).status_code == 200


def test_unknown_path_and_wrong_method_are_401_before_404(client):
    assert client.post("/nope").status_code == 401
    assert client.get("/session/start").status_code == 401


def test_unknown_path_and_wrong_method_are_404_after_the_guard(client):
    assert client.post("/nope", headers=auth()).status_code == 404
    assert client.get("/session/start", headers=auth()).status_code == 404
    assert client.delete("/settings", headers=auth()).status_code == 404
    body = json_of(client.post("/nope", headers=auth()))
    assert body == {"code": "ERR_NOT_FOUND", "message": "not found", "details": None}


def test_docs_openapi_are_404_not_fastapi_pages(client):
    for path in ("/docs", "/redoc", "/openapi.json"):
        for headers in ({}, auth()):
            response = client.get(path, headers=headers)
            assert response.status_code == 404, path
            assert b"swagger" not in response.content.lower() and b"openapi" not in response.content.lower()


def test_security_headers_on_every_kind_of_response(client):
    for response in (client.get("/settings"), client.get("/settings", headers=auth()), client.get("/nope.js"),
                     client.get("/"), client.post("/nope", headers=auth())):
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert "access-control-allow-origin" not in response.headers


def test_no_cors_headers_without_dev_origin(client):
    response = client.get("/settings", headers={**auth(), "Origin": OWN_ORIGIN})
    assert "access-control-allow-origin" not in response.headers
    preflight = client.options("/settings", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert preflight.status_code == 401


# ---- đơn vị: token tải về (E-009 sẽ dùng), WebSocket (E-007b sẽ dùng)

def _guard(**kwargs) -> Guard:
    return Guard(TOKEN, FAKE_PORT, kwargs.pop("dev", ""), kwargs.pop("download", frozenset()), **kwargs)


def test_download_form_takes_the_token_from_the_query_only():
    guard = _guard(download=frozenset({"/dl"}))
    headers = {"host": f"127.0.0.1:{FAKE_PORT}"}
    assert guard.check_full(headers, "/dl", f"token={TOKEN}&x=1".encode())
    assert not guard.check_full({**headers, "x-lt-token": TOKEN}, "/dl", b"")
    assert not guard.check_full(headers, "/dl", b"token=wrong")
    assert not guard.check_full(headers, "/dl", f"token={TOKEN}&token={TOKEN}".encode())
    assert not guard.check_full({**headers, "host": "evil:1"}, "/dl", f"token={TOKEN}".encode())
    assert not guard.check_full(headers, "/other", f"token={TOKEN}".encode())


def test_websocket_checks_host_origin_and_query_token_before_accepting():
    guard = _guard()
    headers = {"host": f"127.0.0.1:{FAKE_PORT}", "origin": OWN_ORIGIN}
    query = f"token={TOKEN}".encode()
    assert guard.check_websocket(headers, query)
    assert not guard.check_websocket(headers, b"")
    assert not guard.check_websocket(headers, b"token=x")
    assert not guard.check_websocket({**headers, "host": "evil:1"}, query)
    assert not guard.check_websocket({**headers, "origin": "http://evil.example"}, query)
    assert not guard.check_websocket({**headers, "sec-fetch-site": "cross-site"}, query)
    assert not guard.check_websocket({**headers, "x-lt-token": TOKEN}, b"")


def test_non_ascii_token_header_does_not_crash():
    guard = _guard()
    assert not guard.check_full({"host": f"127.0.0.1:{FAKE_PORT}", "x-lt-token": "tok\xe9n"}, "/settings", b"")
