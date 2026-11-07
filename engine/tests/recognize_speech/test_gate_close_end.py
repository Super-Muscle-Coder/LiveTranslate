"""E-016: câu chốt trong lúc làn bị đóng cổng kết thúc ở âm thanh thật, không ở cuối quãng im lặng nội bộ của _settle.

VAD giả mô phỏng sherpa-onnx thật: đoạn hoàn tất có CẢ phần im lặng cuối (end = cuối tiếng + vad_min_silence). Chạy được ở mọi nơi (không cần mô hình).
"""
from __future__ import annotations

import pytest

from rs_support import CHUNK_MS, SESSION_ID, SPM, FakeVad, audio, wait_for


class TrailingSilenceVad(FakeVad):
    """Như FakeVad nhưng đoạn hoàn tất kéo dài tới hết im lặng cuối, giống front của VAD thật."""

    def accept(self, samples):
        before = len(self._pending)
        super().accept(samples)
        for i in range(before, len(self._pending)):
            a, b = self._pending[i]
            self._pending[i] = (a, b + self.silence_ms * SPM)


@pytest.mark.parametrize("tail_ms", [0, 30, 60, 90, 150, 300])
def test_gate_close_commits_once_and_ends_at_real_audio(make_harness, tail_ms):
    harness = make_harness([(300, 2000)])
    harness.vad.__class__ = TrailingSilenceVad
    assert harness.begin() == (200, None)
    samples = audio(2000 + tail_ms, [(300, 2000)])
    harness.feed(samples)
    real_end_ms = len(samples) // SPM
    assert harness.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": None}) == (200, None)
    assert wait_for(lambda: len(harness.finals) >= 1)
    assert harness.end() == (200, None)
    assert len(harness.finals) == 1 and harness.failures == []
    final = harness.finals[0]
    assert final["start_stream_ms"] == 300
    assert final["end_stream_ms"] <= real_end_ms, (final["end_stream_ms"], real_end_ms)
    assert final["end_stream_ms"] >= 2000 - CHUNK_MS
