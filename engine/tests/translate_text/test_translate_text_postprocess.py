"""translate_text E-020: hậu xử lý (luật ghép lại theo ngôn ngữ đích, viết hoa đầu câu, một lần thử lại khi chưa dịch)."""
from __future__ import annotations

import pytest

from tt_support import EN_DE, EN_VI, VI_EN, FakeModel, Harness, hop, make_config, real_retry_min_words, read_workflow_configs

REAL = {"retry_min_words": real_retry_min_words()}


def fixed(*tokens_per_call):
    """Bộ dịch giả trả tuần tự từng danh sách token (cái cuối lặp lại nếu gọi thêm). Token đầu của body là tiền tố nguồn, bị bỏ."""
    calls = {"n": 0}

    def translate(body):
        index = min(calls["n"], len(tokens_per_call) - 1)
        calls["n"] += 1
        return list(tokens_per_call[index])

    return translate


def run(tmp_path, source, outputs, direction=VI_EN, config=REAL, **harness_kwargs):
    model = FakeModel(translate_fn=fixed(*outputs))
    h = Harness(tmp_path, models={"mt-pack": model}, config=config, **harness_kwargs)
    assert h.begin([hop(direction, h.pack(directions=(direction,)))])[0] == 200
    code, body = h.say(source)
    assert code == 200
    return body["text"], model, h


# ---------------------------------------------------------------- luật ghép lại (tiếng Anh, dữ liệu thật của bộ phát triển)

@pytest.mark.parametrize("produced, expected", [
    ("he is n't here", "he isn't here"),
    ("do n't go", "don't go"),
    ("it 's fine and they 're late", "it's fine and they're late"),
    ("we 've said i 'll go and he 'd stay, i 'm sure", "we've said i'll go and he'd stay, i'm sure"),
    ("it was forty - seven years", "it was forty-seven years"),
    ("at 2: 00 pm", "at 2:00 pm"),
    ("it costs $ 4,700,000 today", "it costs $4,700,000 today"),
    ("it costs € 5 or £ 7", "it costs €5 or £7"),
])
def test_english_detokenisation_rules(tmp_path, produced, expected):
    text, _, _ = run(tmp_path, "xin chào các bạn", [produced.split(" ")])
    assert text == expected


@pytest.mark.parametrize("untouched", [
    "play rock 'n' roll tonight",
    "at 2:00 pm sharp",
    "a mid-day nap",
    "it costs $4,700,000 today",
    "isn't it fine",
    "the 'quoted' word here",
])
def test_english_rules_do_not_touch_correct_text(tmp_path, untouched):
    text, _, _ = run(tmp_path, "xin chào các bạn", [untouched.split(" ")])
    assert text == untouched


def test_vietnamese_target_has_no_rules(tmp_path):
    produced = "không n't - 5 $ 4 2: 00 ."
    text, _, _ = run(tmp_path, "hello there you", [produced.split(" ")], direction=EN_VI)
    assert text == produced


def test_unknown_target_language_has_no_rules(tmp_path):
    produced = "do n't go - now"
    text, _, _ = run(tmp_path, "hello there you", [produced.split(" ")], direction=EN_DE)
    assert text == produced


def test_rules_live_in_config_data_keyed_by_language_code():
    rules = read_workflow_configs()["detokenise_rules"]
    assert set(rules) == {"en"}
    assert len(rules["en"]) == 5


def test_custom_rules_are_applied_per_target_language(tmp_path):
    config = {**REAL, "detokenise_rules": {"vi": [{"pattern": " ,", "replacement": ","}]}}
    text, _, _ = run(tmp_path, "hello there you", [["a", ",", "b"]], direction=EN_VI, config=config)
    assert text == "a, b"
    text, _, _ = run(tmp_path, "xin chào các bạn", [["a", ",", "b"]], direction=VI_EN, config=config)
    assert text == "a , b"


@pytest.mark.parametrize("bad", [
    {"en": [{"pattern": "(", "replacement": "x"}]},
    {"en": [{"pattern": "a"}]},
    {"en": [{"pattern": "a", "replacement": "b", "extra": "c"}]},
    {"English": [{"pattern": "a", "replacement": "b"}]},
    {"en": "not a list"},
])
def test_invalid_rule_tables_are_rejected_when_the_config_is_built(bad):
    with pytest.raises(ValueError):
        make_config(detokenise_rules=bad)


@pytest.mark.parametrize("key", ["retry_beam_size", "retry_min_words"])
def test_retry_values_must_be_positive(key):
    with pytest.raises(ValueError):
        make_config(**{key: 0})


# ---------------------------------------------------------------- viết hoa đầu câu

def test_lowercase_translation_of_an_uppercase_source_is_capitalised_with_diacritics(tmp_path):
    text, _, _ = run(tmp_path, "Hello there you", [["thời", "gian", "hoàn", "vốn"]], direction=EN_VI)
    assert text == "Thời gian hoàn vốn"


