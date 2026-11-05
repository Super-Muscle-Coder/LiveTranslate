"""R5-R9, R11, R13, R14: chuỗi VAD -> đoạn -> chữ tạm/câu chốt, với VAD và mô hình giả (không cần mô hình thật)."""
from __future__ import annotations

import pytest

from rs_support import SESSION_ID, SPM, FakeModel, audio, chunk_payload


def length_text(seconds, n):
    return f"len{round(seconds * 1000)}"


def test_one_utterance_gives_one_final_with_vad_boundaries(make_harness):
    h = make_harness(script=[(300, 2000)], model=FakeModel(text_fn=length_text))
    assert h.begin(partials=False) == (200, None)
    h.feed(audio(4000, [(300, 2000)]))
    assert h.end() == (200, None)
    assert h.finals == [{
        "session_id": SESSION_ID, "lane_id": 1, "segment_id": 1, "language": "vi", "text": "len1700",
        "start_stream_ms": 300, "end_stream_ms": 2000, "forced_cut": False,
    }]
    assert h.partials == []
    assert h.model.lengths == [1700 * SPM]


def test_start_comes_from_vad_segment_start_not_from_when_speech_was_reported(make_harness):
    h = make_harness(script=[(300, 2000)], onset_ms=500, model=FakeModel(text_fn=length_text))
    h.begin(partials=True, pmin=300, pmax=800)
    h.feed(audio(4000, [(300, 2000)]))
    h.end()
    assert h.partials and all(p["start_stream_ms"] == 300 for p in h.partials)
    assert h.finals[0]["start_stream_ms"] == 300
    assert h.log.of("speech_start")[0]["stream_ms"] == 300


def test_end_stream_ms_is_start_of_silence_not_when_vad_reported_it(make_harness):
    h = make_harness(script=[(0, 1000)], silence_ms=450)
    h.begin(partials=False)
    h.feed(audio(3000, [(0, 1000)]))
    h.end()
    assert h.finals[0]["end_stream_ms"] == 1000
    assert h.log.of("speech_end")[0]["stream_ms"] == 1000
    assert h.log.of("speech_end")[0]["value_ms"] == 1000.0


def test_two_utterances_get_increasing_segment_ids_and_each_only_its_own_audio(make_harness):
    h = make_harness(script=[(300, 1500), (2500, 3600)], model=FakeModel(text_fn=length_text))
    h.begin(partials=False)
    h.feed(audio(6000, [(300, 1500), (2500, 3600)]))
    h.end()
    assert [(f["segment_id"], f["start_stream_ms"], f["end_stream_ms"], f["text"]) for f in h.finals] == [
        (1, 300, 1500, "len1200"), (2, 2500, 3600, "len1100"),
    ]


def test_dropped_chunks_are_zero_filled_so_sample_positions_match_stream_ms(make_harness):
    h = make_harness(script=[(700, 1500)], model=FakeModel(text_fn=length_text))
    h.begin(partials=False)
    samples = audio(2400, [(700, 1500)])
    n = len(samples) // 480
    h.feed(samples[: 5 * 480], first_seq=0)
    for seq in range(15, n):  # seq 5..14 (300 ms) bị rơi ở capture_audio
        h.router.accept_audio(chunk_payload(seq, samples[seq * 480:(seq + 1) * 480]))
    h.end()
    assert h.vad.fed == n * 480
    assert [(f["start_stream_ms"], f["end_stream_ms"], f["text"]) for f in h.finals] == [(700, 1500, "len800")]
    assert h.model.lengths == [800 * SPM]


def test_repeated_or_backwards_seq_is_dropped(make_harness):
    h = make_harness(script=[])
    h.begin(partials=False)
    samples = audio(300)
    h.feed(samples)
    h.router.accept_audio(chunk_payload(9, samples[9 * 480:10 * 480]))
    h.router.accept_audio(chunk_payload(3, samples[3 * 480:4 * 480]))
    h.router.accept_audio(chunk_payload(10, samples[:480]))
    h.end()
    assert h.vad.fed == 11 * 480


def test_partials_are_spaced_by_interval_clamped_in_min_max(make_harness):
    # decode 0,05 s -> 2x = 100 ms -> kẹp lên min 300 ms
    h = make_harness(script=[(300, 4000)], model=FakeModel(delay_s=0.05, text_fn=lambda s, n: f"w{n}"))
    h.begin(pmin=300, pmax=800)
    h.feed(audio(5500, [(300, 4000)]))
    h.end()
    lengths = h.model.lengths[:-1]  # lần cuối là câu chốt
    gaps = [(b - a) / SPM for a, b in zip(lengths, lengths[1:])]
    assert len(lengths) >= 5 and set(gaps) == {300.0}, gaps
    assert [p["update_index"] for p in h.partials] == list(range(1, len(h.partials) + 1))


