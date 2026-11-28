"""Đối chiếu translate_live với hợp đồng hiện hành (test viết từ 2.0.0) (hình dạng, nhãn, khóa, tên sự kiện). Không cần mô hình."""
from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path

from contract_types import (
    common_types,
    load_api_contract,
    load_data_schema,
    object_keys,
    shared_values,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "translate_live"))
from tl_support import (  # noqa: E402
    OTHER_SESSION_ID,
    SESSION_ID,
    Harness,
    capture_notice,
    file_request,
    final,
    partial,
    session_request,
    shared_toml,
)

from workflows.translate_live import entities  # noqa: E402
from workflows.translate_live.routers import TranslateLiveRouter  # noqa: E402

WORKFLOW_DIR = Path(__file__).resolve().parents[2] / "workflows" / "translate_live"
IMPLICIT_LABELS = {401, 500}
ERROR_KEYS = {"code", "message", "details"}
NOT_IN_THIS_SESSION: set = set()  # run_calibration có từ E-008


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["translate_live"]["endpoints"]


def test_entity_keys_match_contract_object_keys():
    pairs = {
        "DIRECTION_KEYS": "direction", "AUDIO_SOURCE_KEYS": "audio_source", "SESSION_TUNING_KEYS": "session_tuning",
        "SESSION_REQUEST_KEYS": "session_request", "FILE_SESSION_REQUEST_KEYS": "file_session_request",
        "SESSION_REF_KEYS": "session_ref", "MACHINE_PROFILE_KEYS": "machine_profile",
        "PARTIAL_SEGMENT_KEYS": "partial_segment", "FINAL_SEGMENT_KEYS": "final_segment",
        "RECOGNITION_FAILURE_KEYS": "recognition_failure", "CAPTURE_NOTICE_KEYS": "capture_notice",
        "CAPTURE_REPORT_KEYS": "capture_report", "TRANSLATED_SEGMENT_KEYS": "translated_segment",
        "PACK_ROUTE_KEYS": "pack_route", "ROUTE_HOP_KEYS": "route_hop", "PACK_RUNTIME_INFO_KEYS": "pack_runtime_info",
        "SESSION_STARTED_KEYS": "session_started", "SESSION_SUMMARY_KEYS": "session_summary",
        "LANE_REQUEST_KEYS": "lane_request", "LANE_INFO_KEYS": "lane_info", "LANE_GATE_KEYS": "lane_gate",
        "LANE_SWITCH_REQUEST_KEYS": "lane_switch_request", "LANE_SWITCH_RESULT_KEYS": "lane_switch_result",
        "WEB_REPLAY_ORDER_KEYS": "web_replay_order", "SUBSCRIBER_WAIT_KEYS": "subscriber_wait",
        "SUBSCRIBER_INFO_KEYS": "subscriber_info", "PACKS_IN_USE_KEYS": "packs_in_use",
        "TEXT_TRANSLATION_ORDER_KEYS": "text_translation_order", "TEXT_TRANSLATION_ITEM_KEYS": "text_translation_item",
        "TEXT_TRANSLATION_RESULT_KEYS": "text_translation_result", "TEXT_TRANSLATION_SUMMARY_KEYS": "text_translation_summary",
    }
    for constant, type_name in pairs.items():
        assert list(getattr(entities, constant)) == object_keys(type_name), constant


def test_request_types_have_the_key_counts_of_the_contract():
    # Plan E-006 nói file_session_request 5 khóa và machine_profile 8 khóa; hợp đồng (đứng trên plan) có 4 và 7.
    assert len(object_keys("file_session_request")) == 4 and len(object_keys("machine_profile")) == 7
    assert list(entities.FILE_SESSION_REQUEST_KEYS) == ["source", "direction", "log_text", "tuning"]


