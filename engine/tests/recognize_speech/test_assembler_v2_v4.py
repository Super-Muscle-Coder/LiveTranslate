"""E-029 (S-026 V2 + V4): xác nhận bằng mô hình ở chỗ cắt cưỡng bức, và số từ tối thiểu M cho quy tắc nghĩa. Logic thuần, mô hình giả."""
from __future__ import annotations

from rs_support import FakePunct
from workflows.recognize_speech.entities import AssemblyParams, SentenceAssembler

K, THETA, YMAX, N, W = 2, 0.7, 3000, 60, 64


def make(ends=None, *, v2=True, m=4):
    model = FakePunct(ends, ())
    return SentenceAssembler(AssemblyParams(K, THETA, YMAX, N, W, v2, m), model.predict), model


def ids(commit):
    return [e.word for e in commit.entries]


# ---- V2 ----

def test_v2_commits_at_forced_cut_when_probability_reaches_theta():
    asm, _ = make({"c": ("", 0.7)})                               # biên: p = theta chốt
    asm.add_partial(100, 1, ["a", "b", "c"])
    (commit,) = asm.add_final(200, 1, ["a", "b", "c"], closed_by_forced_cut=True)
    assert ids(commit) == ["a", "b", "c"] and commit.reason == "pause" and commit.t == 200 and commit.end_mark == "." and commit.text() == "A b c."


def test_v2_does_not_commit_below_theta_and_never_commits_later_by_ymax():
    asm, _ = make({"c": ("", 0.69)})
    asm.add_partial(100, 1, ["a", "b", "c"])
    assert asm.add_final(200, 1, ["a", "b", "c"], closed_by_forced_cut=True) == []
    assert asm.advance(10_000_000) == [] and [e.word for e in asm.ledger] == ["a", "b", "c"]   # không có nhánh Y_max
    assert [c.reason for c in asm.flush(10_000_001)] == ["flush"]


def test_v2_off_by_configuration_returns_to_e027_behaviour():
    asm, model = make({"c": ("", 0.95)}, v2=False)
    asm.add_partial(100, 1, ["a", "b", "c"])
    calls = len(model.calls)
    assert asm.add_final(200, 1, ["a", "b", "c"], closed_by_forced_cut=True) == []
    assert asm.advance(10_000_000) == [] and len(model.calls) == calls


def test_v2_flag_ignored_for_a_vad_close_which_keeps_the_ymax_branch():
    asm, _ = make({"c": ("", 0.1)})
    asm.add_partial(100, 1, ["a", "b", "c"])
    assert asm.add_final(200, 1, ["a", "b", "c"], closed_by_vad=True, silence_start_t=200, closed_by_forced_cut=True) == []
    (commit,) = asm.advance(3200)
    assert commit.reason == "pause" and commit.t == 3200 and commit.end_mark == ""


def test_v2_check_is_cancelled_by_a_new_word_and_empty_ledger_is_harmless():
    asm, _ = make({"c": ("", 0.1)})
    asm.add_partial(100, 1, ["a", "b", "c"])
    asm.add_final(200, 1, ["a", "b", "c"], closed_by_forced_cut=True)
    assert asm.add_partial(300, 2, ["d"]) == [] and asm.advance(99_999) == []
    empty, _ = make()
    assert empty.add_final(10, 1, [], closed_by_forced_cut=True) == []


# ---- V4 ----

def test_v4_blocks_the_meaning_rule_for_a_sentence_shorter_than_m():
    asm, _ = make({"b": (".", 0.9)})
    assert asm.add_partial(100, 1, ["a", "b", "c", "d", "e"]) == []     # "a b." = 2 từ < 4
    assert [e.word for e in asm.ledger] == ["a", "b", "c", "d", "e"]


def test_v4_allows_the_meaning_rule_from_m_words_and_joins_blocked_words_into_the_next_sentence():
    asm, _ = make({"b": (".", 0.9), "e": (".", 0.9)})
    (commit,) = asm.add_partial(100, 1, ["a", "b", "c", "d", "e", "f", "g"])
    assert ids(commit) == ["a", "b", "c", "d", "e"] and commit.reason == "model"   # b bị chặn, câu gộp tới e (5 từ)
    asm2, _ = make({"d": (".", 0.9)})
    (c4,) = asm2.add_partial(100, 1, ["a", "b", "c", "d", "e", "f"])
    assert ids(c4) == ["a", "b", "c", "d"]                                         # đúng M = 4 thì chốt


def test_v4_does_not_block_pause_v2_length_or_flush():
    asm, _ = make({"b": ("", 0.95)})
    asm.add_partial(100, 1, ["a", "b"])
    (c,) = asm.add_final(200, 1, ["a", "b"], closed_by_vad=True, silence_start_t=200)
    assert ids(c) == ["a", "b"] and c.reason == "pause"                            # lặng, 2 từ < M
    asm, _ = make({"b": ("", 0.95)})
    asm.add_partial(100, 1, ["a", "b"])
    (c,) = asm.add_final(200, 1, ["a", "b"], closed_by_forced_cut=True)
    assert ids(c) == ["a", "b"] and c.reason == "pause"                            # V2
    asm, _ = make({"b": (".", 0.9)})
    commits = asm.add_partial(100, 1, [f"w{i}" for i in range(70)])
    assert commits and all(c.reason == "cap" for c in commits)                     # độ dài, câu "w0 w1 ..." bị M chặn nhưng cap vẫn cắt
    asm, _ = make({"b": (".", 0.9)})
    asm.add_partial(100, 1, ["a", "b", "c"])
    assert [c.reason for c in asm.flush(200)] == ["flush"]                         # xả


def test_m_zero_turns_v4_off():
    asm, _ = make({"b": (".", 0.9)}, m=0)
    (c,) = asm.add_partial(100, 1, ["a", "b", "c", "d"])
    assert ids(c) == ["a", "b"]
