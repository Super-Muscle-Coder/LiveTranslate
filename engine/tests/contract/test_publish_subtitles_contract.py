"""Đối chiếu publish_subtitles (mức trong tiến trình) với hợp đồng hiện hành (test viết từ 1.3.0). Không cần mô hình."""
from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path

from contract_types import common_types, load_api_contract, load_data_schema, object_keys, shared_values

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "publish_subtitles"))
from ps_support import SESSION_ID, item, make_config, make_router, notice, publish  # noqa: E402

from workflows.publish_subtitles import entities  # noqa: E402
from workflows.publish_subtitles.routers import PublishSubtitlesRouter  # noqa: E402

WORKFLOW_DIR = Path(__file__).resolve().parents[2] / "workflows" / "publish_subtitles"
NOT_A_ROUTER_METHOD = {"subtitle_stream"}  # WebSocket: lớp máy chủ dùng subscribe/unsubscribe (API nội bộ), không phải một phương thức cùng tên
INTERNAL_API = {"subscribe", "unsubscribe", "last_seq"}


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["publish_subtitles"]["endpoints"]


def test_entity_keys_match_contract_object_keys():
    assert list(entities.DISPLAY_ITEM_KEYS) == object_keys("display_item")
    assert list(entities.SESSION_NOTICE_KEYS) == object_keys("session_notice")
    assert list(entities.STREAM_MESSAGE_KEYS) == object_keys("stream_message")


def test_enum_values_match_contract():
    types = common_types()
    assert set(re.findall(r"'(\w+)'", types["notice_code"])) == set(entities.NOTICE_CODES)
    assert set(re.findall(r"kind: ((?:'\w+'(?: \| )?)+)", types["display_item"])[0].replace("'", "").split(" | ")) == set(entities.DISPLAY_KINDS)
    assert set(re.findall(r"level: ((?:'\w+'(?: \| )?)+)", types["session_notice"])[0].replace("'", "").split(" | ")) == set(entities.NOTICE_LEVELS)
    assert {entities.CHANNEL_SUBTITLE, entities.CHANNEL_NOTICE} == {"subtitle", "notice"}
    assert "'subtitle' | 'notice'" in types["stream_message"]


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(PublishSubtitlesRouter, lambda m: inspect.isfunction(m) or isinstance(m, property)) if not n.startswith("_")}
    assert set(endpoints) - NOT_A_ROUTER_METHOD == public - INTERNAL_API
    assert public - INTERNAL_API == {
        "publish_item", "publish_notice", "acknowledge_render", "probe_clock", "wait_for_subscriber", "get_transcript",
    }
    for name, address, input_name in (
        ("publish_item", "publish_display_item", "display_item"), ("publish_notice", "publish_session_notice", "session_notice"),
    ):
        endpoint = endpoints[name]
        assert endpoint["form"] == "in_process" and endpoint["address"] == address
        assert endpoint["called_by"] == ["translate_live"] and endpoint["input"] == [input_name]
        assert endpoint["output"] == {200: {"ref": "none"}}


def test_wait_for_subscriber_matches_the_contract():
    endpoint = _endpoints()["wait_for_subscriber"]
    assert (endpoint["form"], endpoint["address"], endpoint["called_by"], endpoint["input"]) == (
        "in_process", "wait_for_subscriber", ["translate_live"], ["subscriber_wait"])
    assert endpoint["output"] == {200: {"ref": "subscriber_info"}, 503: {"code": "ERR_NOT_READY"}}
    assert list(entities.SUBSCRIBER_WAIT_KEYS) == object_keys("subscriber_wait")
    assert list(entities.SUBSCRIBER_INFO_KEYS) == object_keys("subscriber_info")


