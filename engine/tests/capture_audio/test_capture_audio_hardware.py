"""Kiểm trên micro thật. Bỏ qua mặc định; bật bằng biến môi trường LT_HARDWARE_TESTS=1 (không sửa pytest.ini)."""
from __future__ import annotations

import os
import time

import pytest

from ca_support import SESSION_ID, Collector, NoticeCollector, build_config, start_payload, wait_for
from workflows.capture_audio.routers import CaptureAudioRouter

pytestmark = pytest.mark.skipif(os.environ.get("LT_HARDWARE_TESTS") != "1", reason="needs a real microphone (LT_HARDWARE_TESTS=1)")

CAPTURE_SECONDS = 3


class _Log:
    def __init__(self):
        self.events = []

    def emit(self, stage, event, **kwargs):
        self.events.append((event, kwargs.get("detail"), kwargs.get("count")))


def test_default_microphone_for_a_few_seconds(capsys):
    config = build_config(queue_max_blocks=64, queue_poll_ms=20, reopen_interval_ms=1000, dropped_notice_min_interval_ms=5000, drop_log_interval_ms=1000)
    sink, notices, log = Collector(), NoticeCollector(), _Log()
    router = CaptureAudioRouter(config, log, sink, notices)
    expected = CAPTURE_SECONDS * 1000 // config.chunk_ms
    started = time.monotonic()
    assert router.start_capture(start_payload()) == (200, None)
    # Mở luồng thật mất vài trăm ms trước khi khối đầu tới: đợi đủ số khối của CAPTURE_SECONDS rồi mới dừng.
    wait_for(lambda: len(sink.chunks) >= expected, timeout=CAPTURE_SECONDS + 5)
    elapsed = time.monotonic() - started
    code, report = router.stop_capture({"session_id": SESSION_ID})
    with capsys.disabled():
        print(f"\nHW report={report} delivered={len(sink.chunks)} expected~{expected}")
        print(f"HW notices={[(n['code'], n['detail'], n['stream_ms']) for n in notices.notices]}")
        print(f"HW log={log.events}")
    assert code == 200
    assert report["chunks_total"] - report["chunks_dropped"] == len(sink.chunks)
    assert len(sink.chunks) >= expected
    assert CAPTURE_SECONDS - 0.5 <= elapsed <= CAPTURE_SECONDS + 3
    assert [c["seq"] for c in sink.chunks] == list(range(len(sink.chunks)))
    assert all(len(c["pcm"]) == config.chunk_bytes for c in sink.chunks)
