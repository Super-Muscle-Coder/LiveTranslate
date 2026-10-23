"""capture_audio, nguồn tệp WAV: chuẩn hóa, cắt khối, canh nhịp, lỗi."""
from __future__ import annotations

import time

import numpy as np
import pytest

from ca_support import (
    SESSION_ID,
    Collector,
    FakeBackend,
    FakeClock,
    file_payload,
    sine,
    start_payload,
    wait_for,
    write_wav,
)

# Sai số số mẫu của soxr HQ so với lý thuyết (vào x ra/vào): bộ lọc có độ trễ nhóm, `last=True` xả đuôi;
# kết quả lệch vài mẫu do làm tròn pha. Ghim ở 8 mẫu (0,5 ms) — nhỏ hơn nhiều so với một khối.
MAX_RESAMPLE_SLACK_SAMPLES = 8


def run_file(make_harness, path, factor=1.0, clock=None, **harness_kwargs):
    harness = make_harness(clock=clock or FakeClock(), **harness_kwargs)
    assert harness.start(file_payload(path, factor)) == (200, None)
    assert wait_for(lambda: harness.notices.with_code("source_ended"))
    return harness


@pytest.mark.parametrize("rate,channels", [(48000, 2), (44100, 1), (44100, 2), (8000, 1)])
def test_resampled_file_gives_exact_chunk_shape(make_harness, tmp_path, rate, channels):
    tone = sine(rate, 1.0)
    samples = np.repeat(tone, channels) if channels > 1 else tone
    path = write_wav(tmp_path / "in.wav", rate, samples, channels)
    harness = run_file(make_harness, path)
    cfg = harness.config
    chunks = harness.chunks.chunks
    assert all(len(c["pcm"]) == cfg.chunk_bytes for c in chunks)
    assert [c["seq"] for c in chunks] == list(range(len(chunks)))
    assert [c["stream_ms"] for c in chunks] == [i * cfg.chunk_ms for i in range(len(chunks))]
    expected_samples = cfg.sample_rate_hz  # 1,0 giây
    low = -(-(expected_samples - MAX_RESAMPLE_SLACK_SAMPLES) // cfg.samples_per_chunk)
    high = -(-(expected_samples + MAX_RESAMPLE_SLACK_SAMPLES) // cfg.samples_per_chunk)
    assert low <= len(chunks) <= high
    end = harness.notices.with_code("source_ended")[0]
    assert abs(end["stream_ms"] - 1000) <= 1
    code, report = harness.stop()
    assert code == 200
    assert report == {
        "session_id": SESSION_ID, "chunks_total": len(chunks), "chunks_dropped": 0, "native_sample_rate": rate,
    }
    assert harness.stop()[0] == 404


def test_stereo_is_averaged_not_left_channel(make_harness, tmp_path):
    frames = np.empty(2 * 16000, dtype=np.int16)
    frames[0::2], frames[1::2] = 1000, 3000
    harness = run_file(make_harness, write_wav(tmp_path / "s.wav", 16000, frames, 2))
    mono = np.frombuffer(harness.chunks.pcm, dtype="<i2")
    assert set(mono[: 16000].tolist()) == {2000}


def test_16k_mono_file_passes_through_byte_identical_and_zero_padded(make_harness, tmp_path):
    rng = np.random.default_rng(7)
    samples = rng.integers(-32768, 32767, size=1000, dtype=np.int16)
    harness = run_file(make_harness, write_wav(tmp_path / "p.wav", 16000, samples))
    cfg = harness.config
    expected = samples.astype("<i2").tobytes()
    expected += bytes(2 * cfg.samples_per_chunk * 3 - len(expected))
    assert harness.chunks.pcm == expected
    assert harness.notices.with_code("source_ended")[0]["stream_ms"] == 1000 * 1000 // cfg.sample_rate_hz


def test_exact_multiple_of_chunk_adds_no_padding_chunk(make_harness, tmp_path):
    samples = np.arange(960, dtype=np.int16)
    harness = run_file(make_harness, write_wav(tmp_path / "m.wav", 16000, samples))
    assert len(harness.chunks.chunks) == 2
    assert harness.chunks.pcm == samples.astype("<i2").tobytes()


def test_end_of_file_emits_one_notice_and_one_log_event(make_harness, tmp_path):
    harness = run_file(make_harness, write_wav(tmp_path / "e.wav", 16000, sine(16000, 0.2)))
    assert harness.notices.codes() == ["source_ended"]
    notice = harness.notices.notices[0]
    assert set(notice) == {"session_id", "code", "detail", "stream_ms"}
    assert [r["event"] for r in harness.log.records] == ["device_opened", "source_ended"]
    assert harness.log.records[0]["detail"] == "file;rate=16000;ch=1"
    assert harness.log.records[0]["session_id"] == SESSION_ID
    # Đã hết nhưng chưa stop_capture: vẫn là một lần thu đang giữ chỗ.
    assert harness.start(file_payload(tmp_path / "e.wav"))[0] == 409
    assert harness.stop()[0] == 200


@pytest.mark.parametrize("factor", [1.0, 4.0])
def test_pacing_is_absolute_from_t0_even_with_slow_sink(make_harness, tmp_path, factor):
    clock = FakeClock()
    period = 0.03 / factor
    sink = Collector(clock, delay=period / 3)  # chậm nhưng chưa quá một nhịp: nếu cộng dồn lần ngủ sẽ trôi
    path = write_wav(tmp_path / "t.wav", 16000, sine(16000, 0.3))
    harness = run_file(make_harness, path, factor, clock, chunk_sink=sink)
    times = [t - sink.times[0] for t in sink.times]
    assert len(times) == 10
    for i, t in enumerate(times):
        assert t == pytest.approx(i * period, abs=1e-9)


def test_late_sink_delivers_back_to_back_without_dropping(make_harness, tmp_path):
    clock = FakeClock()
    sink = Collector(clock, delay=0.1)  # chậm hơn 3 lần một khối
    harness = run_file(make_harness, write_wav(tmp_path / "l.wav", 16000, sine(16000, 0.3)), 1.0, clock, chunk_sink=sink)
    assert len(sink.chunks) == 10
    assert harness.stop()[1]["chunks_dropped"] == 0


def test_real_clock_is_not_full_speed(make_harness, tmp_path):
    path = write_wav(tmp_path / "r.wav", 16000, sine(16000, 0.3))
    harness = make_harness()
    started = time.monotonic()
    assert harness.start(file_payload(path, 1.0))[0] == 200
    assert wait_for(lambda: harness.notices.with_code("source_ended"), timeout=5)
    elapsed = time.monotonic() - started
    # 10 khối x 30 ms: khối cuối đến hạn lúc ~270 ms, hết tệp lúc ~300 ms. Dung sai rộng cho bước ngủ 15,6 ms của Windows.
    assert 0.24 <= elapsed <= 3.0


def test_user_stop_is_immediate_and_pushes_no_partial_tail(make_harness, tmp_path):
    path = write_wav(tmp_path / "long.wav", 16000, sine(16000, 20.0))
    harness = make_harness()
    assert harness.start(file_payload(path, 1.0))[0] == 200
    assert wait_for(lambda: len(harness.chunks.chunks) >= 2)
    started = time.monotonic()
    code, report = harness.stop()
    assert code == 200 and time.monotonic() - started < 1.0
    assert report["chunks_total"] == len(harness.chunks.chunks) < 100
    assert harness.notices.with_code("source_ended") == []


def test_second_start_while_running_is_conflict(make_harness, tmp_path):
    path = write_wav(tmp_path / "c.wav", 16000, sine(16000, 5.0))
    harness = make_harness()
    assert harness.start(file_payload(path))[0] == 200
    code, body = harness.router.start_capture(file_payload(path, session_id="s20261020T095301-ffff"))
    assert code == 409 and body["code"] == "ERR_CONFLICT"
    assert set(body) == {"code", "message", "details"}


def test_unknown_session_stop_is_404(make_harness):
    harness = make_harness()
    code, body = harness.router.stop_capture({"session_id": "s20261020T095300-0000"})
    assert code == 404 and body["code"] == "ERR_NOT_FOUND"


def _bad_wavs(tmp_path):
    text = tmp_path / "not_wav.wav"
    text.write_text("hello")
    return {
        "missing": tmp_path / "nope.wav",
        "text": text,
        "24bit": write_wav(tmp_path / "w24.wav", 16000, np.zeros(100, dtype=np.int16), sampwidth=3),
    }


@pytest.mark.parametrize("which", ["missing", "text", "24bit"])
def test_unreadable_file_is_424_and_does_not_leak_full_path(make_harness, tmp_path, which):
    path = _bad_wavs(tmp_path)[which]
    harness = make_harness()
    code, body = harness.start(file_payload(path))
    assert code == 424 and body["code"] == "ERR_DEVICE_UNAVAILABLE"
    assert str(tmp_path) not in (body["details"] or "") + body["message"]
    # Lần thu hỏng không giữ chỗ.
    ok = write_wav(tmp_path / "ok.wav", 16000, sine(16000, 0.1))
    assert harness.start(file_payload(ok))[0] == 200


def test_microphone_without_device_is_424(make_harness):
    harness = make_harness(backend=FakeBackend(devices=[]))
    assert harness.start(start_payload())[0] == 424


def test_missing_portaudio_is_424(make_harness):
    backend = FakeBackend()
    backend.list_error = "audio backend not available"
    code, body = make_harness(backend=backend).start(start_payload())
    assert code == 424 and "not available" in body["details"]


BAD_START_PAYLOADS = {
    "not_a_dict": "x",
    "missing_source": {"session_id": SESSION_ID},
    "extra_top_key": {**start_payload(), "extra": 1},
    "bad_session_id": start_payload(session_id="s2026-bad"),
    "session_id_not_str": start_payload(session_id=5),
    "source_extra_key": {**start_payload(), "source": {**start_payload()["source"], "x": 1}},
    "source_missing_key": {"session_id": SESSION_ID, "source": {"kind": "microphone"}},
    "bad_kind": start_payload(kind="system"),
    "mic_with_file_path": start_payload(file_path="a.wav"),
    "mic_factor_not_1": start_payload(realtime_factor=2.0),
    "file_no_path": start_payload(kind="file", file_path=None, realtime_factor=1.0),
    "file_empty_path": start_payload(kind="file", file_path="", realtime_factor=1.0),
    "file_with_device": start_payload(kind="file", file_path="a.wav", device_name="Mic"),
    "file_factor_zero": start_payload(kind="file", file_path="a.wav", realtime_factor=0),
    "file_factor_negative": start_payload(kind="file", file_path="a.wav", realtime_factor=-1.0),
    "file_factor_nan": start_payload(kind="file", file_path="a.wav", realtime_factor=float("nan")),
    "file_factor_inf": start_payload(kind="file", file_path="a.wav", realtime_factor=float("inf")),
    "factor_bool": start_payload(kind="file", file_path="a.wav", realtime_factor=True),
    "device_name_int": start_payload(device_name=3),
}


@pytest.mark.parametrize("name", sorted(BAD_START_PAYLOADS))
def test_malformed_start_raises_value_error(make_harness, name):
    with pytest.raises(ValueError):
        make_harness().router.start_capture(BAD_START_PAYLOADS[name])


@pytest.mark.parametrize("payload", ["x", {}, {"session_id": 1}, {"session_id": SESSION_ID, "x": 1}])
def test_malformed_stop_raises_value_error(make_harness, payload):
    with pytest.raises(ValueError):
        make_harness().router.stop_capture(payload)


def test_changing_chunk_ms_changes_chunk_size(make_harness, tmp_path):
    from ca_support import build_config

    config = build_config({"chunk_ms": 20})
    path = write_wav(tmp_path / "c20.wav", 16000, sine(16000, 0.2))
    harness = run_file(make_harness, path, config=config)
    assert config.samples_per_chunk == 320
    assert all(len(c["pcm"]) == 640 for c in harness.chunks.chunks)
    assert [c["stream_ms"] for c in harness.chunks.chunks] == [i * 20 for i in range(len(harness.chunks.chunks))]


def test_sink_rejection_counts_as_dropped_and_capture_continues(make_harness, tmp_path):
    def reject(chunk):
        if chunk["seq"] % 2 == 0:
            return (409, {"code": "ERR_CONFLICT", "message": "busy", "details": None})
        return None

    clock = FakeClock()
    harness = run_file(make_harness, write_wav(tmp_path / "j.wav", 16000, sine(16000, 0.3)), clock=clock,
                       chunk_sink=Collector(clock, reject=reject))
    code, report = harness.stop()
    assert report["chunks_total"] == 10 and report["chunks_dropped"] == 5


def test_sink_exception_counts_as_dropped_and_capture_continues(make_harness, tmp_path):
    def boom(chunk):
        raise RuntimeError("sink broke")

    clock = FakeClock()
    harness = run_file(make_harness, write_wav(tmp_path / "k.wav", 16000, sine(16000, 0.3)), clock=clock,
                       chunk_sink=Collector(clock, reject=boom))
    report = harness.stop()[1]
    assert report["chunks_total"] == 10 and report["chunks_dropped"] == 10


def test_notice_sink_exception_does_not_kill_capture(make_harness, tmp_path):
    from ca_support import NoticeCollector

    clock = FakeClock()
    harness = run_file(make_harness, write_wav(tmp_path / "n.wav", 16000, sine(16000, 0.2)), clock=clock,
                       notice_sink=NoticeCollector(fail=True))
    assert harness.stop()[1]["chunks_total"] == 7


def test_event_log_failure_does_not_kill_capture(make_harness, tmp_path):
    clock = FakeClock()
    harness = make_harness(clock=clock)
    harness.log.fail = True
    assert harness.start(file_payload(write_wav(tmp_path / "f.wav", 16000, sine(16000, 0.2)))) == (200, None)
    assert wait_for(lambda: harness.notices.with_code("source_ended"))
    assert harness.stop()[1]["chunks_total"] == 7


def test_no_audio_written_to_disk_and_no_samples_in_log(make_harness, tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    path = write_wav(work / "q.wav", 48000, sine(48000, 0.3), 1)
    before = sorted(p.name for p in tmp_path.rglob("*"))
    harness = run_file(make_harness, path)
    harness.stop()
    assert sorted(p.name for p in tmp_path.rglob("*")) == before
    for record in harness.log.records:
        assert not any(isinstance(v, (bytes, bytearray)) for v in record.values())
    assert harness.chunks.chunks and not any(isinstance(v, (bytes, bytearray)) for n in harness.notices.notices for v in n.values())


def test_thread_failure_is_reported_not_silent(make_harness, tmp_path, capsys):
    class BrokenResampler:
        passthrough = False

        def __init__(self, *args):
            pass

        def process(self, samples, last=False):
            raise RuntimeError("resampler exploded")

    harness = make_harness(clock=FakeClock(), resampler_factory=BrokenResampler)
    assert harness.start(file_payload(write_wav(tmp_path / "x.wav", 16000, sine(16000, 0.2)))) == (200, None)
    assert wait_for(lambda: harness.notices.with_code("source_ended"))
    assert harness.notices.with_code("source_ended")[0]["detail"] == "internal_error"
    assert "resampler exploded" in capsys.readouterr().err
    assert harness.stop()[0] == 200
