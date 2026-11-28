"""E-034 (D19, hợp đồng 2.8.0 làm rõ 28/11): bộ đệm trước (pre-roll) của làn đóng cổng. VAD và mô hình giả; chạy được ở mọi nơi.

VAD ghi lại mọi mẫu nó nhận; mỗi khối thử là một hằng số riêng (khối i có giá trị (i + 1) * 100) nên đọc ngược được khối nào, theo thứ tự nào, vào VAD.
"""
from __future__ import annotations

import os

import numpy as np
import pytest

from rs_support import CHUNK_MS, CHUNK_SAMPLES, SESSION_ID, FakeVad, chunk_payload, wait_for
from workflows.recognize_speech import services

UNIT = 50  # giá trị mẫu của khối i = (i + 1) * UNIT


class RecordingVad(FakeVad):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.chunks: list[np.ndarray] = []

    def accept(self, samples):
        self.chunks.append(np.array(samples))
        super().accept(samples)

    def ids(self) -> list[int]:
        """Danh sách chỉ số khối đã vào VAD, theo thứ tự (mỗi khối thử là hằng số)."""
        out = []
        for c in self.chunks:
            assert float(c.min()) == float(c.max()), "chunk is not constant (zero padding or mixed chunk fed)"
            out.append(round(float(c[0]) * 32768 / UNIT) - 1)
        return out


def const_chunk(i: int) -> np.ndarray:
    return np.full(CHUNK_SAMPLES, (i + 1) * UNIT, np.int16)


def make(make_harness, pre_roll_ms: int, script=()):
    harness = make_harness(list(script), cfg={"pre_roll_ms": pre_roll_ms})
    harness.vad.__class__ = RecordingVad
    harness.vad.chunks = []
    assert harness.begin() == (200, None)
    assert harness.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": None}) == (200, None)
    return harness


def send(harness, i: int) -> None:
    code, body = harness.router.accept_audio(chunk_payload(i, const_chunk(i)))
    assert (code, body) == (200, None)


def gate(harness, lane) -> None:
    assert harness.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": lane}) == (200, None)


def test_ring_cap_drops_oldest(make_harness):
    harness = make(make_harness, 300)  # 300 ms = 10 khối
    for i in range(20):
        send(harness, i)
    gate(harness, 1)
    send(harness, 20)
    assert wait_for(lambda: len(harness.vad.chunks) >= 11)
    assert harness.vad.ids() == list(range(10, 21))  # đúng 10 khối mới nhất của bộ đệm, rồi khối mới
    assert harness.failures == []


def test_ring_never_exceeds_cap_in_samples(make_harness):
    harness = make(make_harness, 100)  # 3 khối (90 ms) vừa; khối thứ tư làm vượt 100 ms -> bỏ khối cũ
    for i in range(10):
        send(harness, i)
    gate(harness, 1)
    send(harness, 10)
    assert wait_for(lambda: len(harness.vad.chunks) >= 4)
    replayed = harness.vad.ids()[:-1]
    assert len(replayed) * CHUNK_MS <= 100 and replayed == [7, 8, 9]


def test_pre_roll_zero_is_the_old_path(make_harness):
    harness = make(make_harness, 0)
    for i in range(20):
        send(harness, i)
    gate(harness, 1)
    for i in range(20, 23):
        send(harness, i)
    assert wait_for(lambda: len(harness.vad.chunks) >= 3)
    assert harness.vad.ids() == [20, 21, 22]  # khối của lúc đóng cổng bị bỏ y như trước
    run = harness.router._service._sessions[SESSION_ID].runs[1]
    assert len(run._pre_roll) == 0 and run._pre_roll_samples == 0


def test_replay_order_and_stream_ms(make_harness):
    # VAD giả: câu nói từ mẫu cục bộ 0, tức khối đầu của bộ đệm. start_stream_ms phải là stream_ms của khối đó, không âm, không đệm số 0.
    harness = make(make_harness, 300, script=[(0, 600)])
    for i in range(40):
        send(harness, i)
    gate(harness, 1)
    for i in range(40, 70):
        send(harness, i)
    assert wait_for(lambda: len(harness.finals) >= 1)
    assert harness.end() == (200, None)
    ids = harness.vad.ids()
    assert ids[:10] == list(range(30, 40)) and ids == sorted(set(ids))  # tăng ngặt: không trùng, không số 0 xen
    final = harness.finals[0]
    assert final["start_stream_ms"] == 30 * CHUNK_MS >= 0
    assert final["end_stream_ms"] > final["start_stream_ms"]
    assert harness.failures == []


