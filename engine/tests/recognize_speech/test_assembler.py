"""E-027: sổ từ và bốn quy tắc chốt câu (S-024b) — logic thuần, mô hình dấu câu giả tất định (FakePunct), không âm thanh, không đồng hồ."""
from __future__ import annotations

import pytest

from rs_support import FakePunct
from workflows.recognize_speech.entities import (
    AssemblyParams, SentenceAssembler, interpolate_position, ledger_words, render_sentence,
)

K, THETA, YMAX, N, W = 2, 0.7, 3000, 60, 64


def make(ends=None, upper=(), **overrides):
    params = AssemblyParams(overrides.get("K", K), overrides.get("theta", THETA), overrides.get("ymax", YMAX),
                            overrides.get("N", N), overrides.get("W", W))
    model = FakePunct(ends, upper)
    return SentenceAssembler(params, model.predict), model


def feed(asm, words, t=0, seg=1):
    return asm.add_partial(t, seg, words)


def ids(commit):
    return [e.word for e in commit.entries]


# ---- ledger_words: bỏ dấu và chữ hoa, như nhau cho mọi ngôn ngữ ----

@pytest.mark.parametrize("text,expected", [
    ("Xin chào, các bạn!", ["xin", "chào", "các", "bạn"]),
    ("It's fine. Don’t stop", ["it's", "fine", "don't", "stop"]),
    ("Привет, мир? Да.", ["привет", "мир", "да"]),
    ("Việt-Nam và 5/6 — ok", ["việt", "nam", "và", "5", "6", "ok"]),
    ("...", []),
    ("", []),
])
def test_ledger_words_strip_marks_and_case(text, expected):
    assert ledger_words(text) == expected


# ---- quy tắc 1: nghĩa (K từ phía sau) ----

def test_empty_ledger_does_nothing():
    asm, model = make()
    assert asm.advance(10) == [] and asm.flush(10) == [] and feed(asm, []) == [] and model.calls == []


def test_meaning_rule_waits_for_k_words_after_the_mark():
    asm, _ = make({"b": (".", 0.9)})
    assert feed(asm, ["a", "b", "c"]) == []                       # b có 1 từ phía sau < K = 2
    (commit,) = feed(asm, ["a", "b", "c", "d"])                   # c, d phía sau b
    assert ids(commit) == ["a", "b"] and commit.reason == "model" and commit.lookahead == 2 and commit.final_mark == "."
    assert [e.word for e in asm.ledger] == ["c", "d"]


def test_one_word_sentence_is_committed_once_it_has_lookahead():
    asm, _ = make({"vâng": (".", 0.95)})
    assert feed(asm, ["vâng", "tôi"]) == []
    (commit,) = feed(asm, ["vâng", "tôi", "đồng"])
    assert ids(commit) == ["vâng"] and commit.text() == "Vâng."


def test_consecutive_marks_give_one_commit_each_in_order():
    asm, _ = make({"b": (".", 0.9), "c": ("?", 0.9), "d": (".", 0.9)})
    commits = feed(asm, ["a", "b", "c", "d", "e", "f"])
    assert [ids(c) for c in commits] == [["a", "b"], ["c"], ["d"]] and [c.lookahead for c in commits] == [4, 3, 2]
    assert [c.text() for c in commits] == ["A b.", "C?", "D."]


def test_mark_that_is_not_a_sentence_mark_does_not_commit():
    asm, _ = make({"b": (",", 0.1)})
    assert feed(asm, ["a", "b", "c", "d", "e"]) == []


def test_commit_text_uses_model_marks_and_case_and_capitalises_the_first_word():
    asm, _ = make({"hai": (",", 0.1), "tên": (".", 0.9)}, upper=("minh",))
    (commit,) = feed(asm, ["chào", "hai", "minh", "tên", "x", "y"])
    assert commit.text() == "Chào hai, Minh tên."


# ---- quy tắc 2: lặng có mô hình xác nhận ----

def test_pause_confirmed_by_model_commits_everything_immediately():
    asm, _ = make({"c": ("", 0.8)})                               # argmax không có dấu nhưng p_end >= theta
    feed(asm, ["a", "b", "c"], t=100)
    (commit,) = asm.add_final(200, 1, ["a", "b", "c"], closed_by_vad=True, silence_start_t=200)
    assert ids(commit) == ["a", "b", "c"] and commit.reason == "pause" and commit.t == 200 and commit.lookahead == 0
    assert commit.end_mark == "." and commit.text() == "A b c."   # dấu kết câu của mô hình được thêm vào từ cuối


def test_pause_below_theta_waits_then_ymax_commits_everything():
    asm, _ = make({"c": ("", 0.69)})
    feed(asm, ["a", "b", "c"], t=100)
    assert asm.add_final(200, 1, ["a", "b", "c"], closed_by_vad=True, silence_start_t=200) == []
    assert asm.advance(3199) == []
    (commit,) = asm.advance(3200)                                 # 200 + Y_max
    assert ids(commit) == ["a", "b", "c"] and commit.reason == "pause" and commit.t == 3200 and commit.end_mark == ""


def test_a_new_word_cancels_the_pause_check_and_the_ymax_timer():
    asm, _ = make({"c": ("", 0.1)})
    feed(asm, ["a", "b", "c"], t=100)
    asm.add_final(200, 1, ["a", "b", "c"], closed_by_vad=True, silence_start_t=200)
    assert feed(asm, ["d"], t=1000, seg=2) == []
    assert asm.advance(10_000) == [] and [e.word for e in asm.ledger] == ["a", "b", "c", "d"]


