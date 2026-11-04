"""R1-R4, R12, R13 qua Routers: hình dạng đầu vào, 409/422/404, bộ nhớ đệm mô hình, hàng đợi, lỗi luồng nền."""
from __future__ import annotations

import copy
import threading
import time
import types

import numpy as np
import pytest

from rs_support import (
    SESSION_ID,
    CHUNK_SAMPLES,
    FakeModel,
    FakeVad,
    Harness,
    audio,
    begin_payload,
    chunk_payload,
    make_config,
    make_pack_dirs,
    shared_toml,
    wait_for,
)
from workflows.recognize_speech import adapters
from workflows.recognize_speech.adapters import SherpaOfflineTransducer
from workflows.recognize_speech.routers import RecognizeSpeechRouter

ERROR_KEYS = {"code", "message", "details"}


def _mutate(payload, path, value):
    payload = copy.deepcopy(payload)
    node = payload
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    return payload


# ---- hình dạng đầu vào: ValueError (hợp đồng không có nhãn 400 ở ba điểm này) ----

def test_begin_rejects_malformed_payloads(make_harness, tmp_path):
    h = make_harness()
    good = begin_payload(tmp_path)
    cases = [
        None, [], {}, {**good, "extra": 1},
        {k: v for k, v in good.items() if k != "tuning"},
        _mutate(good, ["session_id"], "nope"),
        _mutate(good, ["session_id"], 5),
        _mutate(good, ["language"], 3),
        _mutate(good, ["log_text"], "yes"),
        _mutate(good, ["tuning", "extra"], 1),
        _mutate(good, ["tuning", "partials_enabled"], 1),
        _mutate(good, ["tuning", "asr_threads"], True),
        _mutate(good, ["tuning", "partial_interval_min_ms"], 3.5),
        _mutate(good, ["asr_pack", "extra"], 1),
        _mutate(good, ["asr_pack", "kind"], "tts"),
        _mutate(good, ["asr_pack", "engine_type"], "whisper"),
        _mutate(good, ["asr_pack", "commit_mode"], "magic"),
        _mutate(good, ["asr_pack", "needs_punctuation"], "no"),
        _mutate(good, ["asr_pack", "languages"], "vi"),
        _mutate(good, ["asr_pack", "directions"], [{"source_lang": "vi"}]),
        _mutate(good, ["asr_pack", "files_dir"], None),
        _mutate(good, ["vad_pack", "glossary_file"], 5),
    ]
    for payload in cases:
        with pytest.raises(ValueError):
            h.router.begin_recognition(payload)
    assert h.model_loads == []


def test_accept_rejects_malformed_chunks(make_harness):
    h = make_harness()
    h.begin()
    good = chunk_payload(0)
    cases = [
        None, {}, {**good, "extra": 1}, {k: v for k, v in good.items() if k != "pcm"},
        {**good, "session_id": "bad"}, {**good, "seq": -1}, {**good, "seq": True}, {**good, "seq": 1.0},
        {**good, "stream_ms": -30}, {**good, "stream_ms": "0"},
        {**good, "pcm": bytearray(good["pcm"])}, {**good, "pcm": good["pcm"][:-2]}, {**good, "pcm": good["pcm"] + b"\0\0"},
        {**good, "pcm": "x" * len(good["pcm"])},
    ]
    for payload in cases:
        with pytest.raises(ValueError):
            h.router.accept_audio(payload)


def test_end_rejects_malformed_payloads(make_harness):
    h = make_harness()
    for payload in (None, {}, {"session_id": 5, "lane_id": 1}, {"session_id": SESSION_ID}, {"session_id": SESSION_ID, "lane_id": 1, "extra": 1},
                    {"session_id": SESSION_ID, "lane_id": 0}, {"session_id": SESSION_ID, "lane_id": True}):
        with pytest.raises(ValueError):
            h.router.end_recognition(payload)


# ---- begin: 409 / 422 ----

