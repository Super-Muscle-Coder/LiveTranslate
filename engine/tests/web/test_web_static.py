"""Việc 3 mục 6: trang tĩnh. Không bao giờ đọc ngoài thư mục; chỉ kiểm Host."""
from __future__ import annotations

import os

import pytest

from cross_cutting.web_server.static import DIAGNOSTIC_PAGE, StaticSite

from web_support import FAKE_PORT, auth, make_client, make_config, raw_request, running_server

SECRET = "OUTSIDE-SECRET-CONTENT"


@pytest.fixture
def site(tmp_path):
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><title>UI</title>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("export const x = 1;", encoding="utf-8")
    (dist / "assets" / "app.css").write_text("body{}", encoding="utf-8")
    (tmp_path / "secret.txt").write_text(SECRET, encoding="utf-8")
    (dist / "sub").mkdir()
    return dist


def _client(dist):
    return make_client(config=make_config(ui_dist_dir=str(dist)))[0]


def test_without_dist_dir_the_diagnostic_page_is_served_for_spa_paths(tmp_path):
    client = make_client(config=make_config(ui_dist_dir=str(tmp_path / "missing")))[0]
    for path in ("/", "/settings-page", "/a/b"):
        response = client.get(path)
        assert response.status_code == 200 and response.headers["content-type"] == "text/html; charset=utf-8"
        assert response.text == DIAGNOSTIC_PAGE.format(port=FAKE_PORT)
        assert "UI chưa biên dịch" in response.text and f"http://127.0.0.1:{FAKE_PORT}" in response.text
        assert "<script" not in response.text.lower()
    assert client.get("/app.js").status_code == 404


def test_dist_without_index_html_is_the_diagnostic_page(tmp_path):
    (tmp_path / "dist").mkdir()
    assert "UI chưa biên dịch" in _client(tmp_path / "dist").get("/").text


def test_index_and_assets_are_served_with_types_and_csp(site):
    client = _client(site)
    index = client.get("/")
    assert index.status_code == 200 and "<title>UI</title>" in index.text
    csp = index.headers["content-security-policy"]
    assert csp == (f"default-src 'self'; connect-src 'self' ws://127.0.0.1:{FAKE_PORT} ws://localhost:{FAKE_PORT}; "
                   "frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
    assert client.get("/assets/app.js").headers["content-type"].startswith("text/javascript")
    assert client.get("/assets/app.css").headers["content-type"].startswith("text/css")
    assert client.get("/assets/app.js").text == "export const x = 1;"


def test_spa_fallback_only_without_extension_otherwise_404(site):
    client = _client(site)
    assert "<title>UI</title>" in client.get("/some/route").text
    assert "<title>UI</title>" in client.get("/sub").text  # thư mục: không liệt kê, trả index
    missing = client.get("/assets/missing.js")
    assert missing.status_code == 404 and missing.json()["code"] == "ERR_NOT_FOUND"


def test_static_needs_only_the_host_not_a_token(site):
    client = _client(site)
    assert client.get("/").status_code == 200
    assert client.get("/", headers={"Host": "evil.example:8765"}).status_code == 401
    assert client.get("/", headers={"Host": f"127.0.0.1:{FAKE_PORT + 1}"}).status_code == 401


def test_static_ignores_non_get_methods(site):
    client = _client(site)
    assert client.post("/", headers=auth()).status_code == 404
    assert client.post("/").status_code == 401


@pytest.mark.parametrize("path", [
    "/../secret.txt", "/%2e%2e/secret.txt", "/%2E%2E/secret.txt", "/assets/../../secret.txt", "/..%5csecret.txt",
    "/..%5Csecret.txt", "/assets/..%5c..%5csecret.txt", "/%2e%2e%2fsecret.txt", "/C:/Windows/win.ini", "/C:\\Windows\\win.ini",
    "//secret.txt", "/assets/app.js:stream", "/./index.html", "/..", "/assets/%00", "/..%2f..%2fsecret.txt",
])
def test_escaping_paths_never_read_outside_the_directory(site, path):
    response = _client(site).get(path)
    assert SECRET not in response.text and "[fonts]" not in response.text.lower()
    assert response.status_code in (200, 404, 401)


def test_escaping_paths_over_a_real_socket(site):
    with running_server(config=make_config(ui_dist_dir=str(site))) as (server, _):
        for raw in ("/../secret.txt", "/%2e%2e/secret.txt", "/..%5csecret.txt", "/assets/../../secret.txt", "/%2e%2e%5csecret.txt"):
            status, _headers, body = raw_request(server.port, "GET", raw)
            assert SECRET.encode() not in body, raw
            assert status in (200, 404), raw


def test_static_site_unit_rejects_unsafe_and_reserved(site):
    static = StaticSite(str(site), FAKE_PORT)
    for path in ("/docs", "/redoc", "/openapi.json", "/../secret.txt", "/a\\b", "/x:y"):
        assert static.respond(path) is None, path
    assert static.respond("/index.html").status == 200


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="no symlinks")
def test_symlink_pointing_outside_is_not_followed(site, tmp_path):
    link = site / "assets" / "link.txt"
    try:
        os.symlink(tmp_path / "secret.txt", link)
    except (OSError, NotImplementedError):
        pytest.skip("cannot create a symlink on this system")
    response = _client(site).get("/assets/link.txt")
    assert response.status_code == 404 and SECRET not in response.text