@pytest.mark.parametrize("delay,expected", [(0.2, 420.0), (0.5, 810.0), (0.0, 300.0)])
def test_slower_model_gives_sparser_partials_up_to_max(make_harness, delay, expected):
    h = make_harness(script=[(300, 6000)], model=FakeModel(delay_s=delay, text_fn=lambda s, n: f"w{n}"))
    h.begin(pmin=300, pmax=800)
    h.feed(audio(7000, [(300, 6000)]))
    h.end()
    lengths = h.model.lengths[:-1]
    gaps = [(b - a) / SPM for a, b in zip(lengths, lengths[1:])]
    assert gaps and set(gaps) == {expected}, gaps


def test_partial_interval_follows_audio_time_not_wall_time(make_harness):
    # Phát nhanh hơn thời gian thực (đồng hồ không chạy): vẫn một chữ tạm mỗi pmin ms âm thanh.
    h = make_harness(script=[(0, 3000)], model=FakeModel(text_fn=lambda s, n: f"w{n}"))
    h.begin(pmin=300, pmax=800)
    h.feed(audio(4000, [(0, 3000)]))
    h.end()
    assert 6 <= len(h.partials) <= 11


@pytest.mark.parametrize("kwargs", [{"partials": False}, {"commit_mode": "final_only"}])
def test_no_partials_when_disabled_or_final_only(make_harness, kwargs):
    h = make_harness(script=[(300, 2000)])
    h.begin(**kwargs)
    h.feed(audio(4000, [(300, 2000)]))
    h.end()
    assert h.partials == [] and len(h.finals) == 1 and h.model.lengths == [1700 * SPM]


def test_stable_prefix_update_index_and_revision_log(make_harness):
    texts = {1: "abc def", 2: "abc xyz uvw", 3: "abc xyz uvw rst"}
    h = make_harness(script=[(0, 3000)], model=FakeModel(text_fn=lambda s, n: texts.get(n, "abc xyz uvw rst")))
    h.begin(pmin=300, pmax=800)
    h.feed(audio(4000, [(0, 3000)]))
    h.end()
    first, second, third = h.partials[:3]
    assert (first["text"], first["stable_prefix_chars"], first["update_index"]) == ("abc def", 0, 1)
    assert (second["text"], second["stable_prefix_chars"], second["update_index"]) == ("abc xyz uvw", 3, 2)
    assert (third["stable_prefix_chars"], third["update_index"]) == (11, 3)
    assert {p["segment_id"] for p in h.partials} == {1}
    revised = h.log.of("partial_revised")
    assert [(e["stage"], e["count"], e["segment_id"]) for e in revised] == [("commit", 3, 1)]


def test_partial_and_final_use_punctuation_rule_final_only_gets_closing_dot(make_harness):
    h = make_harness(script=[(0, 2000)], model=FakeModel(text_fn=lambda s, n: "RỒI CŨNG HỖ TRỢ"))
    h.begin(needs_punctuation=True, pmin=300, pmax=800)
    h.feed(audio(3000, [(0, 2000)]))
    h.end()
    assert h.partials and {p["text"] for p in h.partials} == {"Rồi cũng hỗ trợ"}
    assert h.finals[0]["text"] == "Rồi cũng hỗ trợ."


def test_empty_text_consumes_no_segment_id(make_harness):
    h = make_harness(script=[(300, 1500), (2500, 3600)],
                     model=FakeModel(text_fn=lambda s, n: "" if n == 1 else "xin chào"))
    h.begin(partials=False)
    h.feed(audio(6000, [(300, 1500), (2500, 3600)]))
    h.end()
    assert [(f["segment_id"], f["text"]) for f in h.finals] == [(1, "xin chào")]
    assert h.log.of("final_emitted")[0]["segment_id"] == 1


def test_segment_with_partials_but_empty_final_still_closes_the_sentence(make_harness):
    h = make_harness(script=[(300, 2000)], model=FakeModel(text_fn=lambda s, n: "abc" if s < 1.6 else ""))
    h.begin(pmin=300, pmax=800)
    h.feed(audio(4000, [(300, 2000)]))
    h.end()
    assert h.partials and h.partials[0]["segment_id"] == 1
    assert [(f["segment_id"], f["text"]) for f in h.finals] == [(1, "")]


def test_forced_cuts_on_continuous_speech_at_lowest_energy_frames(make_harness):
    # 20 s nói liền. Khung im lặng ở 8100 ms (khối 270) và 16200 ms (khối 540) nằm trong 1,5 s cuối khi vượt 9 s.
    h = make_harness(script=[(0, 20000)], model=FakeModel(text_fn=length_text))
    h.begin(partials=False)
    h.feed(audio(22000, [(0, 20000)], quiet_chunks=(270, 540)))
    h.end()
    assert [(f["segment_id"], f["start_stream_ms"], f["end_stream_ms"], f["forced_cut"]) for f in h.finals] == [
        (1, 0, 8100, True), (2, 8100, 16200, True), (3, 16200, 20000, False),
    ]
    assert h.model.lengths == [8100 * SPM, 8100 * SPM, 3800 * SPM]  # không mẫu nào chốt hai lần hay bị mất
    assert [e["stream_ms"] for e in h.log.of("forced_cut")] == [8100, 16200]
    assert len(h.log.of("speech_start")) == 1 and len(h.log.of("speech_end")) == 1


