"""capture_audio, nguồn micro (backend giả bơm khối từ thread tên fake-pa-callback)."""
from __future__ import annotations

import numpy as np
import pytest

from ca_support import (
    CALLBACK_THREAD_NAME,
    build_config,
    SESSION_ID,
    Collector,
    FakeBackend,
    make_device,
    start_payload,
    wait_for,
)

BLOCK_FRAMES = 480  # 30 ms ở 16 kHz — giá trị thử của chính test, không phải của workflow
BLOCKS_PUSHED = 40  # test 48 kHz: số khối 30 ms đẩy vào
RESAMPLER_HELD_BACK_CHUNKS = 1  # độ trễ của bộ đổi tần soxr, đo ngày 23/10/2026


def pcm_block(value: int, frames: int = BLOCK_FRAMES, channels: int = 1) -> bytes:
    return np.full(frames * channels, value, dtype="<i2").tobytes()


def started(make_harness, backend=None, **kwargs):
    harness = make_harness(backend=backend or FakeBackend(), **kwargs)
    assert harness.start(start_payload()) == (200, None)
    return harness


def test_blocks_become_sequenced_chunks_on_background_thread(make_harness):
    harness = started(make_harness)
    for _ in range(3):
        harness.backend.stream.push(pcm_block(100))
    assert wait_for(lambda: len(harness.chunks.chunks) == 3)
    chunks = harness.chunks.chunks
    assert [c["seq"] for c in chunks] == [0, 1, 2]
    assert [c["stream_ms"] for c in chunks] == [0, 30, 60]
    assert all(c["pcm"] == pcm_block(100) for c in chunks)
    code, report = harness.stop()
    assert report == {"session_id": SESSION_ID, "chunks_total": 3, "chunks_dropped": 0, "native_sample_rate": 16000}
    assert harness.backend.stream.closed


def test_callback_thread_never_touches_log_sink_or_notice_sink(make_harness):
    harness = started(make_harness)
    backend = harness.backend
    for _ in range(20):
        backend.stream.push(pcm_block(5))
    backend.stream.push(pcm_block(0), overflow=True)
    assert wait_for(lambda: len(harness.chunks.chunks) >= 21)
    harness.stop()
    threads = set(harness.chunks.threads) | set(harness.notices.threads) | {r["thread"] for r in harness.log.records}
    assert CALLBACK_THREAD_NAME not in threads
    assert harness.log.records  # có ghi, nhưng không từ callback


def test_microphone_opens_at_native_rate_and_reports_it(make_harness):
    backend = FakeBackend([make_device(3, "USB Mic", "WASAPI", 48000, channels=1, is_default=True)])
    harness = started(make_harness, backend)
    index, rate, channels, blocksize = backend.open_calls[0]
    assert (index, rate, channels) == (3, 48000, 1)
    assert blocksize == 48000 * harness.config.callback_block_ms // 1000
    assert harness.log.events("device_opened")[0]["detail"] == "WASAPI;rate=48000;ch=1"
    assert harness.stop()[1]["native_sample_rate"] == 48000


def test_48k_blocks_are_resampled_to_exact_chunks(make_harness):
    backend = FakeBackend([make_device(0, "Mic", "WASAPI", 48000, channels=1, is_default=True)])
    harness = started(make_harness, backend)
    capacity = harness.config.queue_max_blocks
    pushed = 0
    while pushed < BLOCKS_PUSHED:
        # Đẩy theo lô không quá sức chứa hàng đợi, rồi chờ hàng đợi xả hết trước lô sau (mã đúng, test cũ làm tràn hàng đợi).
        for _ in range(min(capacity, BLOCKS_PUSHED - pushed)):
            backend.stream.push(pcm_block(5000, 1440))
            pushed += 1
        # Bộ đổi tần giữ lại tối đa một khối (đo: 40 khối vào, 39 khối ra): đủ pushed - 1 khối ra nghĩa là hàng đợi đã xả.
        assert wait_for(lambda: len(harness.chunks.chunks) >= pushed - RESAMPLER_HELD_BACK_CHUNKS)
    code, report = harness.stop()
    assert code == 200 and report["chunks_dropped"] == 0
    assert report["chunks_total"] == len(harness.chunks.chunks) >= BLOCKS_PUSHED - RESAMPLER_HELD_BACK_CHUNKS
    assert all(len(c["pcm"]) == harness.config.chunk_bytes for c in harness.chunks.chunks)
    middle = np.frombuffer(harness.chunks.chunks[20]["pcm"], dtype="<i2")
    assert np.abs(middle.astype(int) - 5000).max() < 50  # DC giữ nguyên sau bộ đổi tần