def test_ui_facing_endpoints_match_the_contract():
    endpoints = _endpoints()
    for name, form, address, input_name in (
        ("acknowledge_render", "ws_message", "WS-MSG render_ack", "render_ack"),
        ("probe_clock", "http", "POST /clock/probe", "clock_probe"),
        ("subtitle_stream", "websocket", "WS /ws/subtitles", "subscribe_request"),
    ):
        endpoint = endpoints[name]
        assert (endpoint["form"], endpoint["address"], endpoint["called_by"], endpoint["input"]) == (form, address, ["external"], [input_name])
    assert endpoints["acknowledge_render"]["output"] == {200: {"ref": "none"}}
    assert endpoints["probe_clock"]["output"] == {200: {"ref": "clock_probe_reply"}, 400: {"code": "ERR_VALIDATION"}}


def test_entity_keys_of_the_new_types_match_the_contract():
    assert list(entities.RENDER_ACK_KEYS) == object_keys("render_ack")
    assert list(entities.CLOCK_PROBE_KEYS) == object_keys("clock_probe")
    assert list(entities.CLOCK_PROBE_REPLY_KEYS) == object_keys("clock_probe_reply")


def test_config_defaults_are_the_plan_values():
    config = make_config()
    assert (config.history_max, config.subscriber_queue_max) == (2000, 200)


def test_stream_message_has_exactly_the_contract_keys_for_both_channels():
    router, _ = make_router()
    sub = router.subscribe("web-1", 0)
    publish(router, item())
    publish(router, notice())
    for message in sub.drain():
        assert list(message) == object_keys("stream_message")
        body = message["subtitle"] if message["channel"] == "subtitle" else message["notice"]
        assert list(body) == object_keys("display_item" if message["channel"] == "subtitle" else "session_notice")
        other = message["notice"] if message["channel"] == "subtitle" else message["subtitle"]
        assert other is None
    assert isinstance(message["seq"], int) and isinstance(message["engine_wall_ms"], int)


def test_session_id_pattern_follows_formats_id():
    prose = load_data_schema()["clause_a_common"]["formats"]["id"]
    example = re.search(r"ví dụ (s\d{8}T\d{6}-[0-9a-f]{4})", prose).group(1)
    pattern = re.compile(make_config().session_id_pattern)
    assert pattern.fullmatch(example) and pattern.fullmatch(SESSION_ID) and not pattern.fullmatch("s20261020T095300-A1B2")


def test_client_id_pattern_follows_the_contract_note():
    assert "client_id" in common_types()["subscribe_request"]
    pattern = re.compile(make_config().client_id_pattern)
    assert pattern.fullmatch("a" * 64) and pattern.fullmatch("web-1") and not pattern.fullmatch("a" * 65) and not pattern.fullmatch("")


def test_log_events_used_are_declared_with_their_stage():
    names = shared_values()["log_event_names"]["value"]
    assert {"message_sent", "queue_replaced"} <= set(names["publish"])
    assert "ui_rendered" in names["ui"] and "clock_offset_estimated" in names["session"]
    router, log = make_router(subscriber_queue_max=1)
    router.subscribe("slow", 0)
    publish(router, item("source_partial", 1, "a"))
    publish(router, item("source_partial", 1, "ab"))
    seen = {(e["stage"], e["event"]) for e in log.events}
    assert seen == {("publish", "message_sent"), ("publish", "queue_replaced")}


def test_workflow_does_not_import_other_workflows():
    other = re.compile(r"(capture_audio|recognize_speech|translate_text|manage_glossary|manage_packs|translate_live)")
    for path in WORKFLOW_DIR.glob("*.py"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith(("import ", "from ")):
                assert not other.search(line), (path.name, line)


def test_get_transcript_matches_the_contract():
    endpoint = _endpoints()["get_transcript"]
    assert (endpoint["form"], endpoint["address"], endpoint["called_by"], endpoint["input"]) == (
        "http", "GET /subtitles/transcript", ["external"], "none")
    assert endpoint["output"] == {200: {"ref": "session_transcript"}}
    assert list(entities.SESSION_TRANSCRIPT_KEYS) == object_keys("session_transcript")
    router, _ = make_router()
    label, body = router.get_transcript()
    assert label == 200 and list(body) == list(entities.SESSION_TRANSCRIPT_KEYS)
