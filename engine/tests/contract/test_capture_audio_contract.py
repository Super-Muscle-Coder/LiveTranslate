"""Đối chiếu capture_audio với hợp đồng hiện hành (test viết từ 1.0.0) (hình dạng, nhãn, khóa), không cần phần cứng."""
from __future__ import annotations

import inspect
import re
import threading
import time
import tomllib
import wave
from pathlib import Path

import pytest
from contract_types import common_types, load_api_contract, load_data_schema, object_keys, shared_values

from workflows.capture_audio import entities
from workflows.capture_audio.adapters import read_workflow_configs
from workflows.capture_audio.entities import CaptureAudioConfig, DeviceUnavailable
from workflows.capture_audio.routers import CaptureAudioRouter

ENGINE_DIR = Path(__file__).resolve().parents[2]
SESSION_ID = "s20261020T095300-a1b2"
IMPLICIT_LABELS = {401, 500}


def _contract_endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["capture_audio"]["endpoints"]


def _config() -> CaptureAudioConfig:
    with open(ENGINE_DIR / "configs" / "shared_values.toml", "rb") as f:
        boundary = tomllib.load(f)["audio_pcm_format"]
    return CaptureAudioConfig.from_values(boundary, read_workflow_configs())


class _NoDevices:
    def list_input_devices(self):
        return []


class _Log:
    def emit(self, *args, **kwargs):
        pass


def _router(chunks: list, notices: list) -> CaptureAudioRouter:
    return CaptureAudioRouter(_config(), _Log(), chunks.append, notices.append, backend=_NoDevices())


def _wav(tmp_path, seconds=0.1) -> Path:
    path = tmp_path / "c.wav"
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(bytes(int(16000 * seconds) * 2))
    return path


def _file_start(path) -> dict:
    return {
        "session_id": SESSION_ID,
        "source": {"kind": "file", "device_name": None, "host_api": None, "file_path": str(path), "realtime_factor": 1000.0},
    }


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _contract_endpoints()
    public = {n for n, m in inspect.getmembers(CaptureAudioRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"start_capture", "stop_capture"}
    for key, endpoint in endpoints.items():
        assert endpoint["form"] == "in_process" and endpoint["address"] == key
        assert endpoint["called_by"] == ["translate_live"]


def test_entity_keys_match_contract_object_keys():
    assert list(entities.AUDIO_CHUNK_KEYS) == object_keys("audio_chunk")
    assert list(entities.CAPTURE_NOTICE_KEYS) == object_keys("capture_notice")
    assert list(entities.CAPTURE_REPORT_KEYS) == object_keys("capture_report")
    assert list(entities.CAPTURE_START_KEYS) == object_keys("capture_start")
    assert list(entities.CAPTURE_STOP_KEYS) == object_keys("capture_stop")
    assert list(entities.AUDIO_SOURCE_KEYS) == object_keys("audio_source")


def test_config_boundary_values_equal_contract_shared_values():
    config = _config()
    expected = shared_values()["audio_pcm_format"]["value"]
    assert (config.sample_rate_hz, config.channels, config.sample_format, config.chunk_ms) == (
        expected["sample_rate_hz"], expected["channels"], expected["sample_format"], expected["chunk_ms"],
    )


def test_session_id_pattern_accepts_contract_example_and_rejects_variants():
    prose = load_data_schema()["clause_a_common"]["formats"]["id"]
    example = re.search(r"ví dụ (s\d{8}T\d{6}-[0-9a-f]{4})", prose).group(1)
    pattern = re.compile(read_workflow_configs()["session_id_pattern"])
    assert pattern.fullmatch(example) and pattern.fullmatch(SESSION_ID)
    for bad in ("", "s20261020T095300-A1B2", "s20261020T095300-a1b", "20261020T095300-a1b2", "s20261020T095300-a1b2x", "s2026102T095300-a1b2"):
        assert not pattern.fullmatch(bad)


def test_every_returned_label_is_declared_and_bodies_have_contract_shape(tmp_path):
    endpoints = _contract_endpoints()
    error_keys = {"code", "message", "details"}
    chunks, notices = [], []
    router = _router(chunks, notices)

    def declared(key):
        return {label for label in endpoints[key]["output"]} | IMPLICIT_LABELS

    # start: 424 (không có thiết bị), 200, 409
    code, body = router.start_capture({"session_id": SESSION_ID, "source": {
        "kind": "microphone", "device_name": None, "host_api": None, "file_path": None, "realtime_factor": 1.0}})
    assert code == 424 and code in declared("start_capture") and set(body) == error_keys
    assert body["code"] == endpoints["start_capture"]["output"][424]["code"]
    code, body = router.start_capture(_file_start(_wav(tmp_path)))
    assert (code, body) == (200, None) and code in declared("start_capture")
    assert endpoints["start_capture"]["output"][200] == {"ref": "none"}
    code, body = router.start_capture(_file_start(_wav(tmp_path)))
    assert code == 409 and code in declared("start_capture") and set(body) == error_keys
    # stop: 200 rồi 404
    deadline = time.monotonic() + 5
    while not any(n["code"] == "source_ended" for n in notices) and time.monotonic() < deadline:
        time.sleep(0.005)
    code, body = router.stop_capture({"session_id": SESSION_ID})
    assert code == 200 and code in declared("stop_capture") and list(body) == object_keys("capture_report")
    code, body = router.stop_capture({"session_id": SESSION_ID})
    assert code == 404 and code in declared("stop_capture") and set(body) == error_keys
    assert body["code"] == endpoints["stop_capture"]["output"][404]["code"]
    # hình dạng khối và thông báo
    assert chunks and all(list(c) == object_keys("audio_chunk") for c in chunks)
    assert notices and all(list(n) == object_keys("capture_notice") for n in notices)
    allowed_codes = set(re.findall(r"'(\w+)'", common_types()["notice_code"]))
    assert {n["code"] for n in notices} <= allowed_codes
    assert not [t for t in threading.enumerate() if t.name.startswith("capture-")]


def test_error_codes_used_exist_in_contract():
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    from workflows.capture_audio import routers

    assert {routers.ERR_CONFLICT, routers.ERR_NOT_FOUND, routers.ERR_DEVICE_UNAVAILABLE, routers.ERR_INTERNAL} <= codes
