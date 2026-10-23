"""Hàm thuần của translate_text (entities): mẫu tiền tố, che/trả thuật ngữ, kiểm ký hiệu, chia câu dài."""
from __future__ import annotations

import unicodedata

import pytest

from workflows.translate_text.entities import (
    Direction,
    PackInvalid,
    count_broken_placeholders,
    expand_template,
    mask_terms,
    merge_terms,
    parse_ct2_options,
    parse_glossary_entries,
    parse_pack_glossary,
    placeholder_regex,
    restore_terms,
    split_long,
    strip_output_prefix,
)

TEMPLATE = "TERM{n}"
REGEX = placeholder_regex(TEMPLATE)


# ---------------------------------------------------------------- ct2_options và tiền tố

def test_expand_template_uses_the_hop_languages():
    assert expand_template("{source_lang}: ", "vi", "en") == "vi: "
    assert expand_template("{target_lang}>{source_lang}", "vi", "en") == "en>vi"
    assert expand_template("", "vi", "en") == ""
    assert expand_template("{{x}}", "vi", "en") == "{{x}}"  # không phải str.format


def test_parse_ct2_options_accepts_the_contract_shape():
    options = parse_ct2_options({"source_prefix_template": "{source_lang}: ",
                                 "strip_output_prefix_templates": ["{source_lang}: ", "{target_lang}: "]})
    assert options.source_prefix_template == "{source_lang}: "
    assert options.strip_output_prefix_templates == ("{source_lang}: ", "{target_lang}: ")
    assert parse_ct2_options({"source_prefix_template": "", "strip_output_prefix_templates": []}).strip_output_prefix_templates == ()


@pytest.mark.parametrize("bad", [
    None, [], "x",
    {"source_prefix_template": ""},
    {"source_prefix_template": "", "strip_output_prefix_templates": [], "extra": 1},
    {"source_prefix_template": 1, "strip_output_prefix_templates": []},
    {"source_prefix_template": "", "strip_output_prefix_templates": "x"},
    {"source_prefix_template": "", "strip_output_prefix_templates": [1]},
    {"source_prefix_template": "{model}: ", "strip_output_prefix_templates": []},
    {"source_prefix_template": "", "strip_output_prefix_templates": ["{target_lang"]},
])
def test_parse_ct2_options_rejects_bad_shapes(bad):
    with pytest.raises(PackInvalid):
        parse_ct2_options(bad)


def test_strip_output_prefix_cuts_one_matching_prefix_per_round():
    templates = ("vi: ", "en: ")
    assert strip_output_prefix("en: Hello there", templates, 2) == "Hello there"
    assert strip_output_prefix("vi: en: Hello", templates, 2) == "Hello"
    assert strip_output_prefix("vi: en: vi: Hello", templates, 2) == "vi: Hello"  # tối đa hai lần
    assert strip_output_prefix("vi: en: Hello", templates, 1) == "en: Hello"
    assert strip_output_prefix("Hello vi: there", templates, 2) == "Hello vi: there"  # chỉ ở đầu
    assert strip_output_prefix("  Hello  ", templates, 2) == "Hello"
    assert strip_output_prefix("Hello", (), 2) == "Hello"
    assert strip_output_prefix("Hello", ("",), 2) == "Hello"  # mẫu rỗng không làm gì


# ---------------------------------------------------------------- che thuật ngữ

def _mask(text, *pairs):
    return mask_terms(text, tuple(pairs), TEMPLATE)


def test_no_terms_or_no_match_returns_the_original_text_untouched():
    assert _mask("xin chào").text == "xin chào" and _mask("xin chào").targets == ()
    masked = _mask("xin chào", ("học máy", "machine learning"))
    assert (masked.text, masked.targets) == ("xin chào", ())


def test_term_is_masked_case_insensitively_and_numbered_in_text_order():
    masked = _mask("Học máy là một nhánh. Tôi thích học MÁY và Mạng Nơ-ron.",
                   ("mạng nơ-ron", "neural network"), ("học máy", "machine learning"))
    assert masked.text == "TERM1 là một nhánh. Tôi thích TERM2 và TERM3."
    assert masked.targets == ("machine learning", "machine learning", "neural network")


