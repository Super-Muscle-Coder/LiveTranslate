"""E-012: GET /subtitles/transcript qua máy chủ web với Router publish_subtitles thật (thân đúng hình dạng, cổng kiểm token/Host/Origin)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "publish_subtitles"))
from ps_support import SESSION_ID, item, make_router, notice, publish  # noqa: E402
from web_support import TOKEN, auth, fake_routers, json_of, make_client  # noqa: E402

from workflows.publish_subtitles.entities import SESSION_TRANSCRIPT_KEYS  # noqa: E402

PATH = "/subtitles/transcript"


def _client():
    router, log = make_router()
    routers = fake_routers()
    routers["publish_subtitles"] = router
    client, _ = make_client(routers)
    return client, router, log


def test_returns_exactly_the_contract_fields_with_finals_and_translations_only():
    client, router, _ = _client()
    publish(router, notice())
    publish(router, item("source_partial", 1, "x"))
    publish(router, item("source_final", 1, "xin chào"))
    publish(router, item("translation", 1, "hello", language="en"))
    response = client.get(PATH, headers=auth())
    assert response.status_code == 200
    body = json_of(response)
    assert list(body) == list(SESSION_TRANSCRIPT_KEYS)
    assert body["session_id"] == SESSION_ID and body["last_seq"] == 4 and body["truncated"] is False
    assert [m["subtitle"]["kind"] for m in body["messages"]] == ["source_final", "translation"]
    assert all(set(m) == {"seq", "channel", "engine_wall_ms", "subtitle", "notice"} for m in body["messages"])


def test_missing_or_wrong_token_is_401_and_hostile_host_or_origin_is_refused():
    client, router, _ = _client()
    publish(router, item("source_final", 1, "bí mật"))
    assert client.get(PATH).status_code == 401
    assert client.get(PATH, headers=auth("wrong")).status_code == 401
    assert client.get(PATH, headers={**auth(), "Origin": "http://evil.example"}).status_code == 401
    assert client.get(PATH, headers={**auth(), "Host": "evil.example"}).status_code == 401
    assert client.get(PATH + f"?token={TOKEN}", headers=auth()).status_code in (400, 401)  # query lạ không được nhận
