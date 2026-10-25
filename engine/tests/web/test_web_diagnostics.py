"""E-009 Việc 4: hai điểm chẩn đoán qua máy chủ uvicorn thật với Router export_diagnostics thật (ổ đĩa tạm)."""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "export_diagnostics"))
from xd_support import SECRET_WORDS, Rig, line  # noqa: E402

from web_support import TOKEN, fake_routers, raw_request, running_server  # noqa: E402

JSON_HEADERS = {"X-LT-Token": TOKEN, "Content-Type": "application/json"}


@pytest.fixture
def served(tmp_path):
    rig = Rig(tmp_path)
    rig.write_log("s20261025T100000-ab12.jsonl", [line(event="final_emitted", text=SECRET_WORDS), line(event="session_end")])
    routers = fake_routers()
    routers["export_diagnostics"] = rig.router
    with running_server(routers) as (server, _):
        yield server, rig


def export(server, body=b'{"target_path":null}', headers=None):
    return raw_request(server.port, "POST", "/diagnostics/export", headers=headers or JSON_HEADERS, body=body)


def test_export_then_download_with_the_token_in_the_query(served):
    server, rig = served
    status, _, body = export(server)
    bundle = json.loads(body)
    assert status == 200 and set(bundle) == {"zip_path", "size_bytes", "files_included"} and bundle["files_included"] == 2
    name = Path(bundle["zip_path"]).name
    status, headers, content = raw_request(server.port, "GET", f"/diagnostics/download?file_name={name}&token={TOKEN}")
    assert status == 200 and headers["content-type"] == "application/zip"
    assert headers["content-disposition"] == f'attachment; filename="{name}"'
    assert headers["cache-control"] == "no-store" and headers["x-content-type-options"] == "nosniff"
    assert content == Path(bundle["zip_path"]).read_bytes()
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        assert sorted(z.namelist()) == ["logs/s20261025T100000-ab12.jsonl", "settings.json"]
        assert SECRET_WORDS.encode() not in b"".join(z.read(n) for n in z.namelist())
    assert TOKEN.encode() not in content


def test_the_token_never_reaches_the_router_as_a_field(served):
    server, _ = served
    name = Path(json.loads(export(server)[2])["zip_path"]).name
    # token là của cổng kiểm: nếu lọt vào bundle_ref thì Router từ chối trường thừa (400), không phải 200
    assert raw_request(server.port, "GET", f"/diagnostics/download?token={TOKEN}&file_name={name}")[0] == 200


def test_no_token_or_header_token_on_download_is_401(served):
    server, _ = served
    name = Path(json.loads(export(server)[2])["zip_path"]).name
    path = f"/diagnostics/download?file_name={name}"
    assert raw_request(server.port, "GET", path)[0] == 401
    assert raw_request(server.port, "GET", path, headers={"X-LT-Token": TOKEN})[0] == 401
    assert raw_request(server.port, "GET", path + "&token=wrong")[0] == 401
    assert raw_request(server.port, "GET", path + f"&token={TOKEN}&token={TOKEN}")[0] == 401


def test_export_without_token_or_with_the_query_token_is_401(served):
    server, rig = served
    assert export(server, headers={"Content-Type": "application/json"})[0] == 401
    status = raw_request(server.port, "POST", f"/diagnostics/export?token={TOKEN}", headers={"Content-Type": "application/json"}, body=b"{}")[0]
    assert status == 401
    assert rig.bundles() == []


@pytest.mark.parametrize("extra", [{"Origin": "http://evil.example"}, {"Sec-Fetch-Site": "cross-site"}])
def test_foreign_origin_is_blocked_on_both_points(served, extra):
    server, rig = served
    assert export(server, headers={**JSON_HEADERS, **extra})[0] == 401
    status = raw_request(server.port, "GET", f"/diagnostics/download?file_name=x&token={TOKEN}", headers=extra)[0]
    assert status == 401 and rig.bundles() == []


def test_a_foreign_host_header_is_blocked(served):
    server, _ = served
    assert raw_request(server.port, "POST", "/diagnostics/export", headers=JSON_HEADERS, body=b'{"target_path":null}', host="evil.example:80")[0] == 401


def test_target_path_over_http_is_400_and_writes_nothing(served, tmp_path):
    server, rig = served
    outside = tmp_path / "outside.zip"
    status, _, body = export(server, json.dumps({"target_path": str(outside)}).encode())
    assert status == 400 and json.loads(body)["code"] == "ERR_VALIDATION" and "desktop mode" in json.loads(body)["details"]
    assert not outside.exists() and rig.bundles() == []


@pytest.mark.parametrize("name", ["..%2fsettings.json", "..%5csettings.json", "%2e%2e/x.zip", "diagnostics-x.zip", "a%00b.zip"])
def test_hostile_download_names_are_400(served, name):
    server, _ = served
    status, _, body = raw_request(server.port, "GET", f"/diagnostics/download?file_name={name}&token={TOKEN}")
    assert status == 400 and json.loads(body)["code"] == "ERR_VALIDATION"


def test_unknown_but_well_formed_name_is_404_and_extra_query_fields_are_400(served):
    server, _ = served
    good = "diagnostics-20261025T100001-0001.zip"
    status, _, body = raw_request(server.port, "GET", f"/diagnostics/download?file_name={good}&token={TOKEN}")
    assert status == 404 and json.loads(body)["code"] == "ERR_NOT_FOUND"
    assert raw_request(server.port, "GET", f"/diagnostics/download?file_name={good}&x=1&token={TOKEN}")[0] == 400
    assert raw_request(server.port, "GET", f"/diagnostics/download?token={TOKEN}")[0] == 400


def test_export_while_a_session_log_is_still_open_for_writing(served):
    server, rig = served
    path = rig.log_dir / "s20261025T100000-ab12.jsonl"
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(line(event="more") + "\n" + line(event="half")[:20])
        handle.flush()
        status, _, body = export(server)
    assert status == 200
    with zipfile.ZipFile(json.loads(body)["zip_path"]) as z:
        events = [json.loads(r)["event"] for r in z.read("logs/s20261025T100000-ab12.jsonl").decode().splitlines()]
    assert events == ["final_emitted", "session_end", "more"]