@pytest.mark.parametrize("rate,expected", [(8000, True), (16000, True), (16001, False), (44100, False), (48000, False)])
def test_low_quality_notice_at_or_below_threshold(make_harness, rate, expected):
    backend = FakeBackend([make_device(0, "Mic", "WASAPI", rate, is_default=True)])
    harness = started(make_harness, backend)
    assert wait_for(lambda: harness.log.events("device_opened"))
    harness.stop()
    assert bool(harness.notices.with_code("low_quality_microphone")) is expected


def test_queue_overflow_counts_drops_and_rate_limits_notice_and_log(make_harness):
    harness = started(make_harness)
    stream, sink = harness.backend.stream, harness.chunks
    sink.gate.clear()
    stream.push(pcm_block(1))
    assert sink.entered.wait(5)
    capacity = harness.config.queue_max_blocks
    for _ in range(capacity + 5):  # 5 khối không còn chỗ
        stream.push(pcm_block(2))
    sink.gate.set()
    assert wait_for(lambda: len(sink.chunks) == 1 + capacity)
    code, report = harness.stop()
    assert report["chunks_total"] == 1 + capacity + 5
    assert report["chunks_dropped"] == 5
    # Khối rơi vẫn chiếm số seq: bên nhận thấy chỗ nhảy.
    assert [c["seq"] for c in sink.chunks] == [0] + list(range(6, 6 + capacity))
    assert [n["detail"] for n in harness.notices.with_code("audio_dropped")] == ["5"]
    assert [r["count"] for r in harness.log.events("chunk_dropped")] == [5]


def test_drop_notices_and_logs_are_throttled_but_log_is_flushed_at_stop(make_harness):
    harness = started(make_harness)
    stream, sink = harness.backend.stream, harness.chunks
    capacity = harness.config.queue_max_blocks
    for round_no, batch in enumerate((5, 3), start=1):
        sink.gate.clear()
        sink.entered.clear()
        stream.push(pcm_block(1))
        assert sink.entered.wait(5)
        for _ in range(capacity + batch):
            stream.push(pcm_block(2))
        sink.gate.set()
        assert wait_for(lambda: len(sink.chunks) == round_no * (1 + capacity))
    code, report = harness.stop()
    assert report["chunks_dropped"] == 8
    assert [n["detail"] for n in harness.notices.with_code("audio_dropped")] == ["5"]  # lần 2 nằm trong khoảng tối thiểu
    assert [r["count"] for r in harness.log.events("chunk_dropped")] == [5, 3]


def test_input_overflow_flag_counts_as_dropped_chunk(make_harness):
    harness = started(make_harness)
    stream = harness.backend.stream
    stream.push(pcm_block(1))
    stream.push(pcm_block(2), overflow=True)
    stream.push(pcm_block(3))
    assert wait_for(lambda: len(harness.chunks.chunks) == 3)
    assert [c["seq"] for c in harness.chunks.chunks] == [0, 2, 3]
    report = harness.stop()[1]
    assert report["chunks_total"] == 4 and report["chunks_dropped"] == 1


