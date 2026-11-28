"""E-014a (hợp đồng 2.0.0): gốc stream_ms theo lần chạy, nhiều lần chạy (mỗi làn một), cổng làn, mô hình dùng chung, segment_id do bên ngoài cấp.

Chạy được cả Windows lẫn Linux: VAD, mô hình giả; không thiết bị âm thanh, không đường dẫn cứng.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path

import numpy as np
import pytest

from test_pre_roll import RecordingVad, const_chunk
from rs_support import (
    CHUNK_MS, CHUNK_SAMPLES, SESSION_ID, SPM, FakeClock, FakeEventLog, FakeModel, FakeVad, audio, chunk_payload,
    make_config, make_pack_dirs, pack_info, wait_for,
)
from workflows.recognize_speech.routers import RecognizeSpeechRouter

OTHER_SESSION = "s20261020T095300-ffff"


def length_text(seconds, n):
    return f"len{round(seconds * 1000)}"


class Lanes:
    """Router thật với VAD giả mỗi lần chạy một bộ (theo gói VAD của làn) và mô hình giả mỗi gói nhận dạng một bộ."""

    def __init__(self, tmp_path: Path, scripts: dict[int, list[list[tuple[int, int]]]], *, cfg: dict | None = None,
                 texts=None, silence_ms: int = 450):
        self.tmp_path = tmp_path
        self.clock = FakeClock()
        self.log = FakeEventLog()
        self.partials: list[dict] = []
        self.finals: list[dict] = []
        self.failures: list[dict] = []
        self.silence_ms = silence_ms
        self.scripts = {f"vad{lane}": list(items) for lane, items in scripts.items()}
        self.vads: dict[str, list[FakeVad]] = {}
        self.models: dict[str, FakeModel] = {}
        self.model_loads: list[str] = []
        self.texts = texts or {}
        self.config = make_config(**{"accept_block_timeout_ms": 5000, **(cfg or {})})
        self.router = RecognizeSpeechRouter(
            self.config, self.log, self.partials.append, self.finals.append, self.failures.append,
            model_factory=self._model_factory, vad_factory=self._vad_factory, clock=self.clock,
        )
        self.chunks_sent = 0

    def _model_factory(self, pack, required_files, num_threads, config):
        self.model_loads.append(pack.pack_id)
        model = FakeModel(self.clock, text_fn=self.texts.get(pack.pack_id, length_text))
        self.models[pack.pack_id] = model
        return model

    def _vad_factory(self, pack, required_files, config):
        queue_ = self.scripts.get(pack.pack_id, [])
        vad = FakeVad(queue_.pop(0) if queue_ else [], silence_ms=self.silence_ms)
        self.vads.setdefault(pack.pack_id, []).append(vad)
        return vad

    def payload(self, lane: int, *, asr_pack_id: str | None = None, session_id: str = SESSION_ID, partials: bool = False,
                language: str = "vi", asr_threads: int = 2) -> dict:
        vad_dir, asr_dir = make_pack_dirs(self.tmp_path)
        asr_id = asr_pack_id or f"asr{lane}"
        return {
            "session_id": session_id, "lane_id": lane, "language": language,
            "vad_pack": pack_info(vad_dir, kind="vad", engine_type="silero_vad", pack_id=f"vad{lane}"),
            "asr_pack": pack_info(asr_dir, kind="asr", engine_type="sherpa_offline_transducer", commit_mode="segment_redecode",
                                  languages=(language,), pack_id=asr_id),
            "punct_pack": None,
            "tuning": {"asr_threads": asr_threads, "mt_threads": 1, "partials_enabled": partials,
                       "partial_interval_min_ms": 300, "partial_interval_max_ms": 800},
            "log_text": False,
        }

    def begin(self, lane: int, **kwargs):
        return self.router.begin_recognition(self.payload(lane, **kwargs))

    def end(self, lane: int, session_id: str = SESSION_ID):
        return self.router.end_recognition({"session_id": session_id, "lane_id": lane})

    def gate(self, lane, session_id: str = SESSION_ID):
        return self.router.set_lane_gate({"session_id": session_id, "active_lane_id": lane})

    def feed(self, samples: np.ndarray, first_seq: int = 0) -> int:
        for i in range(len(samples) // CHUNK_SAMPLES):
            code, body = self.router.accept_audio(
                chunk_payload(first_seq + i, samples[i * CHUNK_SAMPLES:(i + 1) * CHUNK_SAMPLES]))
            assert (code, body) == (200, None), (code, body)  # không bao giờ rơi chunk, kể cả khi có làn tạm dừng
            self.chunks_sent += 1
        return first_seq + len(samples) // CHUNK_SAMPLES

    def of_lane(self, items: list[dict], lane: int) -> list[dict]:
        return [i for i in items if i["lane_id"] == lane]

    def cleanup(self):
        for lane in (1, 2):
            try:
                self.end(lane)
            except Exception:
                pass


@pytest.fixture
def make_lanes(tmp_path):
    made: list[Lanes] = []

    def factory(*args, **kwargs) -> Lanes:
        item = Lanes(tmp_path, *args, **kwargs)
        made.append(item)
        return item

    yield factory
    for item in made:
        item.cleanup()
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline and any(t.name.startswith("recognize-speech") for t in threading.enumerate()):
        time.sleep(0.01)
    assert not [t for t in threading.enumerate() if t.name.startswith("recognize-speech")]


# ======================= Việc 2: gốc stream_ms theo lần chạy =======================

@pytest.mark.parametrize("origin_ms", [30_000, 120_000, 600_000])
def test_run_starting_mid_stream_has_its_own_origin_and_is_not_zero_padded(make_lanes, origin_ms):
    lanes = make_lanes({1: [[(300, 2000)]]})
    assert lanes.begin(1) == (200, None)
    lanes.feed(audio(4000, [(300, 2000)]), first_seq=origin_ms // CHUNK_MS)
    assert lanes.end(1) == (200, None)
    vad = lanes.vads["vad1"][0]
    received = len(audio(4000)) 
    # số mẫu đẩy vào VAD = số mẫu thật nhận, không cộng quãng trước (phép cắn a)
    assert vad.fed == received
    # đầu ra vẫn là vị trí trong dòng của phiên: gốc + vị trí cục bộ (phép cắn b)
    assert [(f["start_stream_ms"], f["end_stream_ms"]) for f in lanes.finals] == [(origin_ms + 300, origin_ms + 2000)]
    assert lanes.models["asr1"].lengths == [1700 * SPM]
    assert [e["stream_ms"] for e in lanes.log.of("speech_start")] == [origin_ms + 300]
    assert [e["stream_ms"] for e in lanes.log.of("speech_end")] == [origin_ms + 2000]
    assert [e["stream_ms"] for e in lanes.log.of("final_emitted")] == [origin_ms + 2000]


def test_partials_and_forced_cut_use_stream_positions_when_started_mid_stream(make_lanes):
    lanes = make_lanes({1: [[(300, 15000)]]})
    origin_ms = 60_000
    assert lanes.begin(1, partials=True) == (200, None)
    lanes.feed(audio(16000, [(300, 15000)]), first_seq=origin_ms // CHUNK_MS)
    lanes.end(1)
    assert lanes.partials and all(p["start_stream_ms"] >= origin_ms + 300 for p in lanes.partials)
    assert lanes.partials[0]["start_stream_ms"] == origin_ms + 300
    assert any(f["forced_cut"] for f in lanes.finals)
    assert all(origin_ms < f["start_stream_ms"] < f["end_stream_ms"] for f in lanes.finals)
    assert [e["stream_ms"] for e in lanes.log.of("forced_cut")][0] > origin_ms


def test_stream_starting_at_zero_keeps_old_behaviour(make_lanes):
    lanes = make_lanes({1: [[(300, 2000)]]})
    lanes.begin(1)
    lanes.feed(audio(4000, [(300, 2000)]))
    lanes.end(1)
    assert [(f["start_stream_ms"], f["end_stream_ms"]) for f in lanes.finals] == [(300, 2000)]


def test_gap_inside_a_run_is_still_zero_padded(make_lanes):
    """Khối rơi giữa chừng (capture_audio) vẫn được lấp số 0; chỉ quãng TRƯỚC khối đầu tiên của lần chạy không bị lấp."""
    lanes = make_lanes({1: [[(300, 2000)]]})
    lanes.begin(1)
    first = audio(600)
    lanes.feed(first, first_seq=1000)
    skipped_chunks = 10
    resume_seq = 1000 + len(first) // CHUNK_SAMPLES + skipped_chunks
    lanes.feed(audio(300), first_seq=resume_seq)
    lanes.end(1)
    assert lanes.vads["vad1"][0].fed == len(first) + skipped_chunks * CHUNK_SAMPLES + len(audio(300))


# ======================= Việc 3: nhiều lần chạy, cổng làn =======================

def test_lane_id_is_on_every_partial_and_final_and_closed_lane_gets_no_audio(make_lanes):
    lanes = make_lanes({1: [[(300, 2000)]], 2: [[]]})
    assert lanes.begin(1, partials=True) == (200, None)
    assert lanes.begin(2, partials=True) == (200, None)
    lanes.feed(audio(4000, [(300, 2000)]))
    lanes.end(1)
    assert lanes.partials and all(p["lane_id"] == 1 for p in lanes.partials)
    assert [f["lane_id"] for f in lanes.finals] == [1]
    # làn 2 đóng cổng từ đầu: bỏ khối, không đẩy gì vào VAD, không mở đoạn
    assert lanes.vads["vad2"][0].fed == 0
    assert lanes.end(2) == (200, None)
    assert lanes.model_loads == ["asr1", "asr2"]


def test_pause_closes_the_open_sentence_through_the_vad_not_cut(make_lanes):
    """Phép cắn (c): làn tạm dừng PHẢI chốt nốt câu dở. Lời nói của làn 1 kết thúc ở 1200 ms, lệnh đổi tới lúc 1500 ms (VAD chưa dứt)."""
    # Kịch bản VAD của làn 2 tính theo thời gian CỤC BỘ của nó (gốc = khối đầu sau khi mở cổng, ở 1500 ms): 900-1800 cục bộ = 2400-3300 trong dòng.
    # pre-roll off: tests the gate mechanism itself (E-034, contract clarification 28/11)
    lanes = make_lanes({1: [[(300, 1200)], []], 2: [[(900, 1800)]]}, cfg={"pre_roll_ms": 0})
    lanes.begin(1)
    lanes.begin(2)
    next_seq = lanes.feed(audio(1500, [(300, 1200)]))
    assert lanes.gate(2) == (200, None)
    next_seq = lanes.feed(audio(3000), first_seq=next_seq)
    assert wait_for(lambda: len(lanes.of_lane(lanes.finals, 1)) == 1 and len(lanes.of_lane(lanes.finals, 2)) == 1)
    final = lanes.of_lane(lanes.finals, 1)[0]
    assert (final["start_stream_ms"], final["end_stream_ms"]) == (300, 1200)
    assert lanes.models["asr1"].lengths == [900 * SPM]  # chỉ âm thanh thật, không dính im lặng đệm
    second = lanes.of_lane(lanes.finals, 2)[0]
    assert (second["start_stream_ms"], second["end_stream_ms"]) == (1500 + 900, 1500 + 1800)
    assert lanes.end(1) == (200, None) and lanes.end(2) == (200, None)


def test_pause_flushes_a_sentence_the_vad_has_not_ended(make_lanes):
    """Người nói còn đang nói lúc đổi làn: câu vẫn được chốt (xả), không mất."""
    lanes = make_lanes({1: [[(300, 9000)], []], 2: [[]]})
    lanes.begin(1)
    lanes.begin(2)
    seq = lanes.feed(audio(1500, [(300, 9000)]))
    lanes.gate(2)
    lanes.feed(audio(1500, [(300, 9000)]), first_seq=seq)
    assert wait_for(lambda: len(lanes.of_lane(lanes.finals, 1)) == 1)
    final = lanes.of_lane(lanes.finals, 1)[0]
    assert final["start_stream_ms"] == 300 and final["end_stream_ms"] >= 1500 and final["text"].startswith("len")
    lanes.end(1)
    lanes.end(2)


def test_paused_lane_gets_no_more_audio_and_opens_no_new_segment(make_lanes):
    """Phép cắn (d): làn tạm dừng không được mở đoạn mới dù âm thanh sau đó có tiếng."""
    lanes = make_lanes({1: [[(300, 1200)], [(3000, 4000)]], 2: [[(900, 1800)]]})
    lanes.begin(1)
    lanes.begin(2)
    seq = lanes.feed(audio(1500, [(300, 1200)]))
    lanes.gate(2)
    lanes.feed(audio(3000, [(900, 1800)]), first_seq=seq)
    lanes.end(2)
    lanes.end(1)
    assert [f["lane_id"] for f in lanes.finals].count(1) == 1
    assert lanes.vads["vad1"][1].fed == 0  # VAD mới sau tạm dừng chưa nhận khối nào
    assert len(lanes.log.of("speech_start")) == 2  # một của mỗi làn


def test_resume_rebases_the_origin_and_does_not_pad_the_paused_span(make_lanes):
    # pre-roll off: tests the gate mechanism itself (E-034, contract clarification 28/11)
    lanes = make_lanes({1: [[(300, 1200)], [(300, 1200)]], 2: [[]]}, cfg={"pre_roll_ms": 0})
    lanes.begin(1)
    lanes.begin(2)
    seq = lanes.feed(audio(1500, [(300, 1200)]))
    lanes.gate(2)
    seq = lanes.feed(audio(6000), first_seq=seq)
    resume_ms = seq * CHUNK_MS
    assert lanes.gate(1) == (200, None)
    lanes.feed(audio(2400, [(300, 1200)]), first_seq=seq)
    lanes.end(1)
    lanes.end(2)
    assert wait_for(lambda: len(lanes.of_lane(lanes.finals, 1)) == 2)
    second = lanes.of_lane(lanes.finals, 1)[1]
    assert (second["start_stream_ms"], second["end_stream_ms"]) == (resume_ms + 300, resume_ms + 1200)
    assert lanes.vads["vad1"][1].fed == len(audio(2400))  # không đệm quãng đã tạm dừng


def test_chunks_queued_before_the_gate_change_are_processed_by_the_old_lane_in_order(make_lanes):
    """Thứ tự: khối vào hàng trước lệnh đổi cổng được làn cũ xử lý hết; khối sau đó làn cũ bỏ. Không rơi chunk."""
    # pre-roll off: tests the gate mechanism itself (E-034, contract clarification 28/11)
    lanes = make_lanes({1: [[]], 2: [[]]}, cfg={"pre_roll_ms": 0})
    lanes.begin(1)
    lanes.begin(2)
    hold = threading.Event()
    old_vad = lanes.vads["vad1"][0]
    old_vad.gate = hold  # luồng của làn 1 kẹt ở khối đầu: các khối sau xếp hàng
    seq = lanes.feed(audio(600))
    lanes.gate(2)
    lanes.feed(audio(600), first_seq=seq)
    hold.set()
    assert wait_for(lambda: len(lanes.vads["vad1"]) == 2)  # đã tạm dừng và dựng VAD mới
    assert old_vad.fed >= len(audio(600))  # 20 khối trước lệnh đã vào VAD cũ
    assert lanes.vads["vad2"][0].fed >= 0
    assert wait_for(lambda: lanes.vads["vad2"][0].fed == len(audio(600)))  # làn 2 chỉ nhận khối từ sau lệnh
    assert lanes.vads["vad1"][1].fed == 0


def test_set_lane_gate_null_closes_every_gate_and_errors(make_lanes):
    lanes = make_lanes({1: [[]], 2: [[]]})
    lanes.begin(1)
    lanes.begin(2)
    assert lanes.gate(None) == (200, None)
    lanes.feed(audio(300))
    assert wait_for(lambda: len(lanes.vads["vad1"]) == 2)
    assert lanes.vads["vad2"][0].fed == 0 and lanes.vads["vad1"][1].fed == 0
    assert lanes.gate(1) == (200, None)
    code, body = lanes.gate(3)
    assert code == 404 and body["code"] == "ERR_NOT_FOUND"
    code, body = lanes.gate(1, session_id=OTHER_SESSION)
    assert code == 404 and body["code"] == "ERR_NOT_FOUND"
    for bad in ({}, {"session_id": SESSION_ID}, {"session_id": SESSION_ID, "active_lane_id": 0},
                {"session_id": SESSION_ID, "active_lane_id": True}, {"session_id": SESSION_ID, "active_lane_id": 1, "x": 1},
                {"session_id": "nope", "active_lane_id": 1}):
        with pytest.raises(ValueError):
            lanes.router.set_lane_gate(bad)


def test_set_lane_gate_to_a_lane_that_was_ended_is_404(make_lanes):
    lanes = make_lanes({1: [[]], 2: [[]]})
    lanes.begin(1)
    lanes.begin(2)
    lanes.end(2)
    assert lanes.gate(2)[0] == 404


def test_end_one_lane_does_not_end_the_other(make_lanes):
    """Phép cắn (f): end_recognition theo lane_id."""
    lanes = make_lanes({1: [[(300, 1200)]], 2: [[]]})
    lanes.begin(1)
    lanes.begin(2)
    assert lanes.end(2) == (200, None)
    assert lanes.end(2)[0] == 404
    lanes.feed(audio(3000, [(300, 1200)]))
    assert lanes.end(1) == (200, None)
    assert [f["lane_id"] for f in lanes.finals] == [1]
    assert lanes.end(1)[0] == 404


def test_begin_conflicts_same_lane_and_other_session(make_lanes):
    lanes = make_lanes({1: [[]], 2: [[]]})
    assert lanes.begin(1) == (200, None)
    code, body = lanes.begin(1)
    assert code == 409 and body["code"] == "ERR_CONFLICT"
    assert lanes.begin(2) == (200, None)
    assert lanes.begin(2)[0] == 409
    assert lanes.begin(1, session_id=OTHER_SESSION)[0] == 409
    assert lanes.router.accept_audio(chunk_payload(0, session_id=OTHER_SESSION))[0] == 409


def test_both_lanes_share_one_model_instance_when_the_pack_is_the_same(make_lanes):
    """Phép cắn (e): không nạp bản sao thừa."""
    lanes = make_lanes({1: [[]], 2: [[]]})
    lanes.begin(1, asr_pack_id="shared")
    lanes.begin(2, asr_pack_id="shared")
    assert lanes.model_loads == ["shared"]
    lanes.end(2)
    lanes.begin(2, asr_pack_id="shared")
    assert lanes.model_loads == ["shared"]


def test_a_model_held_by_a_running_lane_is_never_evicted_from_the_cache(make_lanes):
    lanes = make_lanes({1: [[]], 2: [[]]}, cfg={"model_cache_max": 1})
    lanes.begin(1, asr_pack_id="a")
    lanes.begin(2, asr_pack_id="b")
    assert lanes.model_loads == ["a", "b"]
    lanes.end(1)
    lanes.begin(1, asr_pack_id="a")
    assert lanes.model_loads == ["a", "b"]  # a vẫn trong bộ nhớ đệm vì làn 1 giữ nó lúc nạp b


def test_one_counter_serves_the_whole_session_across_lanes(make_lanes):
    lanes = make_lanes({1: [[(300, 1200)], []], 2: [[(900, 1800)]]})
    lanes.begin(1)
    lanes.begin(2)
    seq = lanes.feed(audio(1500, [(300, 1200)]))
    lanes.gate(2)
    lanes.feed(audio(3000, [(900, 1800)]), first_seq=seq)
    assert wait_for(lambda: len(lanes.finals) == 2)
    assert sorted(f["segment_id"] for f in lanes.finals) == [1, 2]


def test_one_lane_failing_reports_once_and_the_other_lane_can_still_end(make_lanes):
    def boom(seconds, n):
        raise RuntimeError("decode exploded")

    lanes = make_lanes({1: [[(300, 1200)]], 2: [[]]}, texts={"asr1": boom})
    lanes.begin(1)
    lanes.begin(2)
    code = 200
    seq = 0
    while code == 200 and seq < 200:  # tới khi luồng lỗi làm accept trả 409 (phiên sẽ bị translate_live dừng)
        code, _ = lanes.router.accept_audio(chunk_payload(seq, audio(30, [(0, 30)])))
        seq += 1
        time.sleep(0.001)
    assert wait_for(lambda: len(lanes.failures) == 1)
    assert set(lanes.failures[0]) == {"session_id", "detail", "stream_ms"}
    assert lanes.router.accept_audio(chunk_payload(seq))[0] == 409
    assert lanes.end(2) == (200, None)  # làn 2 không bị kẹt
    assert lanes.end(1) == (200, None)
    assert len(lanes.failures) == 1


def test_two_lanes_use_two_background_threads_and_end_releases_them(make_lanes):
    before = threading.active_count()
    lanes = make_lanes({1: [[]], 2: [[]]})
    lanes.begin(1)
    lanes.begin(2)
    assert threading.active_count() - before == 2
    lanes.end(1)
    lanes.end(2)
    assert threading.active_count() == before


# ======================= E-014b Việc 1: luồng nền còn sống sau end (audit C4, R1-03) =======================

def _cached_packs(lanes) -> set[str]:
    return {key[0] for key in lanes.router._service._models}


def test_a_model_used_by_a_lingering_thread_is_not_evicted_until_the_thread_really_stops(make_lanes):
    lanes = make_lanes({1: [[]], 2: [[]], 3: [[]]}, cfg={"model_cache_max": 1, "end_join_timeout_ms": 100, "queue_poll_ms": 5})
    release = threading.Event()
    assert lanes.begin(1, asr_pack_id="a") == (200, None)
    lanes.vads["vad1"][0].gate = release  # luồng nền của làn 1 kẹt trong VAD khi nhận khối đầu
    lanes.router.accept_audio(chunk_payload(0, audio(30, [(0, 30)])))
    assert lanes.end(1) == (200, None)  # hết end_join_timeout_ms mà luồng còn sống
    assert lanes.begin(2, asr_pack_id="b", session_id=SESSION_ID) == (200, None)
    assert _cached_packs(lanes) == {"a", "b"}  # trần 1 nhưng "a" còn luồng đang dùng nên KHÔNG bị bỏ (phép cắn: bỏ ngay khi end)
    release.set()
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline and any(t.name == f"recognize-speech-{SESSION_ID}-1" for t in threading.enumerate()):
        time.sleep(0.01)
    lanes.end(2)
    assert lanes.begin(3, asr_pack_id="c") == (200, None)
    assert _cached_packs(lanes) <= {"c", "b"} and "a" not in _cached_packs(lanes)  # luồng đã dừng thật: "a" bị bỏ được
    lanes.end(3)


def test_a_new_session_may_share_the_model_of_a_lingering_thread_because_decoding_is_serialized(make_lanes):
    lanes = make_lanes({1: [[]], 2: [[]]}, cfg={"end_join_timeout_ms": 100, "queue_poll_ms": 5})
    release = threading.Event()
    lanes.begin(1, asr_pack_id="a")
    lanes.vads["vad1"][0].gate = release
    lanes.router.accept_audio(chunk_payload(0, audio(30, [(0, 30)])))
    lanes.end(1)
    assert lanes.begin(2, asr_pack_id="a") == (200, None)
    assert lanes.model_loads == ["a"]  # dùng chung bản đã nạp (_GuardedModel khóa giải mã), không nạp bản sao
    assert type(lanes.router._service._models[next(iter(lanes.router._service._models))]).__name__ == "_GuardedModel"
    release.set()


# ---- E-034 (hợp đồng 2.8.0, làm rõ 28/11): đối chiếu có bộ đệm trước (pre_roll_ms = 600), kỳ vọng chính xác ----
# Mỗi kịch bản trả về giá trị quan sát được; test đối chiếu so bằng đúng, test cắn chạy lại với pre_roll_ms = 0 và phải khác.

PRE_ROLL_MS = 600


def scenario_pause_close(make_lanes, pre_roll_ms: int):
    lanes = make_lanes({1: [[(300, 1200)], []], 2: [[(900, 1800)]]}, cfg={"pre_roll_ms": pre_roll_ms})
    lanes.begin(1)
    lanes.begin(2)
    next_seq = lanes.feed(audio(1500, [(300, 1200)]))
    assert lanes.gate(2) == (200, None)
    lanes.feed(audio(3000), first_seq=next_seq)
    assert wait_for(lambda: len(lanes.of_lane(lanes.finals, 1)) == 1 and len(lanes.of_lane(lanes.finals, 2)) == 1)
    first = lanes.of_lane(lanes.finals, 1)[0]
    second = lanes.of_lane(lanes.finals, 2)[0]
    result = ((first["start_stream_ms"], first["end_stream_ms"]), (second["start_stream_ms"], second["end_stream_ms"]))
    assert lanes.end(1) == (200, None) and lanes.end(2) == (200, None)
    return result


def test_pause_close_with_pre_roll_reopened_sentence_starts_600_ms_earlier(make_lanes):
    # Làn 2 mở cổng ở 1500 ms, gốc của nó là 1500 - 600 = 900; câu ở 900-1800 cục bộ -> 1800-2700 trong dòng (không pre-roll: 2400-3300).
    assert scenario_pause_close(make_lanes, PRE_ROLL_MS) == ((300, 1200), (2400 - PRE_ROLL_MS, 3300 - PRE_ROLL_MS))


def test_bite_pause_close_counterpart_fails_with_pre_roll_zero(make_lanes):
    observed = scenario_pause_close(make_lanes, 0)
    assert observed != ((300, 1200), (2400 - PRE_ROLL_MS, 3300 - PRE_ROLL_MS)) and observed == ((300, 1200), (2400, 3300))


def scenario_resume_rebase(make_lanes, pre_roll_ms: int):
    lanes = make_lanes({1: [[(300, 1200)], [(300, 1200)]], 2: [[]]}, cfg={"pre_roll_ms": pre_roll_ms})
    lanes.begin(1)
    lanes.begin(2)
    seq = lanes.feed(audio(1500, [(300, 1200)]))
    lanes.gate(2)
    seq = lanes.feed(audio(6000), first_seq=seq)
    resume_ms = seq * CHUNK_MS
    assert lanes.gate(1) == (200, None)
    lanes.feed(audio(2400, [(300, 1200)]), first_seq=seq)
    lanes.end(1)
    lanes.end(2)
    assert wait_for(lambda: len(lanes.of_lane(lanes.finals, 1)) == 2)
    second = lanes.of_lane(lanes.finals, 1)[1]
    fed = lanes.vads["vad1"][1].fed
    # đệm số 0 cho quãng tạm dừng = số mẫu VAD nhận - (pre-roll + 2400 ms âm thanh sau lệnh); phải bằng 0
    padded = fed - (len(audio(pre_roll_ms)) + len(audio(2400)))
    return resume_ms, (second["start_stream_ms"], second["end_stream_ms"]), padded


def test_resume_rebase_with_pre_roll_starts_600_ms_earlier_without_padding(make_lanes):
    resume_ms, span, padded = scenario_resume_rebase(make_lanes, PRE_ROLL_MS)
    assert resume_ms == 7500
    assert span == (7800 - PRE_ROLL_MS, 8700 - PRE_ROLL_MS) == (7200, 8100)
    assert padded == 0


def test_bite_resume_rebase_counterpart_fails_with_pre_roll_zero(make_lanes):
    resume_ms, span, padded = scenario_resume_rebase(make_lanes, 0)
    assert span != (7200, 8100) and span == (7800, 8700)


def scenario_queued_chunks(make_lanes, pre_roll_ms: int):
    lanes = make_lanes({1: [[]], 2: [[]]}, cfg={"pre_roll_ms": pre_roll_ms})
    lanes.begin(1)
    lanes.begin(2)
    old_vad, new_vad = lanes.vads["vad1"][0], lanes.vads["vad2"][0]
    for vad in (old_vad, new_vad):
        vad.__class__ = RecordingVad
        vad.chunks = []
    hold = threading.Event()
    old_vad.gate = hold  # luồng của làn 1 kẹt ở khối đầu: các khối sau xếp hàng

    def run(lo, hi):
        return np.concatenate([const_chunk(i) for i in range(lo, hi)])

    seq = lanes.feed(run(0, 40))  # 1200 ms trước lệnh
    lanes.gate(2)
    lanes.feed(run(40, 60), first_seq=seq)  # 600 ms sau lệnh
    hold.set()
    assert wait_for(lambda: len(lanes.vads["vad1"]) == 2)
    assert wait_for(lambda: len(new_vad.chunks) >= (40 if pre_roll_ms else 20))
    return old_vad.ids(), new_vad.ids(), lanes.vads["vad1"][1].fed


def test_queued_chunks_with_pre_roll_old_lane_in_order_new_lane_gets_exactly_600_ms_first(make_lanes):
    old_ids, new_ids, old_after = scenario_queued_chunks(make_lanes, PRE_ROLL_MS)
    assert old_ids == list(range(40))  # làn cũ xử lý đủ khối vào hàng trước lệnh, đúng thứ tự
    assert new_ids == list(range(20, 40)) + list(range(40, 60))  # đúng 600 ms đệm, rồi khối sau lệnh, đúng thứ tự, không mẫu trùng
    assert len(set(new_ids)) == len(new_ids) and old_after == 0


def test_bite_queued_chunks_counterpart_fails_with_pre_roll_zero(make_lanes):
    old_ids, new_ids, old_after = scenario_queued_chunks(make_lanes, 0)
    assert new_ids != list(range(20, 40)) + list(range(40, 60)) and new_ids == list(range(40, 60))
