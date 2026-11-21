"""S-021 tests: no models, no data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import de_core as K  # noqa: E402

CFG = K.load_config()
IDS = [f"id{n:04d}" for n in range(1000)]


def test_selection_is_deterministic_and_seed_driven():
    assert CFG["selection"]["seed"] == 20261120
    a = K.select_ids(IDS, 300, CFG["selection"]["seed"])
    b = K.select_ids(list(reversed(IDS)), 300, CFG["selection"]["seed"])
    assert a == b and len(a) == 300 and len(set(a)) == 300
    assert a != K.select_ids(IDS, 300, CFG["selection"]["seed"] + 1)


def test_selection_never_exceeds_population():
    assert len(K.select_ids(IDS[:10], 300, 1)) == 10


def test_normalise_de_keeps_sharp_s_and_umlauts():
    assert K.normalize_de("Die Straße, ÜBER Köln!") == "die straße über köln"
    assert K.normalize_de("Schön  „gut“.") == K.normalize_de("schön gut")
    assert K.normalize_de("über") == "über"          # NFC composes the umlaut
    assert K.normalize_de("Maße") != K.normalize_de("Masse")   # no ASCII folding


def test_error_rate_pooled_not_averaged():
    r = K.pooled_error_rates([("a b c d", "a b c d"), ("e", "f")])
    assert r["ref_words"] == 5 and abs(r["wer"] - 1 / 5) < 1e-9


def test_first_repeat_is_dropped_for_time():
    assert K.utterance_time([9.0, 1.0, 3.0], 1) == 2.0
    assert K.utterance_time([9.0, 1.0, 3.0], 0) == 3.0
    assert K.percentile_95(list(range(1, 101))) == 95


def test_language_guess():
    assert K.guess_language("Das ist nicht der Hund und die Katze") == "de"
    assert K.guess_language("This is not the dog and the cat") == "en"
    assert K.guess_language("Xin chào các bạn") == "vi"
    assert K.guess_language("Привет мир") == "other"
    assert K.guess_language("Berlin") == "undetermined"
    c = K.language_check(["Das ist der Hund", "This is the dog", "Berlin"], "de")
    assert (c["n_ok"], c["n_wrong"], c["n_undetermined"]) == (1, 1, 1)


def test_split_for_streaming_covers_audio_and_last_piece_nonempty():
    import de_core as K
    for n, step in [(1600, 1600), (1601, 1600), (4800, 1600), (5000, 1600), (1, 1600)]:
        body, last = K.split_for_streaming(n, step)
        assert body == list(range(0, last, step))
        assert 0 < n - last <= step                       # final piece: 1..step samples
        assert all(b + step <= last for b in body)        # body chunks are full-length and end before the final piece
