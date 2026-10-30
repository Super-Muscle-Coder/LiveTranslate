"""inspect_audio_input: liệt kê thiết bị và thăm dò micro, backend giả."""
from __future__ import annotations

import math
import sys
import types

import numpy as np
import pytest

from iai_support import FakeBackend, ProbeNoData, ProbeOpenFailed, build_config, constant, make_device, make_router, probe
from workflows.inspect_audio_input.adapters import SoundDeviceBackend

CFG = build_config()
PROBE_RATE = 16000  # tần số thử của chính test


def dbfs_of_rms(rms: float) -> float:
    return 20 * math.log10(rms / CFG.dbfs_full_scale)


def sine_signal(amplitude: int, freq: int = 1000):
    def make(rate, channels, frames):
        t = np.arange(frames) / rate
        mono = np.round(amplitude * np.sin(2 * np.pi * freq * t)).astype(np.int16)
        return np.repeat(mono, channels)

    return make


def dc_for_dbfs(target: float) -> int:
    return round(CFG.dbfs_full_scale * 10 ** (target / 20))


# ---------------- thăm dò: phân loại ----------------
def test_all_zero_is_digital_silence_with_null_rms():
    code, body = probe(make_router())
    assert code == 200
    assert body == {"status": "digital_silence", "rms_dbfs": None, "native_sample_rate": PROBE_RATE,
                    "low_quality_bluetooth_suspected": True}


@pytest.mark.parametrize("amplitude", [20000, 3000, 400])
def test_sine_rms_matches_hand_formula(amplitude):
    backend = FakeBackend(signal=sine_signal(amplitude))
    code, body = probe(make_router(backend))
    expected = dbfs_of_rms(amplitude / math.sqrt(2))  # RMS của sin = A/sqrt(2)
    assert body["status"] == "ok"
    assert body["rms_dbfs"] == pytest.approx(expected, abs=0.1)
    assert isinstance(body["rms_dbfs"], float) and round(body["rms_dbfs"], 1) == body["rms_dbfs"]


def test_loud_dc_hits_full_scale_formula():
    code, body = probe(make_router(FakeBackend(signal=constant(16384))))
    assert body["rms_dbfs"] == pytest.approx(dbfs_of_rms(16384), abs=0.05) and body["rms_dbfs"] == -6.0


def test_threshold_is_exclusive_below_and_uses_configured_value():
    below = dc_for_dbfs(CFG.too_quiet_rms_dbfs - 0.5)
    above = dc_for_dbfs(CFG.too_quiet_rms_dbfs + 0.5)
    assert dbfs_of_rms(below) < CFG.too_quiet_rms_dbfs < dbfs_of_rms(above)
    assert probe(make_router(FakeBackend(signal=constant(below))))[1]["status"] == "too_quiet"
    assert probe(make_router(FakeBackend(signal=constant(above))))[1]["status"] == "ok"
    # Đổi ngưỡng trong cấu hình thì kết quả đổi theo (không có số chép cứng trong mã).
    raised = make_router(FakeBackend(signal=constant(above)), too_quiet_rms_dbfs=CFG.too_quiet_rms_dbfs + 10)
    assert probe(raised)[1]["status"] == "too_quiet"


def test_single_nonzero_sample_is_not_digital_silence():
    head = PROBE_RATE * CFG.probe_discard_head_ms // 1000

    def one_sample(rate, channels, frames):
        data = np.zeros(frames, dtype="<i2")
        data[head] = 1
        return data

    body = probe(make_router(FakeBackend(signal=one_sample)))[1]
    assert body["status"] == "too_quiet" and body["rms_dbfs"] is not None and math.isfinite(body["rms_dbfs"])


