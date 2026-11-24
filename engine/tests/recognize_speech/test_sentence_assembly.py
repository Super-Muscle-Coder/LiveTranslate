"""E-027: ghép câu theo nghĩa trong recognize_speech (punct_pack khác null), VAD / nhận dạng / dấu câu giả tất định.

Nhận dạng giả TaggedModel: biên độ của đoạn âm thanh chọn danh sách từ (3000 -> a1 a2 ..., 6000 -> b1 b2 ...), số từ = 2 từ mỗi giây âm thanh
(tiền tố nhất quán giữa chữ tạm và chữ chốt). Âm thanh hai lời: a-lời 300..2300 ms và b-lời 2800..4800 ms, bốn từ mỗi lời.
"""
from __future__ import annotations

import re

import numpy as np
import pytest

from rs_support import SESSION_ID, FakeModel, FakePunct, audio, wait_for
from workflows.recognize_speech.entities import stable_prefix_length

LISTS = {3000: [f"a{i}" for i in range(1, 40)], 6000: [f"b{i}" for i in range(1, 40)]}


class TaggedModel(FakeModel):
    def __init__(self, lists=None, rate: float = 2.0, **kwargs):
        super().__init__(**kwargs)
        self.lists = lists or LISTS
        self.rate = rate

    def decode(self, samples):
        with self._lock:
            self.calls.append(("tagged", len(samples)))
        amp = int(np.abs(samples).max() * 32768)
        key = min(self.lists, key=lambda a: abs(a - amp))
        return " ".join(self.lists[key][: int(len(samples) / 16000 * self.rate)])


