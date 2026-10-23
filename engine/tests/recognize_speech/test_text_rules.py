"""R10, R7 (tiền tố ổn định) và R9 (điểm cắt) là hàm thuần: kiểm trực tiếp."""
from __future__ import annotations

import numpy as np
import pytest

from workflows.recognize_speech.entities import (
    SampleBuffer,
    clamp,
    find_cut_point,
    normalize_text,
    stable_prefix_length,
)

MARKS = (".", "?", "!", "…")


def test_punctuation_rule_on_upper_case_text_with_diacritics():
    assert normalize_text("RỒI CŨNG HỖ TRỢ", True, MARKS, close_sentence=True) == "Rồi cũng hỗ trợ."
    assert normalize_text("  ÂM   LƯỢNG TIVI GIẢM ", True, MARKS, close_sentence=True) == "Âm lượng tivi giảm."


@pytest.mark.parametrize("text", ["BẠN KHỎE KHÔNG?", "TUYỆT VỜI!", "ĐỢI ĐÃ…", "XONG."])
def test_existing_final_mark_is_kept_without_extra_dot(text):
    result = normalize_text(text, True, MARKS, close_sentence=True)
    assert result[-1] == text[-1] and not result.endswith("..") and result[0].isupper() and result[1:-1] == result[1:-1].lower()


def test_empty_and_blank_text_stay_empty():
    for text in ("", "   ", "\t \n"):
        assert normalize_text(text, True, MARKS, close_sentence=True) == ""
        assert normalize_text(text, False, MARKS, close_sentence=True) == ""


def test_text_without_punctuation_need_only_loses_extra_spaces():
    assert normalize_text("  Well,  I don't   wish ", False, MARKS, close_sentence=True) == "Well, I don't wish"


def test_partial_text_gets_no_closing_dot_but_is_capitalized():
    assert normalize_text("RỒI CŨNG", True, MARKS, close_sentence=False) == "Rồi cũng"


def test_capitalization_only_touches_first_letter_not_later_words():
    assert normalize_text("ĐÀ NẴNG VÀ HÀ NỘI", True, MARKS, close_sentence=True) == "Đà nẵng và hà nội."


def test_first_alphabetic_character_is_capitalized_even_after_digits_or_quotes():
    assert normalize_text('"XIN CHÀO"', True, MARKS, close_sentence=True) == '"Xin chào".'
    assert normalize_text("2 NGƯỜI", True, MARKS, close_sentence=True) == "2 Người."


@pytest.mark.parametrize("previous,current,expected", [
    (None, "rồi", 0),
    ("", "rồi", 0),
    ("rồi cũng", "rồi cũng hỗ trợ", 8),
    ("rồi cũ", "rồi cũng hỗ", 3),
    ("abc def", "abc xyz uvw", 3),
    ("abc", "abc", 3),
    ("abc def", "abc def", 7),
    ("xin chào các bạn", "xin chào", 8),
    ("xin chào các", "xin chào cá", 8),
    ("hello", "world", 0),
])
def test_stable_prefix_never_cuts_inside_a_word(previous, current, expected):
    assert stable_prefix_length(previous, current) == expected


def test_clamp_is_inclusive_at_both_ends():
    assert clamp(300, 300, 800) == 300 and clamp(800, 300, 800) == 800
    assert clamp(299.9, 300, 800) == 300 and clamp(800.1, 300, 800) == 800 and clamp(500, 300, 800) == 500


def test_cut_point_is_start_of_lowest_energy_frame_and_first_on_tie():
    frame = 480
    samples = np.full(frame * 10, 1000, np.float32)
    samples[frame * 6: frame * 7] = 0
    assert find_cut_point(samples, 100_000, frame) == 100_000 + 6 * frame
    flat = np.full(frame * 4, 5, np.float32)
    assert find_cut_point(flat, 7, frame) == 7


def test_sample_buffer_returns_absolute_ranges_and_trims_old_audio():
    buffer = SampleBuffer(max_samples=1000)
    for i in range(10):
        buffer.append(np.full(480, i, np.float32), arrival=float(i))
    assert buffer.total == 4800
    assert list(buffer.get(480 * 9, 480 * 9 + 3)) == [9, 9, 9]
    assert len(buffer.get(0, 100)) == 0  # đã bị cắt bỏ khỏi bộ đệm
    assert buffer.arrival_of(480 * 9 + 5) == 9.0 and buffer.arrival_of(480 * 9 - 1) == 8.0
    assert len(buffer.get(4800 - 960, 4800)) == 960
