"""capture_audio: mic_recovered khi tiếng trở lại sau mic_silent (E-011, F-1 của bản giao 70147a1)."""
from __future__ import annotations

import numpy as np

from ca_support import FakeBackend, make_device, start_payload, file_payload, write_wav, wait_for, FakeClock
from test_capture_audio_mic import pcm_block, started


def needed_blocks(harness) -> int:
    return -(-harness.config.digital_silence_notice_ms // harness.config.chunk_ms) + 1


def push_and_wait(harness, stream, blocks: list[bytes], already: int) -> int:
    for block in blocks:
        stream.push(block)
    total = already + len(blocks)
    assert wait_for(lambda: len(harness.chunks.chunks) == total)
    return total


def mic_codes(harness) -> list[str]:
    return [c for c in harness.notices.codes() if c in ("mic_silent", "mic_recovered", "mic_lost")]


def test_t1_long_silence_then_sound_gives_silent_then_recovered_once(make_harness):
    harness = started(make_harness)
    stream = harness.backend.stream
    n = needed_blocks(harness)
    push_and_wait(harness, stream, [pcm_block(0)] * n + [pcm_block(5)], 0)
    assert wait_for(lambda: harness.notices.with_code("mic_recovered"))
    push_and_wait(harness, stream, [pcm_block(5)] * 3, n + 1)
    assert mic_codes(harness) == ["mic_silent", "mic_recovered"]
    harness.stop()


def test_t2_short_zero_run_then_sound_gives_no_notice(make_harness):
    harness = started(make_harness)
    stream = harness.backend.stream
    short = needed_blocks(harness) - 3
    assert short > 0
    push_and_wait(harness, stream, [pcm_block(0)] * short + [pcm_block(5)] * 3, 0)
    assert mic_codes(harness) == []
    harness.stop()


def test_t3_two_long_silences_give_two_pairs(make_harness):
    harness = started(make_harness)
    stream = harness.backend.stream
    n = needed_blocks(harness)
    blocks = ([pcm_block(0)] * n + [pcm_block(5)] * 2) * 2
    push_and_wait(harness, stream, blocks, 0)
    assert wait_for(lambda: len(harness.notices.with_code("mic_recovered")) == 2)
    assert mic_codes(harness) == ["mic_silent", "mic_recovered", "mic_silent", "mic_recovered"]
    harness.stop()


def test_t4_silence_then_device_loss_gives_single_recovered(make_harness):
    devices = [make_device(0, "Mic", "WASAPI", 16000, is_default=True)]
    harness = started(make_harness, FakeBackend(devices))
    first = harness.backend.stream
    n = needed_blocks(harness)
    push_and_wait(harness, first, [pcm_block(0)] * n, 0)
    assert wait_for(lambda: harness.notices.with_code("mic_silent"))
    first.kill()
    assert wait_for(lambda: harness.notices.with_code("mic_recovered"))
    assert len(harness.backend.streams) == 2
    harness.backend.stream.push(pcm_block(7))
    assert wait_for(lambda: len(harness.chunks.chunks) == n + 1)
    harness.backend.stream.push(pcm_block(7))
    assert wait_for(lambda: len(harness.chunks.chunks) == n + 2)
    assert mic_codes(harness) == ["mic_silent", "mic_lost", "mic_recovered"]
    harness.stop()


def test_t5_continuous_sound_gives_no_silence_notices(make_harness):
    harness = started(make_harness)
    stream = harness.backend.stream
    n = needed_blocks(harness)
    push_and_wait(harness, stream, [pcm_block(5)] * (n * 2), 0)
    assert mic_codes(harness) == []
    harness.stop()


def test_t6_file_source_with_long_zero_run_is_unchanged(make_harness, tmp_path):
    harness = make_harness(clock=FakeClock())
    path = write_wav(tmp_path / "zeros.wav", 16000, np.zeros(16000 * 5, dtype=np.int16))
    assert harness.start(file_payload(path)) == (200, None)
    assert wait_for(lambda: harness.notices.with_code("source_ended"))
    assert mic_codes(harness) == []
    harness.stop()