def test_device_loss_then_recovery_keeps_seq_continuous(make_harness):
    devices = [make_device(0, "Mic", "WASAPI", 16000, is_default=True)]
    harness = started(make_harness, FakeBackend(devices))
    first = harness.backend.stream
    first.push(pcm_block(1))
    first.push(pcm_block(2))
    assert wait_for(lambda: len(harness.chunks.chunks) == 2)
    # Cắm rút làm đổi chỉ số thiết bị: phải chọn lại theo tên + host API.
    harness.backend.devices = [make_device(7, "Mic", "WASAPI", 16000, is_default=True)]
    first.kill()
    assert wait_for(lambda: harness.notices.with_code("mic_recovered"))
    assert first.closed and len(harness.backend.streams) == 2
    assert harness.backend.open_calls[-1][0] == 7
    harness.backend.stream.push(pcm_block(3))
    assert wait_for(lambda: len(harness.chunks.chunks) == 3)
    assert [c["seq"] for c in harness.chunks.chunks] == [0, 1, 2]
    codes = [n["code"] for n in harness.notices.notices]
    assert codes.index("mic_lost") < codes.index("mic_recovered")
    assert [r["event"] for r in harness.log.records if r["event"].startswith("device_")] == [
        "device_opened", "device_lost", "device_recovered",
    ]
    assert harness.stop()[1]["chunks_dropped"] == 0


def test_device_that_never_returns_can_still_be_stopped(make_harness):
    harness = started(make_harness)
    harness.backend.fail_open = True
    harness.backend.stream.kill()
    assert wait_for(lambda: harness.notices.with_code("mic_lost"))
    assert wait_for(lambda: len(harness.backend.open_calls) >= 4)  # nó cứ thử mở lại
    code, report = harness.stop()
    assert code == 200
    assert harness.notices.with_code("mic_recovered") == []


def test_recovery_resets_resampler_and_checks_quality_again(make_harness):
    backend = FakeBackend([make_device(0, "Mic", "WASAPI", 8000, is_default=True)])
    harness = started(make_harness, backend)
    backend.stream.kill()
    assert wait_for(lambda: harness.notices.with_code("mic_recovered"))
    assert len(harness.notices.with_code("low_quality_microphone")) == 2
    harness.stop()