def test_begin_twice_is_409_and_end_makes_room(make_harness):
    h = make_harness()
    assert h.begin() == (200, None)
    code, body = h.begin()
    assert code == 409 and set(body) == ERROR_KEYS and body["code"] == "ERR_CONFLICT"
    assert h.end() == (200, None)
    assert h.begin() == (200, None)


def _break(payload, kind):
    if kind == "vad_kind":
        return _mutate(payload, ["vad_pack", "kind"], "asr")
    if kind == "vad_engine":
        return _mutate(payload, ["vad_pack", "engine_type"], "sherpa_streaming")
    if kind == "asr_kind":
        return _mutate(payload, ["asr_pack", "kind"], "vad")
    if kind == "asr_engine_streaming":
        return _mutate(payload, ["asr_pack", "engine_type"], "sherpa_streaming")
    if kind == "asr_engine_ct2":
        return _mutate(payload, ["asr_pack", "engine_type"], "ct2_seq2seq")
    if kind == "mode_streaming":
        return _mutate(payload, ["asr_pack", "commit_mode"], "streaming")
    if kind == "mode_none":
        return _mutate(payload, ["asr_pack", "commit_mode"], None)
    if kind == "language":
        return _mutate(payload, ["language"], "zz")
    raise AssertionError(kind)


@pytest.mark.parametrize("kind", ["vad_kind", "vad_engine", "asr_kind", "asr_engine_streaming", "asr_engine_ct2",
                                  "mode_streaming", "mode_none", "language"])
def test_begin_422_for_unusable_packs_and_nothing_is_kept(make_harness, tmp_path, kind):
    h = make_harness()
    code, body = h.router.begin_recognition(_break(begin_payload(tmp_path), kind))
    assert code == 422 and set(body) == ERROR_KEYS and body["code"] == "ERR_PACK_INVALID" and body["details"]
    assert str(tmp_path) not in repr(body)
    assert h.model_loads == [] and h.vad_creations == []
    assert h.begin() == (200, None)  # lần hỏng không giữ trạng thái


@pytest.mark.parametrize("pack,engine_type", [("vad_pack", "silero_vad"), ("asr_pack", "sherpa_offline_transducer")])
def test_begin_422_for_each_missing_required_file(make_harness, tmp_path, pack, engine_type):
    required = shared_toml()["pack_file_layouts"][engine_type]["required_files"]
    for name in required:
        h = make_harness()
        payload = begin_payload(tmp_path)
        (tmp_path / ("vad_pack" if pack == "vad_pack" else "asr_pack") / name).unlink()
        code, body = h.router.begin_recognition(payload)
        assert code == 422 and body["code"] == "ERR_PACK_INVALID", name
        assert name in body["details"] and str(tmp_path) not in body["details"]
        (tmp_path / ("vad_pack" if pack == "vad_pack" else "asr_pack") / name).write_bytes(b"x")


def test_begin_422_when_the_model_cannot_be_loaded_and_details_has_no_path(make_harness, tmp_path):
    h = make_harness()

    def broken(pack, required_files, num_threads, config):
        raise RuntimeError(f"Load model {pack.files_dir} failed")

    h.router = RecognizeSpeechRouter(h.config, h.log, h.partials.append, h.finals.append, h.failures.append,
                                     model_factory=broken, vad_factory=h._vad_factory, clock=h.clock)
    code, body = h.router.begin_recognition(begin_payload(tmp_path))
    assert code == 422 and body["details"] == "cannot load model: RuntimeError"
    assert str(tmp_path) not in repr(body)


def test_begin_422_when_the_vad_cannot_be_created(make_harness, tmp_path):
    h = make_harness()

    def broken_vad(pack, required_files, config):
        raise OSError("no")

    h.router = RecognizeSpeechRouter(h.config, h.log, h.partials.append, h.finals.append, h.failures.append,
                                     model_factory=h._model_factory, vad_factory=broken_vad, clock=h.clock)
    code, body = h.router.begin_recognition(begin_payload(tmp_path))
    assert code == 422 and body["details"] == "cannot create vad: OSError"