def test_only_whole_words_match_with_vietnamese_diacritics():
    term = ("học máy", "ML")
    assert _mask("học máyxyz", term).targets == ()
    assert _mask("xhọc máy", term).targets == ()
    assert _mask("họcmáy", term).targets == ()
    assert _mask("học máy.", term).text == "TERM1."
    assert _mask("(học máy)", term).text == "(TERM1)"
    assert _mask("học máy, học máy", term).text == "TERM1, TERM2"
    assert _mask("học máy-sâu", term).text == "TERM1-sâu"
    assert _mask("học máy2", term).targets == ()  # chữ số liền kề cũng là ký tự từ
    assert _mask("học máy_x", term).text == "TERM1_x"  # gạch dưới không phải chữ/số (đúng chữ plan T6)


def test_a_substring_inside_another_word_is_not_a_match():
    assert _mask("Anh ấy đã ngồi hát.", ("ngồi", "sit")).text == "Anh ấy đã TERM1 hát."
    assert _mask("Anh ấy đã ngồ", ("ngồi", "sit")).targets == ()
    assert _mask("data databases", ("data", "dữ liệu")).text == "TERM1 databases"


def test_longest_term_wins_and_matches_do_not_overlap():
    pairs = (("học máy", "ML"), ("học máy sâu", "deep learning"), ("máy sâu", "x"))
    masked = _mask("Tôi học máy sâu và học máy.", *pairs)
    assert masked.text == "Tôi TERM1 và TERM2."
    assert masked.targets == ("deep learning", "ML")


def test_composed_and_decomposed_forms_match_each_other():
    nfd = unicodedata.normalize("NFD", "Tôi học máy mỗi ngày")
    nfc_term = unicodedata.normalize("NFC", "học máy")
    assert _mask(nfd, (nfc_term, "ML")).text == "Tôi TERM1 mỗi ngày"
    assert _mask("Tôi học máy mỗi ngày", (unicodedata.normalize("NFD", "học máy"), "ML")).targets == ("ML",)


def test_casefold_expansion_keeps_positions_right():
    masked = _mask("Die STRASSE ist lang, die Straße auch.", ("straße", "road"))
    assert masked.text == "Die TERM1 ist lang, die TERM2 auch."
    assert _mask("Fußball", ("ß", "x")).targets == ()  # nằm giữa từ


def test_terms_with_punctuation_edges():
    masked = _mask("Tôi dùng C++ và C# hằng ngày.", ("C++", "cpp"), ("C#", "csharp"))
    assert masked.text == "Tôi dùng TERM1 và TERM2 hằng ngày."
    assert masked.targets == ("cpp", "csharp")


def test_each_occurrence_gets_its_own_symbol_in_the_chosen_template():
    masked = mask_terms("a b a", (("a", "X"), ("b", "Y")), "<T{n}>")
    assert masked.text == "<T1> <T2> <T3>"
    assert masked.targets == ("X", "Y", "X")


# ---------------------------------------------------------------- kiểm và trả ký hiệu

def test_placeholder_regex_follows_the_template():
    assert [m.group(1) for m in placeholder_regex("[{n}]").finditer("a [1] b [12]")] == ["1", "12"]
    assert [m.group(1) for m in placeholder_regex("<T{n}>").finditer("<T3> and <T10>")] == ["3", "10"]


def test_intact_symbols_appear_exactly_once():
    assert count_broken_placeholders("TERM1 and TERM2.", 2, REGEX) == 0
    assert count_broken_placeholders("TERM2 first, TERM1 later", 2, REGEX) == 0  # đổi thứ tự vẫn nguyên


