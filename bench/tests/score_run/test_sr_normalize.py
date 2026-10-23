"""S3: chuẩn hóa chữ, và các hàm thuần của score_run (M2 phân vị, M4 nhấp nháy, S1 gán đoạn, cách đọc số)."""
from __future__ import annotations

import unicodedata

import pytest
from sr_support import load_config

from workflows.score_run.entities import (
    ClipOffset,
    LogEvent,
    SegmentRecord,
    assign_to_clip,
    normalize_text,
    percentile_pair,
    revisions_of,
)

CONFIG = load_config()


def norm(text: str, language: str = "vi") -> str:
    return normalize_text(text, language, CONFIG)


# ---------------------------------------------------------------- S3: dấu thanh, hoa thường, NFC
def test_tone_position_is_unified_to_the_new_style():
    assert norm("Hòa bình") == norm("hoà bình") == "hoà bình"
    assert norm("Thủy") == norm("thuỷ") == "thuỷ"
    assert norm("khỏe") == norm("khoẻ") == "khoẻ"
    assert norm("hóa") == "hoá" and norm("tuý") == "tuý"


def test_tone_unification_leaves_other_words_alone():
    for word in ["huyền", "quý", "thuận", "hoàng", "toán", "ông", "uyên", "xoay", "khuya"]:
        assert norm(word) == unicodedata.normalize("NFC", word), word


def test_text_is_nfc_lowercase():
    decomposed = unicodedata.normalize("NFD", "Việt Nam")
    assert norm(decomposed) == "việt nam"
    assert unicodedata.is_normalized("NFC", norm(decomposed))


def test_punctuation_is_removed_but_the_apostrophe_inside_a_word_is_kept():
    assert norm("Hello, world! Isn't it?", "en") == "hello world isn't it"
    assert norm("don’t go", "en") == "don't go"
    assert norm("well-known (and 'quoted')", "en") == "well known and quoted"
    assert norm("  nhiều   khoảng\ttrắng  ") == "nhiều khoảng trắng"


# ---------------------------------------------------------------- S3: số -> chữ
@pytest.mark.parametrize("digits,words", [
    ("0", "không"), ("7", "bảy"), ("10", "mười"), ("15", "mười lăm"), ("21", "hai mươi mốt"), ("25", "hai mươi lăm"),
    ("100", "một trăm"), ("105", "một trăm linh năm"), ("110", "một trăm mười"), ("1000", "một nghìn"),
    ("2026", "hai nghìn không trăm hai mươi sáu"), ("2005", "hai nghìn không trăm linh năm"),
    ("1001", "một nghìn không trăm linh một"), ("100000", "một trăm nghìn"),
    ("999999", "chín trăm chín mươi chín nghìn chín trăm chín mươi chín"),
])
def test_vietnamese_numbers_are_read_as_words(digits, words):
    assert norm(digits) == words


def test_vietnamese_word_variants_are_unified():
    assert norm("hai ngàn") == "hai nghìn"
    assert norm("một trăm lẻ năm") == norm("105") == "một trăm linh năm"
    assert norm("hai mươi nhăm") == "hai mươi lăm" == norm("25")


@pytest.mark.parametrize("digits,words", [
    ("21", "twenty one"), ("2026", "two thousand twenty six"), ("105", "one hundred five"), ("13", "thirteen"),
    ("0", "zero"), ("90", "ninety"),
])
def test_english_numbers_are_read_as_words(digits, words):
    assert norm(digits, "en") == words


def test_a_digit_string_inside_a_word_or_beyond_the_table_is_left_alone():
    assert norm("mp3 và 007 và 1234567") == "mp3 và 007 và 1234567"
    assert norm("1,5") == "một năm"                      # mỗi chuỗi chữ số đứng riêng được đọc riêng, như nhau ở cả hai phía


def test_a_language_without_a_number_table_keeps_the_digits():
    assert norm("21", "fr") == "21"