def test_midstream_start_has_no_zero_padding(make_harness):
    harness = make(make_harness, 300)
    for i in range(500, 520):  # làn đóng bắt đầu giữa dòng (stream_ms = 15 s)
        send(harness, i)
    gate(harness, 1)
    send(harness, 520)
    assert wait_for(lambda: len(harness.vad.chunks) >= 11)
    assert harness.vad.ids() == list(range(510, 521))
    assert sum(len(c) for c in harness.vad.chunks) == 11 * CHUNK_SAMPLES  # không đệm quãng 15 s đã trôi qua


def test_gate_flapping_never_replays_a_sample_twice(make_harness):
    harness = make(make_harness, 300)
    seq = 0
    for _ in range(4):
        for _ in range(6):
            send(harness, seq)
            seq += 1
        gate(harness, 1)
        send(harness, seq)
        seq += 1
        gate(harness, None)
    for _ in range(3):
        send(harness, seq)
        seq += 1
    gate(harness, 1)
    send(harness, seq)
    assert wait_for(lambda: len(harness.vad.chunks) >= 4 * 7 + 4)
    ids = harness.vad.ids()
    assert ids == sorted(set(ids)), ids  # mỗi khối vào VAD tối đa một lần, đúng thứ tự
    assert harness.failures == []


def test_null_gate_every_lane_buffers_and_nothing_reaches_vad(make_harness):
    harness = make(make_harness, 300)
    for i in range(15):
        send(harness, i)
    run = harness.router._service._sessions[SESSION_ID].runs[1]
    assert wait_for(lambda: run._pre_roll_samples == 10 * CHUNK_SAMPLES and run.queue.empty())
    assert harness.vad.chunks == [] and len(run._pre_roll) == 10 and run._pre_roll_samples == 10 * CHUNK_SAMPLES


def test_stop_with_buffered_lane_commits_nothing(make_harness, tmp_path):
    harness = make(make_harness, 600, script=[(0, 300)])
    for i in range(30):
        send(harness, i)
    assert harness.end() == (200, None)
    assert harness.finals == [] and harness.partials == [] and harness.failures == []
    assert harness.vad.chunks == []  # bộ đệm của làn đóng không bao giờ thành câu
    assert harness.model.calls == []


def test_nothing_written_to_disk(make_harness, tmp_path):
    harness = make_harness([], cfg={"pre_roll_ms": 600})
    harness.vad.__class__ = RecordingVad
    harness.vad.chunks = []
    assert harness.begin() == (200, None)
    before = sorted(str(p) for p in tmp_path.rglob("*"))
    cwd_before = sorted(os.listdir("."))
    assert harness.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": None}) == (200, None)
    for i in range(30):
        send(harness, i)
    gate(harness, 1)
    send(harness, 30)
    assert wait_for(lambda: len(harness.vad.chunks) >= 21)
    assert harness.end() == (200, None)
    assert sorted(str(p) for p in tmp_path.rglob("*")) == before
    assert sorted(os.listdir(".")) == cwd_before
    for event in harness.log.events:  # nhật ký không mang âm thanh
        assert not any(isinstance(v, (bytes, bytearray, np.ndarray)) for v in event.values())


def test_bite_without_replay_the_order_test_goes_red(make_harness, monkeypatch):
    """Phép cắn: tắt bước nạp bộ đệm thì kỳ vọng của test giới hạn/thứ tự không còn đúng (test nạp phải đỏ)."""
    monkeypatch.setattr(services._Run, "_replay_pre_roll", lambda self: self._clear_pre_roll())
    harness = make(make_harness, 300)
    for i in range(20):
        send(harness, i)
    gate(harness, 1)
    send(harness, 20)
    assert wait_for(lambda: len(harness.vad.chunks) >= 1)
    assert harness.vad.ids() != list(range(10, 21))  # test_ring_cap_drops_oldest sẽ đỏ với mã bị tắt
    assert harness.vad.ids() == [20]