def test_missing_duplicated_unknown_or_deformed_symbols_are_broken():
    assert count_broken_placeholders("only TERM1", 2, REGEX) == 1                 # thiếu
    assert count_broken_placeholders("none at all", 2, REGEX) == 2
    assert count_broken_placeholders("TERM1 TERM1 TERM2", 2, REGEX) == 1         # nhân đôi
    assert count_broken_placeholders("TERM1 TERM2 TERM3", 2, REGEX) == 1         # ký hiệu lạ
    assert count_broken_placeholders("TERM 1 and TERM2", 2, REGEX) == 1          # tách rời
    assert count_broken_placeholders("term1 and TERM2", 2, REGEX) == 1           # đổi hoa/thường
    assert count_broken_placeholders("TERM12 and TERM2", 2, REGEX) == 2          # 1 mất, 12 lạ
    assert count_broken_placeholders("TERM1 and TERM1 and TERM1", 1, REGEX) == 1


def test_restore_replaces_each_symbol_with_its_target_term():
    assert restore_terms("A TERM2 then TERM1.", ("one", "two"), REGEX) == "A two then one."
    assert restore_terms("TERM1", (r"back\slash \1",), REGEX) == r"back\slash \1"  # không bị hiểu là mẫu thay thế


# ---------------------------------------------------------------- chia câu dài

def _count(text: str) -> int:
    return len(text.split())


def test_short_text_is_not_split():
    assert split_long("một hai ba", _count, 3) == ["một hai ba"]
    assert split_long("   ", _count, 3) == []


def test_long_text_splits_at_sentence_ends_first():
    text = "a b c. d e f. g h i."
    assert split_long(text, _count, 3) == ["a b c.", "d e f.", "g h i."]
    assert split_long(text, _count, 6) == ["a b c. d e f.", "g h i."]


def test_a_sentence_longer_than_the_limit_splits_at_spaces():
    parts = split_long("a b c d e f g", _count, 3)
    assert parts == ["a b c", "d e f", "g"]


def test_a_single_endless_word_is_cut_by_characters():
    text = "x" * 40
    counts = lambda piece: len(piece) // 10 + (1 if len(piece) % 10 else 0)
    parts = split_long(text, counts, 1)
    assert "".join(parts) == text and all(counts(p) <= 1 for p in parts)


def test_splitting_keeps_every_word_and_respects_the_limit():
    words = [f"w{i}" for i in range(97)]
    text = " ".join(words[:40]) + ". " + " ".join(words[40:])
    parts = split_long(text, _count, 8)
    assert all(_count(p) <= 8 for p in parts)
    assert " ".join(parts).replace(".", "").split() == words


# ---------------------------------------------------------------- bộ thuật ngữ

def test_merge_terms_lets_the_user_win_on_the_same_source_term():
    merged = merge_terms((("Học máy", "default"), ("mạng", "net")), (("học MÁY", "user"), ("khác", "other")))
    assert dict((s.casefold(), t) for s, t in merged) == {"học máy": "user", "mạng": "net", "khác": "other"}
    assert merge_terms((), ()) == ()


def test_parse_glossary_entries_skips_bad_items_and_trims():
    value = {"direction": {}, "entries": [
        {"source_term": " a ", "target_term": " b "}, {"source_term": "", "target_term": "x"},
        {"source_term": "c"}, "junk", {"source_term": "d", "target_term": "e", "extra": 1},
    ]}
    assert parse_glossary_entries(value) == (("a", "b"),)
    assert parse_glossary_entries(None) == () and parse_glossary_entries({"entries": 3}) == ()


def test_parse_pack_glossary_selects_the_direction_and_rejects_bad_shapes():
    vi_en = {"source_lang": "vi", "target_lang": "en"}
    en_vi = {"source_lang": "en", "target_lang": "vi"}
    value = [{"direction": vi_en, "entries": [{"source_term": "a", "target_term": "b"}]},
             {"direction": en_vi, "entries": [{"source_term": "c", "target_term": "d"}]}]
    assert parse_pack_glossary(value, Direction("en", "vi")) == (("c", "d"),)
    assert parse_pack_glossary(value, Direction("de", "fr")) == ()
    for bad in ({"direction": vi_en}, [{"direction": vi_en}], [{"direction": "x", "entries": []}],
                [{"direction": vi_en, "entries": "x"}], [{"direction": vi_en, "entries": [], "extra": 1}]):
        with pytest.raises(PackInvalid):
            parse_pack_glossary(bad, Direction("vi", "en"))