def test_measurement_keys_match_the_machine_profile_measurements_object():
    text = common_types()["machine_profile"]
    body = re.search(r"measurements: object \{([^}]*)\}", text).group(1)
    assert [k.split(":")[0].strip() for k in body.split(",")] == list(entities.MEASUREMENT_KEYS)


def test_enum_values_match_contract():
    types = common_types()
    for name, values in (("notice_code", entities.NOTICE_CODES), ("tier_name", entities.TIER_NAMES), ("advice_code", entities.ADVICE_CODES)):
        assert set(re.findall(r"'(\w+)'", types[name])) == set(values), name
    assert set(re.findall(r"'(\w+)'", types["session_summary"].split("ended_reason:")[1].split(",")[0])) == {
        entities.ENDED_USER_STOP, entities.ENDED_SOURCE, entities.ENDED_ERROR}
    assert "'calibration' | 'manual'" in types["machine_profile"] and set(entities.TIER_SOURCES) == {"calibration", "manual"}
    assert set(entities.CAPTURE_NOTICE_LEVELS.values()) <= {"info", "warn"}
    assert set(entities.CAPTURE_NOTICE_LEVELS) <= set(entities.NOTICE_CODES)


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(TranslateLiveRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) - NOT_IN_THIS_SESSION == public
    assert {k: (e["form"], e["address"]) for k, e in endpoints.items()} == {
        "get_session_state": ("http", "GET /session/current"), "start_session": ("http", "POST /session/start"),
        "stop_session": ("http", "POST /session/stop"), "set_active_lane": ("http", "POST /session/lane"), "run_file_session": ("cli", "engine replay"),
        "run_web_file_session": ("cli", "engine replay-web"), "run_text_translation": ("cli", "engine translate-text"), "get_packs_in_use": ("in_process", "get_packs_in_use"),
        "run_calibration": ("in_process", "run_calibration"), "apply_profile": ("in_process", "apply_machine_profile"),
        "on_partial_segment": ("in_process", "on_partial_segment"), "on_final_segment": ("in_process", "on_final_segment"),
        "on_capture_notice": ("in_process", "on_capture_notice"), "on_recognition_failure": ("in_process", "on_recognition_failure"),
    }
    assert {k: e["called_by"] for k, e in endpoints.items() if k in public} == {
        "get_session_state": ["external"], "start_session": ["external"], "stop_session": ["external"],
        "set_active_lane": ["external"], "run_file_session": ["run_replay"], "run_web_file_session": ["run_replay"], "run_text_translation": ["run_text_eval"], "get_packs_in_use": ["manage_packs"],
        "run_calibration": ["assess_machine"], "apply_profile": ["assess_machine"],
        "on_partial_segment": ["recognize_speech"],
        "on_final_segment": ["recognize_speech"], "on_capture_notice": ["capture_audio"],
        "on_recognition_failure": ["recognize_speech"],
    }
    assert {k: e["input"] for k, e in endpoints.items() if k in public} == {
        "get_session_state": "none", "start_session": ["session_request"], "stop_session": ["session_ref"],
        "set_active_lane": ["lane_switch_request"], "run_file_session": ["file_session_request"], "run_web_file_session": ["web_replay_order"], "run_text_translation": ["text_translation_order"], "get_packs_in_use": "none",
        "run_calibration": ["calibration_request"],
        "apply_profile": ["machine_profile"], "on_partial_segment": ["partial_segment"], "on_final_segment": ["final_segment"],
        "on_capture_notice": ["capture_notice"], "on_recognition_failure": ["recognition_failure"],
    }