def test_digital_silence_notice_once_per_episode(make_harness):
    harness = started(make_harness)
    stream = harness.backend.stream
    needed = -(-harness.config.digital_silence_notice_ms // harness.config.chunk_ms) + 1
    for _ in range(needed * 2):
        stream.push(pcm_block(0))
    assert wait_for(lambda: len(harness.chunks.chunks) == needed * 2)
    assert len(harness.notices.with_code("mic_silent")) == 1
    stream.push(pcm_block(1))  # có mẫu khác 0: kết thúc đợt
    for _ in range(needed):
        stream.push(pcm_block(0))
    assert wait_for(lambda: len(harness.chunks.chunks) == needed * 3 + 1)
    assert len(harness.notices.with_code("mic_silent")) == 2
    harness.stop()


def test_single_nonzero_sample_resets_silence_run(make_harness):
    # E-009b C4 (N3 của audit E-009): khi máy bận, hàng đợi 64 khối của callback đầy và khối mang mẫu khác 0 có thể bị bỏ, nên đợt
    # im lặng dài ra và mic_silent phát đúng theo thiết kế (mã đúng, test sai). Hàng đợi đủ lớn cho cả 3 * needed khối để không khối nào bị bỏ,
    # và chờ tới khi chunks + dropped = số khối đã đẩy (không giả định không bỏ khối).
    queue_max = 4096
    harness = started(make_harness, config=build_config(queue_max_blocks=queue_max))
    stream = harness.backend.stream
    needed = -(-harness.config.digital_silence_notice_ms // harness.config.chunk_ms)
    pushed = needed * 3
    assert pushed < queue_max
    for i in range(pushed):
        block = np.zeros(BLOCK_FRAMES, dtype="<i2")
        if i % (needed - 1) == 0:
            block[7] = 1
        stream.push(block.tobytes())
    assert wait_for(lambda: len(harness.chunks.chunks) + sum(e.get("count", 0) or 0 for e in harness.log.events("chunk_dropped")) == pushed)
    code, report = harness.stop()
    assert code == 200 and report["chunks_dropped"] == 0 and harness.log.events("chunk_dropped") == []
    assert harness.notices.with_code("mic_silent") == []


def test_device_selected_by_name_and_host_api_not_index(make_harness):
    devices = [
        make_device(0, "Mic", "MME", 44100, is_default=True),
        make_device(5, "Mic", "WASAPI", 48000),
        make_device(6, "Other", "WASAPI", 48000),
    ]
    for host_api, name, expected in [("WASAPI", "Mic", 5), ("MME", "Mic", 0), (None, "Mic", 0), (None, None, 0), (None, "Other", 6)]:
        backend = FakeBackend(list(devices))
        harness = make_harness(backend=backend)
        assert harness.start(start_payload(device_name=name, host_api=host_api)) == (200, None)
        assert backend.open_calls[0][0] == expected
        harness.cleanup()
    for name, host_api in [("Nope", None), ("Mic", "WDM-KS"), (None, "WASAPI")]:
        harness = make_harness(backend=FakeBackend(list(devices)))
        code, body = harness.start(start_payload(device_name=name, host_api=host_api))
        assert code == 424 and body["code"] == "ERR_DEVICE_UNAVAILABLE"


def test_falls_back_to_two_channels_and_averages(make_harness):
    backend = FakeBackend([make_device(0, "Mic", "WASAPI", 16000, channels=2, is_default=True)])
    backend.reject_channels = {1}
    harness = started(make_harness, backend)
    assert [c[2] for c in backend.open_calls] == [1, 2]
    block = np.empty(BLOCK_FRAMES * 2, dtype="<i2")
    block[0::2], block[1::2] = 1000, 3000
    backend.stream.push(block.tobytes())
    assert wait_for(lambda: harness.chunks.chunks)
    assert set(np.frombuffer(harness.chunks.chunks[0]["pcm"], dtype="<i2").tolist()) == {2000}
    assert harness.log.events("device_opened")[0]["detail"].endswith("ch=2")
    harness.stop()


def test_mono_only_device_rejecting_one_channel_is_424(make_harness):
    backend = FakeBackend([make_device(0, "Mic", "WASAPI", 16000, channels=1, is_default=True)])
    backend.reject_channels = {1}
    code, body = make_harness(backend=backend).start(start_payload())
    assert code == 424 and len(backend.open_calls) == 1


def test_stereo_mix_does_not_overflow_int16(make_harness):
    backend = FakeBackend([make_device(0, "Mic", "WASAPI", 16000, channels=2, is_default=True)])
    backend.reject_channels = {1}
    harness = started(make_harness, backend)
    backend.stream.push(np.full(BLOCK_FRAMES * 2, 32767, dtype="<i2").tobytes())
    assert wait_for(lambda: harness.chunks.chunks)
    assert set(np.frombuffer(harness.chunks.chunks[0]["pcm"], dtype="<i2").tolist()) == {32767}
    harness.stop()


def test_rejecting_sink_and_failing_notice_sink_do_not_stop_microphone(make_harness):
    from ca_support import NoticeCollector

    sink = Collector(reject=lambda c: (409, {"code": "ERR_CONFLICT", "message": "x", "details": None}) if c["seq"] == 1 else None)
    harness = started(make_harness, chunk_sink=sink, notice_sink=NoticeCollector(fail=True))
    for _ in range(4):
        harness.backend.stream.push(pcm_block(9))
    assert wait_for(lambda: len(sink.chunks) == 3)
    code, report = harness.stop()
    assert report["chunks_total"] == 4 and report["chunks_dropped"] == 1


def test_no_audio_bytes_reach_the_event_log_or_disk(make_harness, tmp_path):
    before = sorted(p.name for p in tmp_path.rglob("*"))
    harness = started(make_harness)
    for _ in range(5):
        harness.backend.stream.push(pcm_block(77))
    assert wait_for(lambda: len(harness.chunks.chunks) == 5)
    harness.stop()
    assert sorted(p.name for p in tmp_path.rglob("*")) == before
    for record in harness.log.records:
        assert not any(isinstance(v, (bytes, bytearray)) for v in record.values())


def test_second_microphone_start_is_conflict_and_stop_frees_it(make_harness):
    harness = started(make_harness)
    assert harness.start(start_payload(session_id="s20261020T095301-ffff"))[0] == 409
    assert harness.stop()[0] == 200
    assert harness.start(start_payload(session_id="s20261020T095301-ffff"))[0] == 200
    assert harness.stop("s20261020T095301-ffff")[0] == 200