def test_reference_with_digits_equals_hypothesis_spelled_out():
    assert norm("Tôi đi học lúc 7 giờ") == norm("tôi đi học lúc bảy giờ")


# ---------------------------------------------------------------- M2: phân vị
def test_p95_is_nearest_rank_not_interpolated():
    one = percentile_pair([5.0], 95)
    assert (one["median"], one["p95"], one["sample_count"]) == (5.0, 5.0, 1)
    values = [float(i) for i in range(1, 20)]
    assert percentile_pair(values, 95)["p95"] == 19.0            # n=19: phần tử thứ ceil(18,05)=19
    values = [float(i) for i in range(1, 21)]
    assert percentile_pair(values, 95)["p95"] == 19.0            # n=20: phần tử thứ 19 (nội suy sẽ ra 19,05)
    values = [float(i) for i in range(1, 22)]
    assert percentile_pair(values, 95)["p95"] == 20.0            # n=21: phần tử thứ ceil(19,95)=20 (nội suy sẽ ra 20)
    assert percentile_pair(list(reversed(values)), 95)["p95"] == 20.0


def test_median_and_empty_sample():
    assert percentile_pair([1.0, 2.0, 3.0, 10.0], 95)["median"] == 2.5
    assert percentile_pair([], 95) == {"median": 0.0, "p95": 0.0, "sample_count": 0}


def test_p95_with_n_20_differs_from_linear_interpolation():
    import numpy as np

    values = [float(i) for i in range(1, 21)]
    assert percentile_pair(values, 95)["p95"] != float(np.percentile(values, 95))


# ---------------------------------------------------------------- S1: gán đoạn
def test_assignment_window_includes_the_silence_after_a_clip():
    offsets = (ClipOffset("a", 1000, 3000), ClipOffset("b", 5000, 8000))
    assert assign_to_clip(1000, offsets, 1000) == 0
    assert assign_to_clip(3000, offsets, 1000) == 0
    assert assign_to_clip(3900, offsets, 1000) == 0            # rơi vào khoảng lặng sau đoạn a
    assert assign_to_clip(4001, offsets, 1000) is None
    assert assign_to_clip(500, offsets, 1000) is None
    assert assign_to_clip(5000, offsets, 1000) == 1
    assert assign_to_clip(8999, offsets, 1000) == 1
    assert assign_to_clip(9001, offsets, 1000) is None


# ---------------------------------------------------------------- M4: nhấp nháy
def record(partials: list[str], final: str | None) -> SegmentRecord:
    rec = SegmentRecord(1)
    for number, text in enumerate(partials, 1):
        rec.partials.append(LogEvent("partial_emitted", "asr", 1, 0, 1.0, number, text, None, 1.0))
    if final is not None:
        rec.final = LogEvent("final_emitted", "asr", 1, 0, 1.0, None, final, None, 1.0)
    return rec


def test_revisions_of_the_known_sequence():
    removed, steps = revisions_of(record(["tôi", "tôi đi", "tôi đến"], "tôi đến trường"))
    assert (removed, steps) == (1, 1)


def test_pure_extensions_have_no_revision():
    assert revisions_of(record(["a", "a b", "a b c"], "a b c d")) == (0, 0)


def test_final_that_rewrites_the_partial_counts_the_removed_words():
    assert revisions_of(record(["một hai ba"], "một khác")) == (2, 1)
    assert revisions_of(record(["x y z"], "a b c")) == (3, 1)


def test_partials_are_ordered_by_update_index_not_by_file_order():
    rec = record([], None)
    rec.partials.append(LogEvent("partial_emitted", "asr", 1, 0, 1.0, 2, "a b", None, 1.0))
    rec.partials.append(LogEvent("partial_emitted", "asr", 1, 0, 1.0, 1, "a", None, 1.0))
    assert revisions_of(rec) == (0, 0)