def test_factories_get_layout_file_names_threads_and_config(make_harness, tmp_path):
    h = make_harness()
    h.begin(asr_threads=3)
    layouts = shared_toml()["pack_file_layouts"]
    assert h.model_loads == [("pack", layouts["sherpa_offline_transducer"]["required_files"], 3)]
    assert h.vad_creations == [("vad", layouts["silero_vad"]["required_files"])]


# ---- R3: bộ nhớ đệm mô hình ----

def test_model_is_cached_across_sessions_and_pack_loaded_logged_once(make_harness):
    h = make_harness()
    h.begin()
    h.end()
    h.begin()
    h.end()
    assert len(h.model_loads) == 1
    loaded = h.log.of("pack_loaded")
    assert len(loaded) == 1 and loaded[0]["stage"] == "pack" and loaded[0]["detail"] == "pack@1"
    assert loaded[0]["session_id"] == SESSION_ID and loaded[0]["value_ms"] >= 0


def test_cache_is_keyed_by_version_and_threads_and_evicts_oldest(make_harness, tmp_path):
    h = make_harness(cfg={"model_cache_max": 2})
    h.begin(asr_threads=2)
    h.end()
    h.begin(asr_threads=3)
    h.end()
    h.begin(asr_threads=4)
    h.end()
    assert [load[2] for load in h.model_loads] == [2, 3, 4]
    h.begin(asr_threads=4)
    h.end()
    h.begin(asr_threads=2)  # đã bị đẩy ra
    h.end()
    assert [load[2] for load in h.model_loads] == [2, 3, 4, 2]
    assert len(h.log.of("pack_loaded")) == 4


# ---- R4: accept_audio ----

def test_accept_without_recognition_or_with_other_session_is_409(make_harness):
    h = make_harness()
    code, body = h.router.accept_audio(chunk_payload(0))
    assert code == 409 and set(body) == ERROR_KEYS and body["code"] == "ERR_CONFLICT"
    h.begin()
    other = "s20261020T095300-ffff"
    assert h.router.accept_audio(chunk_payload(0, session_id=other))[0] == 409
    assert h.router.accept_audio(chunk_payload(0))[0] == 200


def test_accept_never_runs_the_model_on_the_callers_thread(make_harness):
    gate = threading.Event()
    h = make_harness(script=[(0, 3000)], model=FakeModel(gate=gate, text_fn=lambda s, n: "x"))
    h.begin(pmin=300, pmax=800)
    started = time.monotonic()
    h.feed(audio(2000, [(0, 3000)]))
    assert time.monotonic() - started < 2.0  # mô hình đang bị chặn nhưng accept_audio vẫn trả ngay
    gate.set()
    h.end()
    assert h.model.calls
    caller = threading.current_thread().name
    assert all(name != caller and name.startswith("recognize-speech-") for name, _ in h.model.calls)


def test_full_queue_blocks_then_answers_409(make_harness):
    gate = threading.Event()
    h = make_harness(cfg={"audio_queue_max_chunks": 4, "accept_block_timeout_ms": 80})
    h.vad.gate = gate
    h.begin()
    results = []
    for seq in range(12):
        started = time.monotonic()
        results.append((h.router.accept_audio(chunk_payload(seq)), time.monotonic() - started))
    codes = [r[0][0] for r in results]
    assert codes[:3] == [200, 200, 200] and 409 in codes
    first_409 = codes.index(409)
    code, body = results[first_409][0]
    assert body["code"] == "ERR_CONFLICT" and body["details"] == "recognition backlog full"
    assert results[first_409][1] >= 0.07  # đã chờ hết thời hạn trước khi từ chối
    gate.set()
    assert h.end() == (200, None)


# ---- R12: lỗi luồng nền ----