def test_declared_labels_and_error_codes():
    endpoints = _endpoints()
    assert {k: set(e["output"]) for k, e in endpoints.items() if k not in NOT_IN_THIS_SESSION} == {
        "get_session_state": {200}, "start_session": {200, 400, 404, 409, 422, 424, 503},
        "stop_session": {200, 400, 404}, "set_active_lane": {200, 400, 404, 409}, "run_file_session": {200, 400, 404, 422, 424}, "apply_profile": {200, 400},
        "run_web_file_session": {200, 400, 404, 422, 424, 503}, "run_text_translation": {200, 400, 404, 422}, "get_packs_in_use": {200},
        "run_calibration": {200, 404, 409, 422}, "on_partial_segment": {200, 409}, "on_final_segment": {200, 409}, "on_capture_notice": {200, 409},
        "on_recognition_failure": {200, 409},
    }
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    from workflows.translate_live import routers

    assert {routers.ERR_VALIDATION, routers.ERR_NOT_FOUND, routers.ERR_CONFLICT, routers.ERR_NOT_READY, routers.ERR_INTERNAL} <= codes
    out = endpoints["start_session"]["output"]
    assert out[400]["code"] == routers.ERR_VALIDATION and out[409]["code"] == routers.ERR_CONFLICT
    assert out[503]["code"] == routers.ERR_NOT_READY and out[404]["code"] == "ERR_PACK_MISSING"
    assert endpoints["stop_session"]["output"][404]["code"] == routers.ERR_NOT_FOUND
    lane_out = endpoints["set_active_lane"]["output"]
    assert lane_out[400]["code"] == routers.ERR_VALIDATION and lane_out[404]["code"] == routers.ERR_NOT_FOUND
    assert lane_out[409]["code"] == routers.ERR_CONFLICT and lane_out[200] == {"ref": "lane_switch_result"}
    assert endpoints["on_final_segment"]["output"][409]["code"] == routers.ERR_CONFLICT
    assert endpoints["get_session_state"]["output"][200] == {"ref": "session_state"}
    assert endpoints["start_session"]["output"][200] == {"ref": "session_started"}
    assert endpoints["run_file_session"]["output"][200] == {"ref": "session_summary"}
    text_out = endpoints["run_text_translation"]["output"]
    assert text_out[200] == {"ref": "text_translation_summary"} and text_out[400]["code"] == routers.ERR_VALIDATION
    assert text_out[404]["code"] == routers.ERR_PACK_MISSING and text_out[422]["code"] == routers.ERR_PACK_INVALID


def test_config_boundary_values_equal_contract_shared_values():
    config = Harness().config
    assert config.chunk_ms == shared_values()["audio_pcm_format"]["value"]["chunk_ms"] == shared_toml()["audio_pcm_format"]["chunk_ms"]


def test_session_id_pattern_accepts_contract_example_and_rejects_variants():
    prose = load_data_schema()["clause_a_common"]["formats"]["id"]
    example = re.search(r"ví dụ (s\d{8}T\d{6}-[0-9a-f]{4})", prose).group(1)
    pattern = re.compile(Harness().config.session_id_pattern)
    assert pattern.fullmatch(example) and pattern.fullmatch(SESSION_ID) and pattern.fullmatch(OTHER_SESSION_ID)
    for bad in ("", "s20261020T095300-A1B2", "s20261020T095300-a1b", "s20261020T095300-a1b2x"):
        assert not pattern.fullmatch(bad)


def test_the_real_session_id_source_follows_formats_id():
    from workflows.translate_live.adapters import SessionIdSource, SystemClock

    pattern = re.compile(Harness().config.session_id_pattern)
    ids = {SessionIdSource(SystemClock()).new() for _ in range(50)}
    assert all(pattern.fullmatch(i) for i in ids) and len(ids) > 1