def test_a_diacritic_initial_is_capitalised(tmp_path):
    text, _, _ = run(tmp_path, "Hello there you", [["ăn", "cơm"]], direction=EN_VI)
    assert text == "Ăn cơm"


def test_no_capital_when_the_source_starts_lowercase(tmp_path):
    text, _, _ = run(tmp_path, "hello there you", [["thời", "gian"]], direction=EN_VI)
    assert text == "thời gian"


def test_capital_is_applied_after_glossary_terms_are_restored(tmp_path):
    h = Harness(tmp_path, models={"mt-pack": FakeModel(translate_fn=lambda body: ["TERM1", "is", "what"])}, config=REAL,
                user_glossary={("vi", "en"): [("hoàn vốn", "payback")]})
    assert h.begin([hop(VI_EN, h.pack())])[0] == 200
    code, body = h.say("Hoàn vốn là gì")
    assert (code, body["text"]) == (200, "Payback is what")


def test_an_already_capitalised_translation_is_left_alone(tmp_path):
    text, _, _ = run(tmp_path, "Hello there you", [["Thời", "gian"]], direction=EN_VI)
    assert text == "Thời gian"


# ---------------------------------------------------------------- một lần thử lại khi chưa dịch

def test_untranslated_output_is_retried_once_with_the_retry_beam(tmp_path):
    text, model, _ = run(tmp_path, "Bye, yeah.", [["Bye,", "yeah."], ["See", "you"]])
    assert text == "See you"
    assert model.beams == [None, make_config().retry_beam_size] == [None, 4]


def test_the_retry_happens_only_once_even_if_still_untranslated(tmp_path):
    text, model, _ = run(tmp_path, "Bye, yeah.", [["Bye,", "yeah."]])
    assert text == "Bye, yeah."
    assert len(model.calls) == 2


def test_a_retry_equal_to_the_first_output_keeps_it(tmp_path):
    text, model, _ = run(tmp_path, "Bye, yeah.", [["Bye,", "yeah."], ["Bye,", "yeah."]])
    assert text == "Bye, yeah."
    assert model.beams == [None, 4]


def test_comparison_ignores_case_spacing_and_edge_punctuation(tmp_path):
    text, model, _ = run(tmp_path, "Bye, yeah.", [["BYE,", "yeah"], ["Gone", "now"]])
    assert text == "Gone now"
    assert len(model.calls) == 2


def test_a_one_word_source_is_never_retried(tmp_path):
    text, model, _ = run(tmp_path, "Hello", [["Hello"]])
    assert text == "Hello"
    assert model.beams == [None]


def test_a_real_translation_is_not_retried(tmp_path):
    _, model, _ = run(tmp_path, "Bye, yeah.", [["Tạm", "biệt"]])
    assert model.beams == [None]


def test_without_a_word_count_guard_one_word_would_be_retried_so_the_guard_is_configured(tmp_path):
    # retry_min_words là giá trị cấu hình có tên; hạ xuống 1 thì câu một từ cũng thử lại.
    _, model, _ = run(tmp_path, "Hello", [["Hello"], ["Chào"]], config={"retry_min_words": 1})
    assert model.beams == [None, 4]


def test_retry_output_goes_through_the_same_steps(tmp_path):
    text, _, _ = run(tmp_path, "Bye, yeah.", [["Bye,", "yeah."], ["do", "n't", "go", "-", "now"]])
    assert text == "Don't go-now"


def test_retry_translate_ms_covers_both_attempts(tmp_path):
    model = FakeModel(translate_fn=fixed(["Bye,", "yeah."], ["See", "you"]))
    h = Harness(tmp_path, models={"mt-pack": model}, config=REAL)
    model.delay = lambda: h.clock.advance(0.25)
    assert h.begin([hop(VI_EN, h.pack())])[0] == 200
    assert h.say("Bye, yeah.")[0] == 200
    (done,) = h.log.of("translate_done")
    assert done["value_ms"] == pytest.approx(500.0)


def test_no_retry_means_translate_ms_covers_one_attempt(tmp_path):
    model = FakeModel(translate_fn=fixed(["Tạm", "biệt"]))
    h = Harness(tmp_path, models={"mt-pack": model}, config=REAL)
    model.delay = lambda: h.clock.advance(0.25)
    assert h.begin([hop(VI_EN, h.pack())])[0] == 200
    assert h.say("Bye, yeah.")[0] == 200
    (done,) = h.log.of("translate_done")
    assert done["value_ms"] == pytest.approx(250.0)


def test_the_retry_does_not_reuse_the_first_attempts_memo(tmp_path):
    # Hai đích cùng chuỗi vào: lần đầu dùng chung một lần dịch; lần thử lại (beam khác) phải dịch thật.
    model = FakeModel(translate_fn=fixed(["Bye,", "yeah."], ["See", "you"]))
    h = Harness(tmp_path, models={"mt-pack": model}, config=REAL)
    assert h.begin([hop(VI_EN, h.pack())])[0] == 200
    assert h.say("Bye, yeah.")[1]["text"] == "See you"
    assert len(model.calls) == 2