def test_final_not_closed_by_vad_does_not_arm_the_pause():
    asm, _ = make({"c": ("", 0.99)})
    assert asm.add_final(200, 1, ["a", "b", "c"], closed_by_vad=False) == [] and asm.advance(99_999) == []


def test_pause_threshold_is_inclusive():
    asm, _ = make({"c": ("", THETA)})
    (commit,) = asm.add_final(0, 1, ["a", "b", "c"], closed_by_vad=True, silence_start_t=0)
    assert commit.reason == "pause" and commit.t == 0


# ---- quy tắc 3: độ dài ----

def test_length_rule_cuts_at_the_latest_settled_mark():
    asm, _ = make({"w10": (",", 0.2), "w20": (",", 0.2)}, N=30)
    words = [f"w{i}" for i in range(1, 32)]                       # 31 từ > N = 30
    (commit,) = feed(asm, words)
    assert commit.reason == "cap" and commit.forced_cut is False and commit.final_mark == ","
    assert ids(commit)[-1] == "w20" and len(commit.entries) == 20 and commit.lookahead == 11


def test_length_rule_without_any_mark_cuts_at_the_last_settled_word_and_sets_forced_cut():
    asm, _ = make({}, N=30)
    (commit,) = feed(asm, [f"w{i}" for i in range(1, 32)])
    assert commit.reason == "cap" and commit.forced_cut is True and commit.final_mark == ""
    assert len(commit.entries) == 31 - K and commit.lookahead == K


def test_ledger_at_exactly_n_words_is_not_cut():
    asm, _ = make({}, N=30)
    assert feed(asm, [f"w{i}" for i in range(30)]) == []


# ---- quy tắc 4: xả ----

def test_flush_commits_the_open_sentence_once():
    asm, _ = make({})
    feed(asm, ["a", "b", "c"])
    (commit,) = asm.flush(500)
    assert ids(commit) == ["a", "b", "c"] and commit.reason == "flush" and commit.t == 500
    assert asm.flush(600) == [] and asm.ledger == []


def test_flush_cancels_a_pending_pause_and_ymax():
    asm, _ = make({"c": ("", 0.1)})
    asm.add_final(0, 1, ["a", "b", "c"], closed_by_vad=True, silence_start_t=0)
    asm.flush(100)
    assert asm.advance(99_999) == []


def test_flush_in_the_middle_of_a_sentence_keeps_model_marks_of_the_window():
    asm, _ = make({"b": (",", 0.1)})
    feed(asm, ["a", "b", "c"])
    (commit,) = asm.flush(0)
    assert commit.text() == "A b, c"


# ---- một câu qua nhiều đoạn ASR ----

def test_sentence_spanning_two_asr_segments_is_one_commit_with_two_segments():
    asm, _ = make({"d": (".", 0.9)})
    assert asm.add_final(100, 1, ["a", "b"], closed_by_vad=True, silence_start_t=100) == []      # p_end của b = 0: chưa chốt
    (commit,) = feed(asm, ["c", "d", "e", "f"], t=900, seg=2)
    assert ids(commit) == ["a", "b", "c", "d"] and commit.segments == 2 and commit.text() == "A b c d."
    assert [e.word for e in asm.ledger] == ["e", "f"] and asm.known(1) == 2 and asm.known(2) == 4


def test_final_words_replace_stable_words_by_index_add_missing_and_drop_extra():
    asm, _ = make()
    feed(asm, ["a", "x", "y"])
    asm.add_final(10, 1, ["a", "b"])
    assert [e.word for e in asm.ledger] == ["a", "b"] and asm.known(1) == 2
    asm.add_final(20, 1, ["a", "b", "c", "d"])
    assert [(e.word, e.local) for e in asm.ledger] == [("a", 0), ("b", 1), ("c", 2), ("d", 3)]


def test_partial_never_removes_or_rewrites_words_already_in_the_ledger():
    asm, _ = make()
    feed(asm, ["a", "b", "c"])
    feed(asm, ["a", "z"])                                           # ít từ hơn, khác từ: bỏ qua
    assert [e.word for e in asm.ledger] == ["a", "b", "c"]


def test_model_runs_on_at_most_w_words_and_words_outside_the_window_get_no_mark():
    asm, model = make({}, W=5, N=100)
    feed(asm, [f"w{i}" for i in range(9)])
    assert len(model.calls[-1]) == 5 and model.calls[-1][0] == "w4"
    (commit,) = asm.flush(0)
    assert commit.marks[:4] == ("", "", "", "") and len(commit.entries) == 9


# ---- định dạng, mốc thời gian ----

def test_render_sentence_applies_marks_case_and_the_end_mark():
    assert render_sentence(["xin", "chào", "bạn"], ("", ",", ""), ("lower", "lower", "UPPER"), ".") == "Xin chào, BẠN."
    assert render_sentence(["bạn"], ("?",), ("lower",), "") == "Bạn?"
    assert render_sentence([], (), (), "") == ""


def test_interpolate_position_is_proportional_to_characters():
    lengths = [3, 3, 3]                                             # "abc abc abc": 11 ký tự
    assert interpolate_position(1000, 2100, lengths, 0, upper=False) == 1000
    assert interpolate_position(1000, 2100, lengths, 0, upper=True) == 1000 + 300
    assert interpolate_position(1000, 2100, lengths, 2, upper=True) == 2100
    assert interpolate_position(1000, 2100, lengths, 9, upper=True) == 2100        # chỉ số vượt: kẹp
    assert interpolate_position(1000, 900, lengths, 1, upper=True) == 1000          # đoạn rỗng/âm: về đầu