def test_forced_cut_restarts_partials_for_the_new_piece(make_harness):
    h = make_harness(script=[(0, 20000)], model=FakeModel(text_fn=lambda s, n: f"w{round(s)}"))
    h.begin(pmin=300, pmax=800)
    h.feed(audio(22000, [(0, 20000)], quiet_chunks=(270, 540)))
    h.end()
    second = [p for p in h.partials if p["segment_id"] == 2]
    assert second and second[0]["update_index"] == 1 and second[0]["start_stream_ms"] == 8100
    assert [f["segment_id"] for f in h.finals] == [1, 2, 3]
    assert [f["forced_cut"] for f in h.finals] == [True, True, False]


def test_no_forced_cut_when_segment_not_longer_than_max(make_harness):
    h = make_harness(script=[(0, 8500)])
    h.begin(partials=False)
    h.feed(audio(10000, [(0, 8500)]))
    h.end()
    assert len(h.finals) == 1 and h.finals[0]["forced_cut"] is False and h.log.of("forced_cut") == []


def test_end_flushes_the_open_segment(make_harness):
    h = make_harness(script=[(300, 5000)], model=FakeModel(text_fn=length_text))
    h.begin(partials=False)
    h.feed(audio(2000, [(300, 2000)]))
    assert h.finals == []
    assert h.end() == (200, None)
    fed_ms = h.vad.fed // SPM
    assert h.vad.flushed
    assert [(f["start_stream_ms"], f["end_stream_ms"]) for f in h.finals] == [(300, fed_ms)]


def test_end_still_closes_the_segment_when_vad_flush_reports_nothing(make_harness):
    h = make_harness(script=[(300, 5000)], model=FakeModel(text_fn=length_text))
    h.vad.flush = lambda: None
    h.begin(partials=False)
    h.feed(audio(2000, [(300, 2000)]))
    h.end()
    assert [(f["start_stream_ms"], f["end_stream_ms"]) for f in h.finals] == [(300, h.vad.fed // SPM)]


def test_log_events_for_one_utterance_with_deterministic_clock(make_harness):
    h = make_harness(script=[(300, 2000)], model=FakeModel(delay_s=0.2, text_fn=length_text))
    h.begin(partials=False)
    h.feed(audio(4000, [(300, 2000)]))
    h.end()
    final = h.log.of("final_emitted")[0]
    assert (final["stage"], final["segment_id"], final["stream_ms"], final["session_id"]) == ("asr", 1, 2000, SESSION_ID)
    assert final["value_ms"] == pytest.approx(200.0, abs=0.5)
    assert final["detail"] == "decode_ms=200.0;lane=1"
    start = h.log.of("speech_start")[0]
    assert (start["stage"], start["stream_ms"], start["session_id"]) == ("vad", 300, SESSION_ID)


def test_first_partial_log_carries_time_to_first_partial(make_harness):
    h = make_harness(script=[(300, 3000)], model=FakeModel(delay_s=0.05, text_fn=lambda s, n: f"w{n}"))
    h.begin(pmin=300, pmax=800)
    h.feed(audio(4000, [(300, 3000)]))
    h.end()
    first = h.log.of("partial_emitted")[0]
    assert (first["stage"], first["segment_id"], first["stream_ms"], first["count"]) == ("asr", 1, 300, 1)
    assert first["value_ms"] == pytest.approx(50.0, abs=0.5)
    assert [e["count"] for e in h.log.of("partial_emitted")] == list(range(1, len(h.partials) + 1))


@pytest.mark.parametrize("log_text", [False, True])
def test_text_is_logged_only_when_log_text_is_true(make_harness, log_text):
    h = make_harness(script=[(300, 2000)], model=FakeModel(text_fn=lambda s, n: "bí mật"))
    h.begin(log_text=log_text, pmin=300, pmax=800)
    h.feed(audio(4000, [(300, 2000)]))
    h.end()
    texted = [e for e in h.log.events if e.get("text") is not None]
    if log_text:
        assert {e["event"] for e in texted} == {"partial_emitted", "final_emitted"}
    else:
        assert texted == [] and all("bí mật" not in repr(e) for e in h.log.events)
    assert h.partials and h.finals


def test_no_files_are_written_while_recognizing(make_harness, tmp_path):
    h = make_harness(script=[(300, 2000)])
    h.begin()
    before = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*"))
    h.feed(audio(4000, [(300, 2000)]))
    h.end()
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*")) == before
