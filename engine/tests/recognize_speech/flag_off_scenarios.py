"""E-027: các kịch bản đầu vào giả cho bằng chứng 'cờ tắt = y hệt 4.0.x'. Golden (golden_flag_off.json) do capture_flag_off_golden.py sinh TRÊN CÂY 4.0.x
(commit trước E-027, punct_pack null); test_flag_off_equivalence.py chạy lại các kịch bản trên mã hiện tại và so từng khóa, từng sự kiện nhật ký.
"""
from __future__ import annotations

from rs_support import FakeModel, Harness, audio


def _length_text(seconds, n):
    return f"len{round(seconds * 1000)}"


def _words_by_call(seconds, n):
    return " ".join(["xin chào các bạn tôi là minh"][0].split()[: 2 + n % 5])


def _result(h: Harness) -> dict:
    return {"finals": list(h.finals), "partials": list(h.partials), "events": list(h.log.events), "failures": list(h.failures)}


def two_utterances_partials_log_text(tmp_path):
    h = Harness(tmp_path, script=[(300, 1500), (2500, 3600)], model=FakeModel(text_fn=_words_by_call))
    try:
        assert h.begin(partials=True, pmin=300, pmax=800, needs_punctuation=True, log_text=True) == (200, None)
        h.feed(audio(6000, [(300, 1500), (2500, 3600)]))
        h.end()
        return _result(h)
    finally:
        h.cleanup()


def forced_cut_with_partials(tmp_path):
    h = Harness(tmp_path, script=[(0, 20000)], model=FakeModel(text_fn=_words_by_call))
    try:
        assert h.begin(partials=True, pmin=300, pmax=800, log_text=True) == (200, None)
        h.feed(audio(22000, [(0, 20000)], quiet_chunks=(270, 540)))
        h.end()
        return _result(h)
    finally:
        h.cleanup()


def final_only_pack(tmp_path):
    h = Harness(tmp_path, script=[(300, 2000)], model=FakeModel(text_fn=_length_text))
    try:
        assert h.begin(commit_mode="final_only", needs_punctuation=True, log_text=True) == (200, None)
        h.feed(audio(4000, [(300, 2000)]))
        h.end()
        return _result(h)
    finally:
        h.cleanup()


def end_in_the_middle_of_a_segment(tmp_path):
    h = Harness(tmp_path, script=[(300, 5000)], model=FakeModel(text_fn=_words_by_call))
    try:
        assert h.begin(partials=True, pmin=300, pmax=800, log_text=True) == (200, None)
        h.feed(audio(3000, [(300, 5000)]))
        h.end()
        return _result(h)
    finally:
        h.cleanup()


def three_short_utterances_no_partials(tmp_path):
    h = Harness(tmp_path, script=[(300, 1200), (2200, 3000), (4200, 5200)], model=FakeModel(text_fn=_length_text))
    try:
        assert h.begin(partials=False, log_text=False) == (200, None)
        h.feed(audio(7000, [(300, 1200), (2200, 3000), (4200, 5200)]))
        h.end()
        return _result(h)
    finally:
        h.cleanup()


SCENARIOS = {
    "two_utterances_partials_log_text": two_utterances_partials_log_text,
    "forced_cut_with_partials": forced_cut_with_partials,
    "final_only_pack": final_only_pack,
    "end_in_the_middle_of_a_segment": end_in_the_middle_of_a_segment,
    "three_short_utterances_no_partials": three_short_utterances_no_partials,
}
