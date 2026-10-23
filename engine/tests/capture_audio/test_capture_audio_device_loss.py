"""capture_audio: khóa việc xả hàng đợi khi mất thiết bị (E-002b Việc 4; chỉ test, mã workflow chỉ đọc)."""
from __future__ import annotations

from ca_support import FakeBackend, NoticeCollector, make_device, start_payload, wait_for
from test_capture_audio_mic import pcm_block


class LateCallbackOnLoss(NoticeCollector):
    """Khi nhận `mic_lost`, một callback muộn của luồng cũ vẫn đẩy thêm một khối vào hàng đợi.

    `mic_lost` được phát từ thread thu, sau khi hàng đợi đã rỗng và trước vòng xả của `_on_device_lost`;
    khối đẩy vào đây là khối cũ duy nhất còn nằm trong hàng đợi lúc xả.
    """

    def __init__(self) -> None:
        super().__init__()
        self.old_stream = None
        self.stale = pcm_block(99)

    def __call__(self, notice: dict):
        super().__call__(notice)
        if notice["code"] == "mic_lost" and self.old_stream is not None:
            self.old_stream.push(self.stale)


def test_stale_blocks_are_flushed_when_the_device_is_lost(make_harness):
    notices = LateCallbackOnLoss()
    devices = [make_device(0, "Mic", "WASAPI", 16000, is_default=True)]
    harness = make_harness(backend=FakeBackend(devices), notice_sink=notices)
    assert harness.start(start_payload()) == (200, None)
    first = harness.backend.stream
    notices.old_stream = first
    first.push(pcm_block(1))
    assert wait_for(lambda: len(harness.chunks.chunks) == 1)

    first.kill()
    assert wait_for(lambda: notices.with_code("mic_recovered"))
    assert len(harness.backend.streams) == 2
    harness.backend.stream.push(pcm_block(3))
    assert wait_for(lambda: len(harness.chunks.chunks) >= 2)
    harness.stop()

    values = [int.from_bytes(c["pcm"][:2], "little", signed=True) for c in harness.chunks.chunks]
    assert values == [1, 3]  # không có khối cũ (99) nào được gửi sau khi mở lại
    assert [c["seq"] for c in harness.chunks.chunks] == [0, 1]  # seq liên tục, khối xả không chiếm số
    codes = notices.codes()
    assert codes.index("mic_lost") < codes.index("mic_recovered")
    assert codes.count("mic_lost") == 1 and codes.count("mic_recovered") == 1
