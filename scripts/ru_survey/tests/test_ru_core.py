"""S-018 tests: no models, no data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ru_core as K  # noqa: E402

CFG = K.load_config()
IDS = [f"id{n:04d}" for n in range(1000)]


def test_selection_is_deterministic_and_seed_driven():
    a = K.select_ids(IDS, 300, CFG["selection"]["seed"])
    b = K.select_ids(list(reversed(IDS)), 300, CFG["selection"]["seed"])
    assert a == b and len(a) == 300 and len(set(a)) == 300
    assert a != K.select_ids(IDS, 300, CFG["selection"]["seed"] + 1)
    assert set(a) <= set(IDS)


def test_selection_never_exceeds_population():
    assert len(K.select_ids(IDS[:10], 300, 1)) == 10


def test_normalise_yo_case_and_punctuation():
    assert K.normalize_ru("Ёжик, ЕЛ — яблоко!") == "ежик ел яблоко"
    assert K.normalize_ru("Всё  хорошо.") == K.normalize_ru("все хорошо")
    assert K.normalize_ru("в 2024 году") == "в 2024 году"       # digits kept as written


def test_error_rate_pooled_not_averaged():
    r = K.pooled_error_rates([("а б в г", "а б в г"), ("д", "е")])
    assert r["ref_words"] == 5 and abs(r["wer"] - 1 / 5) < 1e-9


def test_first_repeat_is_dropped_for_time():
    assert K.utterance_time([9.0, 1.0, 3.0], 1) == 2.0
    assert K.utterance_time([9.0, 1.0, 3.0], 0) == 3.0
    assert K.percentile_95(list(range(1, 101))) == 95


def test_alphabet_checks():
    assert K.is_cyrillic_text("привет мир") and not K.is_cyrillic_text("hello world")
    assert K.is_non_cyrillic_output("hello world") and not K.is_non_cyrillic_output("")
    assert K.has_vietnamese_marks("xin chào") and not K.has_vietnamese_marks("hello world")
    assert K.has_punctuation("a, b") and not K.has_punctuation("a b")