def mix(total_ms, *parts):
    """Cộng các lời: parts = [((bắt đầu, kết thúc), biên độ)]."""
    out = np.zeros(-(-total_ms // 30) * 480, dtype=np.int32)
    for tone, amp in parts:
        out += audio(total_ms, [tone], amp=amp).astype(np.int32)
    return out.astype(np.int16)


def two_utterances(total_ms):
    return mix(total_ms, ((300, 2300), 3000), ((2800, 4800), 6000))


def make(make_harness, ends=None, *, model=None, script=((300, 2300), (2800, 4800)), cfg=None, punct_model=None, **begin):
    # E-027 test: kiểm bốn quy tắc gốc, nên V2 và V4 của E-029 tắt ở đây (M = 0, V2 tắt); test E-029 bật tường minh bằng cfg.
    cfg = {"assembly_min_meaning_words": 0, "assembly_forced_cut_confirm": False, **(cfg or {})}
    h = make_harness(script=list(script), model=model or TaggedModel(), cfg=cfg, punct_model=punct_model or FakePunct(ends or {}))
    begin.setdefault("partials", True)
    assert h.begin(pmin=300, pmax=800, punct={}, **begin) == (200, None)
    return h


def committed(h):
    out = []
    for e in h.log.of("sentence_committed"):
        fields = dict(part.split("=", 1) for part in e["detail"].split(";"))
        out.append({"segment_id": e["segment_id"], "stream_ms": e["stream_ms"], **fields})
    return out


# ---- một câu qua nhiều đoạn ASR ----

def test_sentence_spans_two_asr_segments_with_one_segment_id_and_one_final(make_harness):
    h = make(make_harness, {"b2": (".", 0.9)})
    h.feed(two_utterances(9000))
    h.end()
    first = [p for p in h.partials if p["segment_id"] == 1]
    assert first[0]["text"] == "A1" and first[-1]["text"] == "A1 a2 a3 a4 b1 b2 b3 b4"      # cùng một id qua cả hai đoạn ASR
    assert [f["text"] for f in h.finals] == ["A1 a2 a3 a4 b1 b2.", "B3 b4"]
    assert [f["segment_id"] for f in h.finals] == [1, 2]                                      # không có final riêng cho từng đoạn ASR
    assert committed(h)[0] == {"segment_id": 1, "stream_ms": h.finals[0]["end_stream_ms"], "reason": "model", "words": "6",
                               "segments": "2", "lookahead": "2", "mark": "."}


def test_update_index_counts_continuously_over_asr_segments_and_stable_prefix_is_the_common_prefix(make_harness):
    h = make(make_harness, {"b2": (".", 0.9)})
    h.feed(two_utterances(9000))
    h.end()
    for sid in (1, 2):
        mine = [p for p in h.partials if p["segment_id"] == sid]
        assert [p["update_index"] for p in mine] == list(range(1, len(mine) + 1))
        assert mine[0]["stable_prefix_chars"] == 0
        for before, after in zip(mine, mine[1:]):
            assert after["stable_prefix_chars"] == stable_prefix_length(before["text"], after["text"])
    assert all(p["stable_prefix_chars"] <= len(p["text"]) for p in h.partials)


def test_partial_text_is_ledger_plus_unstable_tail_without_marks_and_with_a_capital_first_letter(make_harness):
    h = make(make_harness, {})
    h.feed(two_utterances(9000))
    h.end()
    assert all(re.fullmatch(r"[A-Z]\w*( \w+)*", p["text"]) for p in h.partials)             # không dấu câu, chỉ chữ cái đầu hoa


def test_the_remainder_after_a_commit_opens_a_new_sentence_with_a_new_id_at_once(make_harness):
    h = make(make_harness, {"b2": (".", 0.9)})
    h.feed(two_utterances(9000))
    h.end()
    second = [p for p in h.partials if p["segment_id"] == 2]
    assert second and second[0]["text"] == "B3 b4" and second[0]["update_index"] == 1
    assert second[0]["start_stream_ms"] == h.finals[1]["start_stream_ms"] >= h.finals[0]["end_stream_ms"]


def test_final_times_are_estimates_inside_the_audio_and_do_not_overlap(make_harness):
    h = make(make_harness, {"b2": (".", 0.9)})
    h.feed(two_utterances(9000))
    h.end()
    f1, f2 = h.finals
    assert 300 <= f1["start_stream_ms"] < f1["end_stream_ms"] <= f2["start_stream_ms"] < f2["end_stream_ms"] <= 4800


# ---- lặng: mô hình xác nhận hoặc Y_max ----

def test_pause_confirmed_by_the_model_commits_when_the_vad_closes_the_segment(make_harness):
    h = make(make_harness, {"b2": (".", 0.95), "b4": ("", 0.8)})
    h.feed(two_utterances(5400))                                                              # VAD đóng đoạn b lúc 5250 ms; Y_max chưa tới
    h.end()
    assert [c["reason"] for c in committed(h)] == ["model", "pause"]
    assert h.finals[1]["text"] == "B3 b4." and committed(h)[1]["mark"] == "."               # dấu kết câu của mô hình thêm vào từ cuối


def test_pause_without_confirmation_waits_and_end_flushes_before_ymax(make_harness):
    h = make(make_harness, {"b2": (".", 0.95), "b4": ("", 0.2)})
    h.feed(two_utterances(5400))                                                              # 5400 < 4800 + 3000: chưa tới Y_max
    h.end()
    assert [c["reason"] for c in committed(h)] == ["model", "flush"]


def test_ymax_in_stream_time_commits_everything_when_no_word_arrives(make_harness):
    h = make(make_harness, {"b2": (".", 0.95), "b4": ("", 0.2)})
    h.feed(two_utterances(8000))                                                              # 4800 + 3000 = 7800 < 8000
    assert wait_for(lambda: len(h.finals) == 2)
    h.end()
    assert [c["reason"] for c in committed(h)] == ["model", "pause"]
    assert h.finals[1]["text"] == "B3 b4"                                                     # không ép dấu khi mô hình không xác nhận


def test_a_word_arriving_before_ymax_cancels_it(make_harness):
    h = make(make_harness, {"b2": (".", 0.95), "b4": ("", 0.2)}, script=[(300, 2300), (2800, 4800), (6000, 8000)])
    h.feed(mix(12000, ((300, 2300), 3000), ((2800, 4800), 6000), ((6000, 8000), 3000)))
    h.end()
    second = committed(h)[1]
    assert second["reason"] == "pause" and second["segments"] == "2" and second["words"] == "6"   # b3 b4 + bốn từ của lời thứ ba: một câu


# ---- xả ----

def test_end_flushes_the_open_sentence_with_the_model_marks(make_harness):
    h = make(make_harness, {"a2": (",", 0.1)})
    h.feed(two_utterances(1500))
    h.end()
    assert [c["reason"] for c in committed(h)] == ["flush"] and h.finals[0]["text"].startswith("A1 a2,")
    assert h.finals[0]["forced_cut"] is False


def test_closing_the_lane_gate_flushes_the_open_sentence(make_harness):
    h = make(make_harness, {})
    h.feed(two_utterances(2600))
    assert wait_for(lambda: h.vad.fed_ms >= 2580)
    assert h.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": None}) == (200, None)
    assert wait_for(lambda: h.finals)
    assert committed(h)[0]["reason"] == "flush"
    h.end()


def test_a_flushed_sentence_never_ends_after_the_real_audio(make_harness):
    h = make(make_harness, {}, script=[(300, 5000)])
    h.feed(audio(2600, [(300, 2600)], amp=3000))
    assert wait_for(lambda: h.vad.fed_ms >= 2580)
    h.router.set_lane_gate({"session_id": SESSION_ID, "active_lane_id": None})
    assert wait_for(lambda: h.finals)
    assert h.finals[0]["end_stream_ms"] <= 2610                                               # không tính im lặng nội bộ của _settle (E-016)
    h.end()


# ---- độ dài ----

def test_length_rule_sets_forced_cut_when_no_mark_can_be_used(make_harness):
    h = make(make_harness, {}, cfg={"assembly_max_ledger_words": 5}, script=[(0, 6000)])
    h.feed(audio(7000, [(0, 6000)], amp=3000))
    h.end()
    caps = [c for c in committed(h) if c["reason"] == "cap"]
    assert caps and caps[0]["lookahead"] == "2" and h.finals[0]["forced_cut"] is True and h.finals[0]["text"].count(" ") == 3


def test_length_rule_uses_a_settled_comma_and_is_not_a_forced_cut(make_harness):
    h = make(make_harness, {"a2": (",", 0.1)}, cfg={"assembly_max_ledger_words": 5}, script=[(0, 6000)])
    h.feed(audio(7000, [(0, 6000)], amp=3000))
    h.end()
    assert h.finals[0]["text"] == "A1 a2," and h.finals[0]["forced_cut"] is False and committed(h)[0]["mark"] == ","


# ---- nguồn chữ ----

def test_asr_punctuation_and_case_never_reach_the_ledger(make_harness):
    shouting = TaggedModel({3000: ["Xin,", "CHÀO", "các.", "Bạn?", "Tôi", "là"], 6000: ["B1"]})
    punct = FakePunct({})
    h = make(make_harness, model=shouting, punct_model=punct, needs_punctuation=True)
    h.feed(audio(4000, [(300, 3300)], amp=3000))
    h.end()
    assert punct.calls and all(w == w.lower() and not any(c in w for c in ".,?!") for words in punct.calls for w in words)
    assert punct.calls[-1][:3] == ("xin", "chào", "các")


@pytest.mark.parametrize("language,words", [
    ("vi", ["xin", "chào", "các", "bạn", "ơi", "nhé"]),
    ("ru", ["привет", "всем", "как", "дела", "у", "вас"]),
    ("en", ["hello", "everyone", "how", "are", "you", "today"]),
])
def test_same_rules_for_every_language(make_harness, language, words):
    h = make(make_harness, {words[2]: (".", 0.9)}, model=TaggedModel({3000: words, 6000: words}), language=language)
    h.feed(audio(5000, [(300, 3300)], amp=3000))
    h.end()
    assert h.finals[0]["language"] == language and h.finals[0]["text"].lower().rstrip(".").split() == words[:3]
    assert committed(h)[0]["reason"] == "model"


def test_final_only_pack_assembles_without_partials(make_harness):
    h = make(make_harness, {"a2": (".", 0.9)}, commit_mode="final_only", partials=False)
    h.feed(audio(4000, [(300, 3300)], amp=3000))
    h.end()
    assert h.partials == [] and h.finals and h.finals[0]["segment_id"] == 1 and h.finals[0]["text"].startswith("A1 a2.")


def test_log_text_off_keeps_text_out_of_the_log(make_harness):
    h = make(make_harness, {"b2": (".", 0.9)}, log_text=False)
    h.feed(two_utterances(9000))
    h.end()
    assert all(e.get("text") is None for e in h.log.events)


def test_log_text_on_puts_the_sentence_text_in_final_emitted_only(make_harness):
    h = make(make_harness, {"b2": (".", 0.9)}, log_text=True)
    h.feed(two_utterances(9000))
    h.end()
    assert [e["text"] for e in h.log.of("final_emitted")] == [f["text"] for f in h.finals]
    assert all(e.get("text") is None for e in h.log.of("sentence_committed") + h.log.of("punct_applied"))


def test_log_events_use_the_clarified_formats(make_harness):
    h = make(make_harness, {"b2": (".", 0.9)})
    h.feed(two_utterances(9000))
    h.end()
    assert all(re.fullmatch(r"reason=(model|pause|cap|flush);words=\d+;segments=\d+;lookahead=\d+;mark=(\.|\?|!|,|none)", e["detail"])
               for e in h.log.of("sentence_committed"))
    assert all(e["stage"] == "commit" and e["count"] >= 1 and e["detail"] == "lane=1" and e["value_ms"] >= 0 for e in h.log.of("punct_applied"))
    assert all(re.fullmatch(r"decode_ms=\d+\.\d;lane=1", e["detail"]) for e in h.log.of("final_emitted"))
    assert [e["segment_id"] for e in h.log.of("sentence_committed")] == [f["segment_id"] for f in h.finals]


def test_the_model_is_not_rerun_on_an_identical_window(make_harness):
    punct = FakePunct({})
    h = make(make_harness, punct_model=punct)
    h.feed(audio(3500, [(300, 3300)], amp=3000))
    h.end()
    assert len(punct.calls) >= 2 and all(a != b for a, b in zip(punct.calls, punct.calls[1:]))
    assert len(h.log.of("punct_applied")) == len(punct.calls)


# ---- lỗi ----

def test_punct_model_failure_while_running_does_not_fail_the_lane(make_harness):
    # E-031: lỗi mô hình dấu câu SAU khi đã nạp: không sập làn; ghi pack_load_failed một lần, ngừng gọi mô hình, làn vẫn chốt câu.
    punct = FakePunct({}, fail_on_call=2)
    h = make(make_harness, punct_model=punct)
    h.feed(audio(4000, [(300, 3300)], amp=3000))
    h.end()
    assert h.failures == []
    (event,) = h.log.of("pack_load_failed")
    assert event["detail"] == "punct@1;attempt=1/1;RuntimeError: punct exploded"
    assert len(punct.calls) == 2 and h.finals


# ---- E-029: V2 (xác nhận bằng mô hình ở chỗ cắt cưỡng bức) và V4 (M từ tối thiểu) qua router ----

def _forced_run(make_harness, ends, cfg=None):
    h = make(make_harness, ends, script=[(0, 20000)], cfg={"assembly_forced_cut_confirm": True, **(cfg or {})}, partials=False,
             model=TaggedModel({3000: [f"a{i}" for i in range(1, 80)]}))
    h.feed(audio(22000, [(0, 20000)], amp=3000, quiet_chunks=(270, 540)))
    h.end()
    return h


def test_v2_forced_cut_confirmed_by_the_model_commits_at_the_cut(make_harness):
    h = _forced_run(make_harness, {"a16": ("", 0.9)})                       # đoạn ASR đầu (0-8100 ms) có 16 từ
    first = committed(h)[0]
    assert first["reason"] == "pause" and first["words"] == "16" and first["mark"] == "." and first["segments"] == "1"
    assert h.finals[0]["text"].endswith("A16.") or h.finals[0]["text"].endswith("a16.")


def test_v2_forced_cut_below_theta_does_not_commit_and_y_max_never_fires(make_harness):
    h = _forced_run(make_harness, {"a16": ("", 0.69)})
    assert [c["reason"] for c in committed(h)].count("pause") == 0         # không có nhánh Y_max ở cắt cưỡng bức


def test_v2_disabled_by_configuration_gives_e027_behaviour(make_harness):
    h = _forced_run(make_harness, {"a16": ("", 0.95)}, cfg={"assembly_forced_cut_confirm": False})
    assert "pause" not in [c["reason"] for c in committed(h)]


def test_v4_blocks_a_short_meaning_sentence_in_the_router(make_harness):
    h = make(make_harness, {"a2": (".", 0.95)}, cfg={"assembly_min_meaning_words": 4})   # "a1 a2." = 2 từ < M = 4
    h.feed(two_utterances(5400))
    h.end()
    assert "model" not in [c["reason"] for c in committed(h)]
    h = make(make_harness, {"a2": (".", 0.95)}, cfg={"assembly_min_meaning_words": 0})
    h.feed(two_utterances(5400))
    h.end()
    assert "model" in [c["reason"] for c in committed(h)]
