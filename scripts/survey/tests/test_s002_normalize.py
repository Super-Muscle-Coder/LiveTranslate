"""S-002: text normalisation (examples of plan B-003 Viec 4, rule S3), fillers, punctuation forms, envit5 prefixes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import s002_common as C  # noqa: E402


def test_tone_position_new_style():
    assert C.normalize_text("Hòa bình", "vi") == C.normalize_text("hoà bình", "vi") == "hoà bình"
    assert C.normalize_text("Thủy", "vi") == C.normalize_text("thuỷ", "vi") == "thuỷ"


def test_tone_position_oe():
    assert C.normalize_text("khỏe", "vi") == C.normalize_text("khoẻ", "vi") == "khoẻ"


def test_vietnamese_numbers():
    assert C.normalize_text("2026", "vi") == "hai nghìn không trăm hai mươi sáu"
    assert C.normalize_text("ngàn", "vi") == "nghìn"
    assert C.normalize_text("lẻ", "vi") == "linh"
    assert C.normalize_text("nhăm", "vi") == "lăm"
    assert C.normalize_text("105", "vi") == "một trăm linh năm"
    assert C.normalize_text("25", "vi") == "hai mươi lăm"
    assert C.normalize_text("21", "vi") == "hai mươi mốt"


def test_english_numbers():
    assert C.normalize_text("21", "en") == "twenty one"
    assert C.normalize_text("1500", "en") == "one thousand five hundred"


def test_numbers_left_alone_when_out_of_range_or_leading_zero():
    assert C.normalize_text("1000000", "vi") == "1000000"
    assert C.normalize_text("007", "en") == "007"


def test_punctuation_removed_apostrophe_kept_inside_words():
    assert C.normalize_text("Don't, stop!", "en") == "don't stop"
    assert C.normalize_text("It’s fine.", "en") == "it's fine"
    assert C.normalize_text("'quoted'", "en") == "quoted"
    assert C.normalize_text("Xin chào, bạn!", "vi") == "xin chào bạn"


def test_whitespace_collapsed():
    assert C.normalize_text("  a   b ", "en") == "a b"


def test_fillers_removed_only_as_whole_words():
    assert C.remove_fillers("tôi à đi ừm học", "vi") == "tôi đi học"
    assert C.remove_fillers("uh i um like hmm it", "en") == "i like it"
    assert C.remove_fillers("ba ạnh", "vi") == "ba ạnh"        # "ạnh" is not the filler "ạ"
    assert C.remove_fillers("er error", "en") == "error"


def test_filler_lists_are_per_language_data():
    assert set(C.FILLERS) == {"vi", "en"}
    assert set(C.FILLERS["vi"]) == {"à", "ừm", "ừ", "ờ", "ơ", "ừa", "ạ"}
    assert set(C.FILLERS["en"]) == {"uh", "um", "uhm", "er", "ah", "hmm"}


def test_engine_punctuation_rule_r10():
    assert C.engine_punctuation("RỒI CŨNG HỖ TRỢ") == "Rồi cũng hỗ trợ."
    assert C.engine_punctuation("is it ok?") == "Is it ok?"
    assert C.engine_punctuation("") == ""
    assert C.engine_punctuation("  hello   world ") == "Hello world."


def test_source_forms():
    forms = C.source_forms("Bạn khỏe không, Lan?", "vi-en")
    assert forms["a"] == "Bạn khỏe không, Lan?"
    assert forms["c"] == "bạn khỏe không lan"
    assert forms["b"] == "Bạn khỏe không lan."


def test_envit5_prefix_cut():
    templates = ["{source_lang}: ", "{target_lang}: "]
    assert C.strip_output_prefix("en: Hello there", "vi", "en", templates) == "Hello there"
    assert C.strip_output_prefix("vi: xin chào", "en", "vi", templates) == "xin chào"
    assert C.strip_output_prefix("no prefix", "vi", "en", templates) == "no prefix"
    assert C.strip_output_prefix("en: en: twice", "vi", "en", templates) == "en: twice"     # cut once only
    assert C.envit5_source_text("xin chào", "vi", "{source_lang}: ") == "vi: xin chào"