def test_model_failure_calls_failure_sink_once_then_accept_is_409_and_end_is_200(make_harness):
    h = make_harness(script=[(0, 5000)], model=FakeModel(fail_on_call=2, text_fn=lambda s, n: f"w{n}"))
    h.begin(pmin=300, pmax=800)
    samples = audio(2000, [(0, 5000)])
    for seq in range(len(samples) // CHUNK_SAMPLES):  # có thể bị 409 giữa chừng vì luồng nền đã lỗi
        h.router.accept_audio(chunk_payload(seq, samples[seq * CHUNK_SAMPLES:(seq + 1) * CHUNK_SAMPLES]))
    assert wait_for(lambda: h.failures)
    assert len(h.failures) == 1
    failure = h.failures[0]
    assert set(failure) == {"session_id", "detail", "stream_ms"}
    assert failure["session_id"] == SESSION_ID and failure["detail"] == "RuntimeError"
    assert isinstance(failure["stream_ms"], int) and failure["stream_ms"] > 0 and failure["stream_ms"] % 30 == 0
    code, body = h.router.accept_audio(chunk_payload(100))
    assert code == 409 and body["code"] == "ERR_CONFLICT"
    assert h.begin()[0] == 409  # lần đã lỗi vẫn chiếm chỗ cho tới khi end
    assert h.end() == (200, None)
    assert len(h.failures) == 1
    assert h.end()[0] == 404
    assert h.begin() == (200, None)


def test_failure_before_any_chunk_was_processed_has_null_stream_ms(make_harness):
    h = make_harness()
    h.vad.fail_on_accept = True
    h.begin()
    h.router.accept_audio(chunk_payload(0))
    assert wait_for(lambda: h.failures)
    assert h.failures == [{"session_id": SESSION_ID, "detail": "RuntimeError", "stream_ms": None}]


def test_sink_exceptions_do_not_kill_the_worker(make_harness, tmp_path):
    h = make_harness(script=[(300, 1500), (2500, 3600)])
    sinks = []

    def boom(payload):
        sinks.append(payload)
        raise RuntimeError("sink broke")

    h.router = RecognizeSpeechRouter(h.config, h.log, boom, boom, h.failures.append,
                                     model_factory=h._model_factory, vad_factory=h._vad_factory, clock=h.clock)
    h.begin(partials=False)
    h.feed(audio(6000, [(300, 1500), (2500, 3600)]))
    h.end()
    assert len(sinks) == 2 and h.failures == []


def test_event_log_errors_do_not_kill_the_worker(make_harness):
    h = make_harness(script=[(300, 1500)])

    class BrokenLog:
        def emit(self, *args, **kwargs):
            raise OSError("disk full")

    h.router = RecognizeSpeechRouter(h.config, BrokenLog(), h.partials.append, h.finals.append, h.failures.append,
                                     model_factory=h._model_factory, vad_factory=h._vad_factory, clock=h.clock)
    h.begin(partials=False)
    h.feed(audio(3000, [(300, 1500)]))
    h.end()
    assert len(h.finals) == 1 and h.failures == []


# ---- R13: end_recognition ----

def test_end_unknown_session_is_404_and_second_end_is_404(make_harness):
    h = make_harness()
    code, body = h.end()
    assert code == 404 and set(body) == ERROR_KEYS and body["code"] == "ERR_NOT_FOUND"
    h.begin()
    assert h.router.end_recognition({"session_id": "s20261020T095300-ffff", "lane_id": 1})[0] == 404
    assert h.end() == (200, None)
    assert h.end()[0] == 404


def test_end_drains_the_queue_before_flushing(make_harness):
    gate = threading.Event()
    h = make_harness(script=[(300, 1500)], model=FakeModel())
    h.vad.gate = gate
    h.begin(partials=False)
    samples = audio(3000, [(300, 1500)])
    h.feed(samples)
    timer = threading.Timer(0.1, gate.set)
    timer.start()
    assert h.end() == (200, None)
    timer.join()
    assert h.vad.fed == len(samples) and len(h.finals) == 1


def test_end_returns_even_if_the_worker_is_stuck(make_harness):
    gate = threading.Event()
    h = make_harness(cfg={"end_join_timeout_ms": 100, "queue_poll_ms": 5})
    h.vad.gate = gate
    h.begin()
    h.router.accept_audio(chunk_payload(0))
    started = time.monotonic()
    assert h.end() == (200, None)
    assert time.monotonic() - started < 2.0
    gate.set()


# ---- model_type="" và đường mặc định (adapter thật với sherpa-onnx giả) ----

class _FakeSherpa:
    def __init__(self):
        self.transducer_kwargs = []
        self.silero_kwargs = []
        self.vad_config_kwargs = []
        self.detector_args = []
        sherpa = self

        class OfflineRecognizer:
            @staticmethod
            def from_transducer(**kwargs):
                sherpa.transducer_kwargs.append(kwargs)
                return types.SimpleNamespace()

        class SileroVadModelConfig:
            def __init__(self, **kwargs):
                sherpa.silero_kwargs.append(kwargs)

        class VadModelConfig:
            def __init__(self, **kwargs):
                sherpa.vad_config_kwargs.append(kwargs)

        class VoiceActivityDetector:
            def __init__(self, config, buffer_size_in_seconds):
                sherpa.detector_args.append((config, buffer_size_in_seconds))

            def accept_waveform(self, samples):
                pass

            def is_speech_detected(self):
                return False

            def empty(self):
                return True

            def flush(self):
                pass

            current_segment = types.SimpleNamespace(start=-1, samples=[])

        self.OfflineRecognizer = OfflineRecognizer
        self.SileroVadModelConfig = SileroVadModelConfig
        self.VadModelConfig = VadModelConfig
        self.VoiceActivityDetector = VoiceActivityDetector


def test_default_adapters_always_pass_model_type_empty_string(monkeypatch, tmp_path):
    fake = _FakeSherpa()
    monkeypatch.setattr(adapters, "_sherpa_onnx", lambda: fake)
    log_events, partials, finals, failures = [], [], [], []
    config = make_config()
    router = RecognizeSpeechRouter(config, types.SimpleNamespace(emit=lambda *a, **k: log_events.append((a, k))),
                                   partials.append, finals.append, failures.append)
    try:
        assert router.begin_recognition(begin_payload(tmp_path, asr_threads=3)) == (200, None)
        assert len(fake.transducer_kwargs) == 1
        kwargs = fake.transducer_kwargs[0]
        assert "model_type" in kwargs and kwargs["model_type"] == ""
        layouts = shared_toml()["pack_file_layouts"]["sherpa_offline_transducer"]["required_files"]
        assert layouts == ["encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt"]
        assert kwargs["encoder"].endswith("encoder.onnx") and kwargs["decoder"].endswith("decoder.onnx")
        assert kwargs["joiner"].endswith("joiner.onnx") and kwargs["tokens"].endswith("tokens.txt")
        assert kwargs["num_threads"] == 3 and kwargs["decoding_method"] == "greedy_search"
        assert kwargs["sample_rate"] == 16000
        assert fake.silero_kwargs[0]["model"].endswith("silero_vad.onnx")
        assert fake.silero_kwargs[0]["min_silence_duration"] == pytest.approx(0.45)
        assert fake.vad_config_kwargs[0]["sample_rate"] == 16000
    finally:
        router.end_recognition({"session_id": SESSION_ID, "lane_id": 1})


def test_adapter_load_passes_model_type_even_when_called_directly(monkeypatch, tmp_path):
    fake = _FakeSherpa()
    monkeypatch.setattr(adapters, "_sherpa_onnx", lambda: fake)
    vad_dir, asr_dir = make_pack_dirs(tmp_path)
    payload = begin_payload(tmp_path)
    from workflows.recognize_speech.entities import PackRuntimeInfo
    pack = PackRuntimeInfo(**{**payload["asr_pack"], "directions": (), "languages": ("vi",)})
    SherpaOfflineTransducer.load(pack, ["encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt"], 1, make_config())
    assert fake.transducer_kwargs[0]["model_type"] == ""