def test_startup_click_inside_discarded_head_is_ignored():
    head = PROBE_RATE * CFG.probe_discard_head_ms // 1000

    def click_at_start(rate, channels, frames):
        data = np.zeros(frames, dtype="<i2")
        data[: head // 2] = 20000  # xung trong nửa đầu của đoạn bị bỏ
        return data

    assert probe(make_router(FakeBackend(signal=click_at_start)))[1]["status"] == "digital_silence"

    def click_just_after_head(rate, channels, frames):
        data = np.zeros(frames, dtype="<i2")
        data[head : head + 4] = 20000
        return data

    assert probe(make_router(FakeBackend(signal=click_just_after_head)))[1]["status"] == "ok"


def test_stereo_fallback_averages_channels_and_reports_default_rate():
    seen = []

    def stereo(rate, channels, frames):
        seen.append(channels)
        data = np.zeros((frames, channels), dtype="<i2")
        data[:, -1] = 8000
        return data.reshape(-1)

    backend = FakeBackend(signal=stereo, errors=[ProbeOpenFailed("mono refused")])
    code, body = probe(make_router(backend))
    assert [c[2] for c in backend.calls] == [1, 2] and seen == [2]
    assert body["rms_dbfs"] == pytest.approx(dbfs_of_rms(4000), abs=0.1)


@pytest.mark.parametrize("rate,flag", [(8000, True), (16000, True), (16001, False), (44100, False), (48000, False)])
def test_bluetooth_flag_is_less_or_equal_threshold(rate, flag):
    backend = FakeBackend([make_device(0, "Mic", "Windows WASAPI", rate, is_default=True)], signal=constant(5000))
    body = probe(make_router(backend))[1]
    assert body["low_quality_bluetooth_suspected"] is flag and body["native_sample_rate"] == rate


def test_probe_asks_the_backend_for_requested_duration_and_bounded_wait():
    backend = FakeBackend([make_device(4, "Mic", "Windows WASAPI", 48000, is_default=True)], signal=constant(5000))
    probe(make_router(backend), duration_ms=1500)
    index, rate, channels, frames, timeout = backend.calls[0]
    assert (index, rate, frames) == (4, 48000, 48000 * 1500 // 1000)
    assert timeout == pytest.approx((1500 + CFG.probe_open_timeout_ms) / 1000)


# ---------------- thăm dò: lỗi ----------------
def test_open_failure_is_200_open_failed_with_default_rate():
    backend = FakeBackend([make_device(0, "Mic", "Windows WASAPI", 44100, channels=1, is_default=True)],
                          errors=[ProbeOpenFailed("busy")])
    code, body = probe(make_router(backend))
    assert code == 200
    assert body == {"status": "open_failed", "rms_dbfs": None, "native_sample_rate": 44100,
                    "low_quality_bluetooth_suspected": False}


def test_no_data_within_deadline_is_open_failed_and_does_not_retry():
    backend = FakeBackend(errors=[ProbeNoData("timeout")])
    code, body = probe(make_router(backend))
    assert body["status"] == "open_failed" and len(backend.calls) == 1


@pytest.mark.parametrize("name,host_api", [("Nope", None), ("Mic", "WDM-KS"), (None, "WDM-KS")])
def test_unknown_device_is_424(name, host_api):
    code, body = probe(make_router(), name, host_api)
    assert code == 424 and body["code"] == "ERR_DEVICE_UNAVAILABLE" and set(body) == {"code", "message", "details"}


def test_no_input_devices_at_all_is_424():
    assert probe(make_router(FakeBackend(devices=[])))[0] == 424


def test_missing_portaudio_gives_empty_list_and_424():
    backend = FakeBackend()
    backend.list_error = "audio backend not available"
    router = make_router(backend)
    assert router.list_devices() == (200, [])
    assert probe(router)[0] == 424


def test_unexpected_exception_is_500(capsys):
    def boom(rate, channels, frames):
        raise RuntimeError("kaput")

    code, body = probe(make_router(FakeBackend(signal=boom)))
    assert code == 500 and body["code"] == "ERR_INTERNAL"
    assert "kaput" in capsys.readouterr().err


@pytest.mark.parametrize(
    "duration",
    [CFG.probe_min_ms - 1, CFG.probe_max_ms + 1, 0, -5, True, False, 1.5, 1000.0, "1000", None],
)
def test_bad_duration_is_400(duration):
    code, body = probe(make_router(), duration_ms=duration)
    assert code == 400 and body["code"] == "ERR_VALIDATION"


@pytest.mark.parametrize("duration", [CFG.probe_min_ms, CFG.probe_min_ms + 1, CFG.probe_max_ms - 1, CFG.probe_max_ms])
def test_duration_bounds_are_inclusive(duration):
    assert probe(make_router(FakeBackend(signal=constant(5000))), duration_ms=duration)[0] == 200


@pytest.mark.parametrize(
    "payload",
    [
        None, [], "x", {},
        {"device_name": None, "host_api": None},
        {"device_name": None, "host_api": None, "duration_ms": 1000, "extra": 1},
        {"device_name": 5, "host_api": None, "duration_ms": 1000},
        {"device_name": None, "host_api": 5, "duration_ms": 1000},
    ],
)
def test_bad_shape_is_400(payload):
    assert make_router().probe_device(payload)[0] == 400


# ---------------- liệt kê qua adapter thật với sounddevice giả ----------------
def fake_sounddevice(devices, hostapis, default_input):
    module = types.ModuleType("sounddevice")
    module.query_devices = lambda device=None, kind=None: (
        {"index": default_input} if kind == "input" else devices
    )
    module.query_hostapis = lambda: hostapis
    return module


def device_dict(name, hostapi, ins, outs, rate):
    return {"name": name, "hostapi": hostapi, "max_input_channels": ins, "max_output_channels": outs,
            "default_samplerate": rate}


def test_list_devices_filters_inputs_marks_default_and_keeps_same_name_across_host_apis(monkeypatch):
    devices = [
        device_dict("Speakers", 0, 0, 2, 48000.0),
        device_dict("Mic", 0, 2, 0, 44100.0),
        device_dict("Mic", 1, 1, 0, 48000.4),
        device_dict("Headset", 1, 1, 1, 16000.0),
    ]
    monkeypatch.setitem(sys.modules, "sounddevice", fake_sounddevice(devices, [{"name": "MME"}, {"name": "Windows WASAPI"}], 2))
    code, body = make_router(SoundDeviceBackend()).list_devices()
    assert code == 200
    assert body == [
        {"name": "Mic", "host_api": "MME", "max_input_channels": 2, "default_sample_rate": 44100, "is_default": False},
        {"name": "Mic", "host_api": "Windows WASAPI", "max_input_channels": 1, "default_sample_rate": 48000, "is_default": True},
        {"name": "Headset", "host_api": "Windows WASAPI", "max_input_channels": 1, "default_sample_rate": 16000, "is_default": False},
    ]


def test_no_default_device_means_no_is_default(monkeypatch):
    module = fake_sounddevice([device_dict("Mic", 0, 1, 0, 8000.0)], [{"name": "MME"}], 0)

    def query(device=None, kind=None):
        if kind == "input":
            raise ValueError("No input device found")
        return [device_dict("Mic", 0, 1, 0, 8000.0)]

    module.query_devices = query
    monkeypatch.setitem(sys.modules, "sounddevice", module)
    body = make_router(SoundDeviceBackend()).list_devices()[1]
    assert [d["is_default"] for d in body] == [False]


def test_real_adapter_with_missing_portaudio_returns_empty_list(monkeypatch):
    monkeypatch.setitem(sys.modules, "sounddevice", None)  # import sounddevice -> ImportError
    assert make_router(SoundDeviceBackend()).list_devices() == (200, [])
    assert probe(make_router(SoundDeviceBackend()))[0] == 424


def test_importing_the_workflow_does_not_import_sounddevice():
    import subprocess

    code = (
        "import sys; sys.path.insert(0, 'engine');"
        "import workflows.inspect_audio_input.routers, workflows.capture_audio.routers;"
        "print('sounddevice' in sys.modules)"
    )
    from pathlib import Path

    root = Path(__file__).resolve().parents[3]
    out = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True, timeout=60)
    assert out.stdout.strip() == "False", out.stderr


def test_full_scale_is_the_int16_magnitude():
    # Làm tròn 1 chữ số thập phân của kết quả không phân biệt được 32767 với 32768 (chênh 0,0003 dB),
    # nên khóa thẳng cơ sở của công thức: biên độ tối đa của int16 là 2**15.
    assert CFG.dbfs_full_scale == 2**15 == -np.iinfo(np.int16).min
