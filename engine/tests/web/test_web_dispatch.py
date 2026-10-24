"""Việc 3 mục 2, 7, 8 và W7-W9: CORS phát triển, phân tích yêu cầu, ánh xạ nhãn, lỗi 500, không chặn vòng lặp sự kiện."""
from __future__ import annotations

import threading
import time

import pytest

from web_support import FAKE_PORT, TOKEN, auth, fake_routers, json_of, make_client, make_config

DEV_ORIGIN = "http://localhost:5173"


# ---- dev_ui_origin (W6)

@pytest.fixture
def dev_client():
    return make_client(config=make_config(dev_ui_origin=DEV_ORIGIN))[0]


def test_dev_origin_passes_and_gets_cors_headers(dev_client):
    response = dev_client.get("/settings", headers={**auth(), "Origin": DEV_ORIGIN})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == DEV_ORIGIN
    assert response.headers["vary"] == "Origin"


def test_other_origins_are_still_401_when_dev_origin_is_set(dev_client):
    for origin in ("http://localhost:5174", "http://evil.example", "null", "http://127.0.0.1:5173"):
        response = dev_client.get("/settings", headers={**auth(), "Origin": origin})
        assert response.status_code == 401, origin
        assert "access-control-allow-origin" not in response.headers


def test_dev_origin_with_wrong_token_is_401_but_readable_by_that_origin(dev_client):
    response = dev_client.get("/settings", headers={"X-LT-Token": "x", "Origin": DEV_ORIGIN})
    assert response.status_code == 401
    assert response.headers["access-control-allow-origin"] == DEV_ORIGIN


def test_preflight_ok_only_for_dev_origin_and_right_host(dev_client):
    ask = {"Origin": DEV_ORIGIN, "Access-Control-Request-Method": "PUT"}
    ok = dev_client.options("/settings", headers=ask)
    assert ok.status_code == 204 and ok.content == b""
    assert ok.headers["access-control-allow-origin"] == DEV_ORIGIN
    assert ok.headers["access-control-allow-headers"] == "X-LT-Token, Content-Type"
    assert ok.headers["access-control-allow-methods"] == "GET, PUT"
    for headers in ({**ask, "Origin": "http://evil.example"}, {**ask, "Host": "evil.example:1"}, {"Access-Control-Request-Method": "PUT"}):
        assert dev_client.options("/settings", headers=headers).status_code == 401, headers
    unknown = dev_client.options("/not/a/route", headers=ask)
    assert unknown.status_code == 204  # đường lạ: tiền kiểm dùng tập phương thức của bảng
    assert set(unknown.headers["access-control-allow-methods"].split(", ")) == {"GET", "POST", "PUT"}


# ---- W7: phân tích yêu cầu

def test_json_body_is_passed_as_a_dict_and_response_is_json():
    client, routers = make_client()
    response = client.post("/session/start", headers=auth(), json={"a": 1, "text": "xin chào"})
    assert response.status_code == 200 and json_of(response) == {"ok": True}
    assert routers["translate_live"].calls == [("start_session", ({"a": 1, "text": "xin chào"},))]


@pytest.mark.parametrize("body", [b"", b"[]", b'"x"', b"3", b"null", b"{bad", b'{"a": NaN}', b'{"a": Infinity}', b'{"a": -Infinity}',
                                  b"\xff\xfe", b'{"a": 1} trailing'])
def test_bad_json_bodies_are_400_validation(body):
    client, routers = make_client()
    response = client.post("/session/start", headers={**auth(), "Content-Type": "application/json"}, content=body)
    assert response.status_code == 400
    assert json_of(response)["code"] == "ERR_VALIDATION"
    assert routers["translate_live"].calls == []


@pytest.mark.parametrize("content_type", [None, "text/plain", "application/x-www-form-urlencoded", "application/jsonx", "multipart/form-data"])
def test_wrong_content_type_is_400(content_type):
    client, _ = make_client()
    headers = auth() if content_type is None else {**auth(), "Content-Type": content_type}
    response = client.post("/session/start", headers=headers, content=b"{}")
    assert response.status_code == 400 and json_of(response)["code"] == "ERR_VALIDATION"


def test_json_content_type_with_charset_is_accepted():
    client, _ = make_client()
    response = client.post("/session/start", headers={**auth(), "Content-Type": "application/json; charset=utf-8"}, content=b"{}")
    assert response.status_code == 200


def test_body_over_the_limit_is_400_and_at_the_limit_is_accepted():
    client, _ = make_client(config=make_config(json_body_max_bytes=64))
    ok = b'{"a":"' + b"x" * 56 + b'"}'
    assert len(ok) == 64
    assert client.post("/session/start", headers={**auth(), "Content-Type": "application/json"}, content=ok).status_code == 200
    big = client.post("/session/start", headers={**auth(), "Content-Type": "application/json"}, content=ok + b" ")
    assert big.status_code == 400 and json_of(big)["code"] == "ERR_VALIDATION"


def test_input_none_with_a_body_or_query_is_400():
    client, routers = make_client()
    assert client.request("GET", "/settings", headers=auth(), content=b"x").status_code == 400
    assert client.get("/settings", headers=auth(), params={"x": "1"}).status_code == 400
    assert client.post("/packs/verify", headers=auth(), content=b"{}").status_code == 400
    assert client.post("/packs/verify", headers=auth()).status_code == 200
    assert routers["manage_packs"].calls == [("verify_installed", ())]


