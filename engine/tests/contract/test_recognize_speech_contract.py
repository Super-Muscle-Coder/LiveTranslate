"""Đối chiếu recognize_speech với hợp đồng hiện hành (test viết từ 1.1.0) (hình dạng, nhãn, khóa, tên sự kiện), không cần mô hình."""
from __future__ import annotations

import inspect
import re
import sys
import threading
from pathlib import Path

from contract_types import (
    common_types,
    load_api_contract,
    load_data_schema,
    object_keys,
    shared_values,
)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "recognize_speech"))
from rs_support import SESSION_ID, FakeModel, Harness, audio, begin_payload, chunk_payload, make_config

from workflows.recognize_speech import entities
from workflows.recognize_speech.routers import RecognizeSpeechRouter

WORKFLOW_DIR = Path(__file__).resolve().parents[2] / "workflows" / "recognize_speech"
IMPLICIT_LABELS = {401, 500}
ERROR_KEYS = {"code", "message", "details"}


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["recognize_speech"]["endpoints"]


def test_entity_keys_match_contract_object_keys():
    assert list(entities.AUDIO_CHUNK_KEYS) == object_keys("audio_chunk")
    assert list(entities.RECOGNITION_BEGIN_KEYS) == object_keys("recognition_begin")
    assert list(entities.RECOGNITION_END_KEYS) == object_keys("recognition_end")
    assert list(entities.PACK_RUNTIME_INFO_KEYS) == object_keys("pack_runtime_info")
    assert list(entities.DIRECTION_KEYS) == object_keys("direction")
    assert list(entities.SESSION_TUNING_KEYS) == object_keys("session_tuning")
    assert list(entities.PARTIAL_SEGMENT_KEYS) == object_keys("partial_segment")
    assert list(entities.FINAL_SEGMENT_KEYS) == object_keys("final_segment")
    assert list(entities.RECOGNITION_FAILURE_KEYS) == object_keys("recognition_failure")


def test_enum_values_match_contract():
    types = common_types()
    for name, values in (("pack_kind", entities.PACK_KINDS), ("engine_type", entities.ENGINE_TYPES),
                         ("commit_mode", entities.COMMIT_MODES)):
        assert set(re.findall(r"'(\w+)'", types[name])) == set(values)


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(RecognizeSpeechRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"begin_recognition", "accept_audio", "end_recognition", "set_lane_gate"}
    assert {k: e["address"] for k, e in endpoints.items()} == {
        "begin_recognition": "begin_recognition", "accept_audio": "accept_audio_chunk", "end_recognition": "end_recognition",
        "set_lane_gate": "set_lane_gate",
    }
    for endpoint in endpoints.values():
        assert endpoint["form"] == "in_process"
    assert endpoints["begin_recognition"]["called_by"] == ["translate_live"]
    assert endpoints["accept_audio"]["called_by"] == ["capture_audio"]
    assert endpoints["end_recognition"]["called_by"] == ["translate_live"]
    assert endpoints["set_lane_gate"]["called_by"] == ["translate_live"]


def test_declared_labels_and_error_codes():
    endpoints = _endpoints()
    assert {k: set(e["output"]) for k, e in endpoints.items()} == {
        "begin_recognition": {200, 409, 422, 500}, "accept_audio": {200, 409}, "end_recognition": {200, 404},
        "set_lane_gate": {200, 404, 409},
    }
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    from workflows.recognize_speech import routers

    assert {routers.ERR_CONFLICT, routers.ERR_NOT_FOUND, routers.ERR_PACK_INVALID, routers.ERR_INTERNAL} <= codes
    assert endpoints["begin_recognition"]["output"][409]["code"] == routers.ERR_CONFLICT
    assert endpoints["begin_recognition"]["output"][422]["code"] == routers.ERR_PACK_INVALID
    assert endpoints["end_recognition"]["output"][404]["code"] == routers.ERR_NOT_FOUND
    assert endpoints["set_lane_gate"]["output"][404]["code"] == routers.ERR_NOT_FOUND
    assert endpoints["set_lane_gate"]["output"][409]["code"] == routers.ERR_CONFLICT


def test_sink_targets_exist_in_translate_live_contract():
    translate_live = load_api_contract()["clause_b_engine"]["translate_live"]["endpoints"]
    addresses = {e["address"] for e in translate_live.values()}
    assert {"on_partial_segment", "on_final_segment", "on_recognition_failure"} <= addresses
    by_address = {e["address"]: e for e in translate_live.values()}
    assert by_address["on_partial_segment"]["input"] == ["partial_segment"]
    assert by_address["on_final_segment"]["input"] == ["final_segment"]
    assert by_address["on_recognition_failure"]["input"] == ["recognition_failure"]
    for address in ("on_partial_segment", "on_final_segment", "on_recognition_failure"):
        assert by_address[address]["called_by"] == ["recognize_speech"]