def test_every_returned_label_is_declared_and_outputs_have_contract_shape():
    endpoints = _endpoints()
    declared = {key: set(e["output"]) | IMPLICIT_LABELS for key, e in endpoints.items()}
    h = Harness()
    label, body = h.router.get_session_state()
    assert label in declared["get_session_state"] and list(body) == object_keys("session_state")
    label, body = h.start()
    assert label == 503 and label in declared["start_session"] and set(body) == ERROR_KEYS
    label, body = h.router.apply_profile({})
    assert label == 400 and label in declared["apply_profile"] and set(body) == ERROR_KEYS
    h.ready()
    label, body = h.router.start_session({**session_request(), "extra": 1})
    assert label == 400 and set(body) == ERROR_KEYS
    label, started = h.start()
    assert label == 200 and list(started) == object_keys("session_started")
    for lane in started["lanes"]:
        assert list(lane) == object_keys("lane_info")
    assert h.router.get_session_state()[1] == {"active": True, "current": started}
    label, body = h.start()
    assert label == 409 and label in declared["start_session"] and set(body) == ERROR_KEYS
    label, body = h.router.on_final_segment(final(OTHER_SESSION_ID))
    assert label == 409 and label in declared["on_final_segment"] and set(body) == ERROR_KEYS
    assert h.router.on_partial_segment(partial(SESSION_ID)) == (200, None)
    label, body = h.stop(OTHER_SESSION_ID)
    assert label == 404 and label in declared["stop_session"] and set(body) == ERROR_KEYS
    assert h.router.stop_session({})[0] == 400
    label, summary = h.stop()
    assert label == 200 and list(summary) == object_keys("session_summary")
    label, body = h.router.run_file_session({})
    assert label == 400 and label in declared["run_file_session"] and set(body) == ERROR_KEYS


def test_stream_items_and_notices_have_contract_shape():
    h = Harness()
    h.ready()
    h.start_ok()
    h.router.on_partial_segment(partial(SESSION_ID))
    h.router.on_final_segment(final(SESSION_ID))
    h.router.on_capture_notice(capture_notice(SESSION_ID, "mic_lost"))
    h.stop()
    assert h.ports.items and h.ports.notices
    for item in h.ports.items:
        assert list(item) == object_keys("display_item")
    for notice in h.ports.notices:
        assert list(notice) == object_keys("session_notice")
        assert notice["code"] in entities.NOTICE_CODES
    for call in h.ports.payloads["begin_recognition"]:
        assert list(call) == object_keys("recognition_begin")
    for call in h.ports.payloads["begin_translation"]:
        assert list(call) == object_keys("translation_begin")
    for call in h.ports.payloads["translate_sentence"]:
        assert list(call) == object_keys("translation_request")
    for call in h.ports.payloads["start_capture"]:
        assert list(call) == object_keys("capture_start")
    for name, type_name in (("stop_capture", "capture_stop"), ("end_recognition", "recognition_end"), ("end_translation", "translation_end")):
        assert all(list(c) == object_keys(type_name) for c in h.ports.payloads[name]), name
    assert list(h.ports.payloads["resolve_route"][0]) == object_keys("direction")


def test_log_events_used_are_declared_with_their_stage():
    names = shared_values()["log_event_names"]["value"]
    assert {"session_start", "session_end", "session_error"} <= set(names["session"])
    h = Harness()
    h.ready()
    h.start_ok()
    h.stop()
    seen = {(e["stage"], e["event"]) for e in h.log.events}
    assert seen == {("session", "session_start"), ("session", "session_end")}
    for stage, event in seen:
        assert event in names[stage]


def test_workflow_does_not_import_other_workflows():
    pattern = re.compile(r"(from|import)\s+workflows\.(?!translate_live)")
    for path in WORKFLOW_DIR.glob("*.py"):
        assert not pattern.search(path.read_text(encoding="utf-8")), path.name
    other = re.compile(r"(capture_audio|recognize_speech|translate_text|manage_glossary|manage_packs|publish_subtitles)")
    for path in WORKFLOW_DIR.glob("*.py"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith(("import ", "from ")):
                assert not other.search(line), (path.name, line)


def test_file_session_request_example_is_accepted_by_the_shape_check():
    h = Harness()
    request = file_request()
    assert list(request) == object_keys("file_session_request")
    h.ports.overrides["resolve_route"] = lambda payload: (404, {"code": "ERR_PACK_MISSING", "message": "x", "details": None})
    assert h.router.run_file_session(request)[0] == 404