def test_json_endpoint_with_a_query_string_is_400():
    client, _ = make_client()
    assert client.put("/settings", headers=auth(), params={"x": "1"}, json={}).status_code == 400


def test_get_query_becomes_a_dict_of_strings_and_duplicates_are_400():
    client, routers = make_client()
    assert client.get("/glossary?source_lang=vi&target_lang=en", headers=auth()).status_code == 200
    assert routers["manage_glossary"].calls == [("get_glossary_http", ({"source_lang": "vi", "target_lang": "en"},))]
    assert client.get("/glossary?source_lang=vi&source_lang=en", headers=auth()).status_code == 400
    assert client.get("/glossary?source_lang", headers=auth()).status_code == 400
    assert client.get("/glossary", headers=auth()).status_code == 200  # dict rỗng: Router sẽ đáp 400 thật


# ---- W8: nhãn, thân, lỗi

def test_label_is_the_http_status_and_body_is_utf8_json():
    client, routers = make_client()
    routers["manage_glossary"].script["get_glossary_http"] = (400, {"code": "ERR_VALIDATION", "message": "sai định dạng", "details": None})
    response = client.get("/glossary", headers=auth(), params={"a": "b"})
    assert response.status_code == 400
    assert response.headers["content-type"] == "application/json; charset=utf-8"
    assert "sai định dạng".encode("utf-8") in response.content  # không bị \u escape
    assert json_of(response)["message"] == "sai định dạng"


def test_none_body_is_json_null_and_list_is_a_json_array():
    client, routers = make_client()
    routers["manage_packs"].script["remove_pack"] = (200, None)
    routers["manage_packs"].script["list_installed_http"] = (200, [{"pack_id": "x"}, {"pack_id": "y"}])
    removed = client.post("/packs/remove", headers=auth(), json={"pack_id": "x"})
    assert removed.status_code == 200 and removed.content == b"null"
    listed = client.get("/packs", headers=auth())
    assert json_of(listed) == [{"pack_id": "x"}, {"pack_id": "y"}]


def test_undeclared_label_is_500(capfd):
    client, routers = make_client()
    routers["manage_settings"].script["get_settings"] = (404, {"code": "ERR_NOT_FOUND", "message": "m", "details": None})
    response = client.get("/settings", headers=auth())
    assert response.status_code == 500
    assert json_of(response) == {"code": "ERR_INTERNAL", "message": "internal error", "details": None}


def test_router_exception_is_500_without_leaking_the_message(capfd):
    client, routers = make_client()
    routers["translate_live"].script["start_session"] = ValueError("SECRET-DETAIL phrase")
    response = client.post("/session/start", headers=auth(), json={"source": {"path": "C:/private.wav"}})
    assert response.status_code == 500
    assert json_of(response) == {"code": "ERR_INTERNAL", "message": "internal error", "details": None}
    captured = capfd.readouterr()
    assert "SECRET-DETAIL" not in response.text + captured.out + captured.err
    assert captured.err.strip() == "web_server: ValueError POST /session/start"
    assert "private.wav" not in captured.err


def test_non_serializable_body_is_500():
    client, routers = make_client()
    routers["manage_settings"].script["get_settings"] = (200, {"x": float("nan")})
    assert client.get("/settings", headers=auth()).status_code == 500
    routers["manage_settings"].script["get_settings"] = (200, {"x": object()})
    assert client.get("/settings", headers=auth()).status_code == 500


def test_missing_router_is_refused_at_startup():
    routers = fake_routers()
    del routers["manage_settings"]
    with pytest.raises(ValueError, match="manage_settings"):
        make_client(routers=routers)


# ---- W9: Router chặn không làm đứng yêu cầu khác

def test_a_blocking_start_session_does_not_stall_other_requests():
    from web_support import running_server, raw_request

    routers = fake_routers()
    routers["translate_live"].delays["start_session"] = 2.0
    with running_server(routers) as (server, _):
        slow_done = {}

        def slow():
            slow_done["status"] = raw_request(server.port, "POST", "/session/start",
                                              headers={"X-LT-Token": TOKEN, "Content-Type": "application/json"}, body=b"{}")[0]

        thread = threading.Thread(target=slow)
        thread.start()
        time.sleep(0.4)
        started = time.monotonic()
        status, _, _ = raw_request(server.port, "GET", "/session/current", headers={"X-LT-Token": TOKEN})
        elapsed = time.monotonic() - started
        thread.join()
    assert status == 200 and slow_done["status"] == 200
    assert elapsed < 0.25, f"GET /session/current took {elapsed:.3f}s while start_session was blocking"


def test_chunked_body_over_the_limit_is_400_even_without_content_length():
    import http.client

    from web_support import running_server

    with running_server(config=make_config(json_body_max_bytes=64)) as (server, routers):
        def send(total: int) -> int:
            conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=15)
            try:
                chunks = iter([b'{"a":"', b"x" * (total - 8), b'"}'])
                conn.request("POST", "/session/start", body=chunks, encode_chunked=True,
                             headers={"X-LT-Token": TOKEN, "Content-Type": "application/json"})
                return conn.getresponse().status
            finally:
                conn.close()

        assert send(64) == 200
        assert send(65) == 400