def test_config_boundary_values_equal_contract_shared_values():
    config = make_config()
    expected = shared_values()
    pcm = expected["audio_pcm_format"]["value"]
    assert (config.sample_rate_hz, config.channels, config.sample_format, config.chunk_ms) == (
        pcm["sample_rate_hz"], pcm["channels"], pcm["sample_format"], pcm["chunk_ms"])
    assert config.pack_file_layouts == expected["pack_file_layouts"]["value"]


def test_session_id_pattern_accepts_contract_example_and_rejects_variants():
    prose = load_data_schema()["clause_a_common"]["formats"]["id"]
    example = re.search(r"ví dụ (s\d{8}T\d{6}-[0-9a-f]{4})", prose).group(1)
    pattern = re.compile(make_config().session_id_pattern)
    assert pattern.fullmatch(example) and pattern.fullmatch(SESSION_ID)
    for bad in ("", "s20261020T095300-A1B2", "s20261020T095300-a1b", "s20261020T095300-a1b2x"):
        assert not pattern.fullmatch(bad)


def test_every_returned_label_is_declared_and_outputs_have_contract_shape(tmp_path):
    endpoints = _endpoints()
    h = Harness(tmp_path, script=[(300, 2000)], model=FakeModel(text_fn=lambda s, n: "xin chào"))
    declared = {key: {label for label in e["output"]} | IMPLICIT_LABELS for key, e in endpoints.items()}
    try:
        assert h.router.accept_audio(chunk_payload(0))[0] == 409 and 409 in declared["accept_audio"]
        code, body = h.router.end_recognition({"session_id": SESSION_ID, "lane_id": 1})
        assert code == 404 and code in declared["end_recognition"] and set(body) == ERROR_KEYS
        broken = {**begin_payload(tmp_path), "language": "zz"}
        code, body = h.router.begin_recognition(broken)
        assert code == 422 and code in declared["begin_recognition"] and set(body) == ERROR_KEYS
        assert h.begin(pmin=300, pmax=800) == (200, None) and endpoints["begin_recognition"]["output"][200] == {"ref": "none"}
        code, body = h.begin()
        assert code == 409 and code in declared["begin_recognition"] and set(body) == ERROR_KEYS
        h.feed(audio(4000, [(300, 2000)]))
        assert h.end() == (200, None) and endpoints["end_recognition"]["output"][200] == {"ref": "none"}
    finally:
        h.cleanup()
    assert h.partials and h.finals
    assert all(list(p) == object_keys("partial_segment") for p in h.partials)
    assert all(list(f) == object_keys("final_segment") for f in h.finals)
    assert not [t for t in threading.enumerate() if t.name.startswith("recognize-speech-")]


def test_failure_payload_has_contract_shape(tmp_path):
    h = Harness(tmp_path, model=FakeModel(fail_on_call=1))
    h.vad.fail_on_accept = True
    try:
        h.begin()
        h.router.accept_audio(chunk_payload(0))
        deadline = 100
        while not h.failures and deadline:
            threading.Event().wait(0.02)
            deadline -= 1
    finally:
        h.cleanup()
    assert h.failures and list(h.failures[0]) == object_keys("recognition_failure")


def test_log_events_used_are_declared_with_their_stage(tmp_path):
    names = shared_values()["log_event_names"]["value"]
    h = Harness(tmp_path, script=[(0, 20000)], model=FakeModel(text_fn=lambda s, n: f"w{n % 3}"))
    try:
        h.begin(pmin=300, pmax=800)
        h.feed(audio(22000, [(0, 20000)], quiet_chunks=(270, 540)))
        h.end()
    finally:
        h.cleanup()
    seen = {(e["stage"], e["event"]) for e in h.log.events}
    assert seen >= {("pack", "pack_loaded"), ("vad", "speech_start"), ("vad", "speech_end"), ("vad", "forced_cut"),
                    ("asr", "partial_emitted"), ("asr", "final_emitted"), ("commit", "partial_revised")}
    for stage, event in seen:
        assert event in names[stage], (stage, event)
    assert all(e["session_id"] == SESSION_ID for e in h.log.events)


def test_workflow_imports_no_other_workflow_and_names_no_language_or_model():
    forbidden_imports = re.compile(r"workflows\.(capture_audio|manage_packs|prepare_runtime|inspect_audio_input)")
    forbidden_names = re.compile(r"\"vi\"|\"en\"|zipformer|parakeet|encoder-epoch|int8\.onnx", re.IGNORECASE)
    for path in WORKFLOW_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not forbidden_imports.search(text), path.name
        assert not forbidden_names.search(text), path.name
    assert not re.search(r"from \.\.", "".join(p.read_text(encoding="utf-8") for p in WORKFLOW_DIR.glob("*.py")))
