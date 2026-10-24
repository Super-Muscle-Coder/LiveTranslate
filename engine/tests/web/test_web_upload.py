"""W17: POST /packs/upload — multipart/form-data với đúng hai phần file_name và content."""
from __future__ import annotations

import pytest

from web_support import BOUNDARY, auth, json_of, make_client, make_config, multipart

CONTENT = bytes(range(256)) * 40


def _post(client, body: bytes, content_type: str):
    return client.post("/packs/upload", headers={**auth(), "Content-Type": content_type}, content=body)


def test_valid_upload_reaches_the_router_as_file_name_and_bytes():
    client, routers = make_client()
    body, content_type = multipart("gói-vi.zip", CONTENT)
    response = _post(client, body, content_type)
    assert response.status_code == 200
    assert routers["manage_packs"].calls == [("import_pack_upload", ({"file_name": "gói-vi.zip", "content": CONTENT},))]


def test_original_filename_of_the_content_part_is_ignored():
    client, routers = make_client()
    body, content_type = multipart("real.zip", b"PK")
    assert b'filename="ignored.zip"' in body
    _post(client, body, content_type)
    assert routers["manage_packs"].calls[0][1][0]["file_name"] == "real.zip"


def test_content_with_crlf_and_boundary_lookalikes_survives():
    client, routers = make_client()
    tricky = b"\r\n--" + BOUNDARY.encode()[:-3] + b"\r\n\r\nline\r\n--"
    body, content_type = multipart("a.zip", tricky)
    _post(client, body, content_type)
    assert routers["manage_packs"].calls[0][1][0]["content"] == tricky


@pytest.mark.parametrize("name,file_name,content,extra", [
    ("missing file_name", None, b"x", ()),
    ("missing content", "a.zip", None, ()),
    ("extra part", "a.zip", b"x", (("other", b"y"),)),
    ("only extra", None, None, (("other", b"y"),)),
])
def test_missing_or_extra_parts_are_400(name, file_name, content, extra):
    client, routers = make_client()
    body, content_type = multipart(file_name, content, extra_parts=extra)
    response = _post(client, body, content_type)
    assert response.status_code == 400, name
    assert json_of(response)["code"] == "ERR_VALIDATION"
    assert routers["manage_packs"].calls == []


def test_duplicate_parts_are_400():
    client, routers = make_client()
    one, content_type = multipart("a.zip", b"x")
    extra_name = (f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="file_name"\r\n\r\nb.zip\r\n').encode()
    body = one.replace(f"--{BOUNDARY}--\r\n".encode(), extra_name + f"--{BOUNDARY}--\r\n".encode())
    assert _post(client, body, content_type).status_code == 400
    assert routers["manage_packs"].calls == []


def test_truncated_body_and_garbage_are_400():
    client, routers = make_client()
    body, content_type = multipart("a.zip", b"x" * 100)
    assert _post(client, body[:-30], content_type).status_code == 400
    assert _post(client, b"not multipart at all", content_type).status_code == 400
    assert _post(client, b"", content_type).status_code == 400
    assert routers["manage_packs"].calls == []


@pytest.mark.parametrize("content_type", ["application/json", "multipart/form-data", "multipart/mixed; boundary=x", "text/plain"])
def test_wrong_or_boundaryless_content_type_is_400(content_type):
    client, _ = make_client()
    body, _ = multipart("a.zip", b"x")
    assert _post(client, body, content_type).status_code == 400


def test_non_utf8_file_name_is_400():
    client, routers = make_client()
    body, content_type = multipart("a.zip", b"x")
    body = body.replace(b"\r\n\r\na.zip\r\n", b"\r\n\r\n\xff\xfe.zip\r\n")
    assert _post(client, body, content_type).status_code == 400
    assert routers["manage_packs"].calls == []


def test_oversized_content_is_400_by_stream_and_by_declared_length():
    client, routers = make_client(config=make_config(upload_max_mb=1))
    limit = 1024 * 1024
    at_limit, content_type = multipart("a.zip", b"z" * limit)
    assert _post(client, at_limit, content_type).status_code == 200
    over, content_type = multipart("a.zip", b"z" * (limit + 1))
    assert _post(client, over, content_type).status_code == 400
    huge, content_type = multipart("a.zip", b"z" * (limit + 2 * 1024 * 1024))
    assert _post(client, huge, content_type).status_code == 400
    assert len(routers["manage_packs"].calls) == 1


def test_oversized_file_name_part_is_400():
    client, _ = make_client()
    body, content_type = multipart("n" * 5000 + ".zip", b"x")
    assert _post(client, body, content_type).status_code == 400


def test_upload_needs_the_token():
    client, routers = make_client()
    body, content_type = multipart("a.zip", b"x")
    assert client.post("/packs/upload", headers={"Content-Type": content_type}, content=body).status_code == 401
    assert client.post(f"/packs/upload?token=x", headers={"Content-Type": content_type}, content=body).status_code == 401
    assert routers["manage_packs"].calls == []
