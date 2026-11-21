"""S-021 pure logic (no models, no torch): deterministic selection, German normalisation, language guess by
stop-words, timing statistics (first repeat dropped). Error counting reuses the S-002 function (read-only).
Copied from ru_survey/ru_core.py (not imported)."""
import random
import statistics
import sys
import tomllib
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "survey"))
from s002_common import count_errors, strip_punctuation  # noqa: E402,F401  (read-only reuse)

CONFIG_PATH = HERE / "config.toml"
VI_ONLY_LETTERS = set("ăâđêôơưĂÂĐÊÔƠƯ")
VI_TONE_MARKS = {"̀", "́", "̃", "̉", "̣"}
BYTES_PER_MB = 2**20
NON_LATIN_MIN_RATIO = 0.5
DE_STOPWORDS = frozenset("der die das und ist nicht ein eine zu den mit von auf für dem auch sich es sie ich wir sind "
                         "wurde werden im des als bei oder aber wie nach noch einen einer eines hat haben wird zum zur "
                         "über um aus dass er war wenn nur dann sein ihr man können kann".split())
EN_STOPWORDS = frozenset("the and is of to in that it for was with as on are be this by at from or have an not were "
                         "has had which but they their its will been he she we you his her can would there what".split())


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def select_ids(ids: list, size: int, seed: int) -> list:
    """Deterministic subset: sort the ids, then `random.Random(seed).sample`. Returned in sample order."""
    ordered = sorted(set(ids))
    return random.Random(seed).sample(ordered, min(size, len(ordered)))


def normalize_de(text: str) -> str:
    """Lock G1: NFC, lower case, punctuation removed; ss-sharp and umlauts kept as written (no ASCII folding)."""
    text = unicodedata.normalize("NFC", text).lower()
    return " ".join(strip_punctuation(text).split())


def has_digit(text: str) -> bool:
    return any(ch.isdigit() for ch in text)


def has_punctuation(text: str) -> bool:
    return any(unicodedata.category(ch).startswith("P") for ch in text)


def has_vietnamese_marks(text: str) -> bool:
    decomposed = unicodedata.normalize("NFD", text)
    return any(ch in VI_ONLY_LETTERS for ch in text) or any(ch in VI_TONE_MARKS for ch in decomposed)


def non_latin_ratio(text: str) -> float | None:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return None
    return sum(not ("LATIN" in unicodedata.name(ch, "")) for ch in letters) / len(letters)


def guess_language(text: str) -> str:
    """'vi' (Vietnamese marks) | 'other' (mostly non-Latin letters) | 'de' | 'en' | 'undetermined' (no stop-word evidence)."""
    ratio = non_latin_ratio(text)
    if ratio is None:
        return "undetermined"
    if ratio >= NON_LATIN_MIN_RATIO:
        return "other"
    if has_vietnamese_marks(text):
        return "vi"
    words = normalize_de(text).split()
    de, en = sum(w in DE_STOPWORDS for w in words), sum(w in EN_STOPWORDS for w in words)
    if de == en:
        return "undetermined"
    return "de" if de > en else "en"


def language_check(hyps: list, expected: str) -> dict:
    """Counts of guessed labels for a list of outputs; n_ok = guessed == expected, n_wrong = a different, determined label."""
    labels = [guess_language(h) for h in hyps]
    counts = {name: labels.count(name) for name in ("de", "en", "vi", "other", "undetermined")}
    return {"expected": expected, "n": len(hyps), "n_ok": counts[expected], "n_wrong": len(hyps) - counts[expected] - counts["undetermined"],
            "n_undetermined": counts["undetermined"], "counts": counts}


def strip_to_asr_style(text: str) -> str:
    """Simulated ASR source without punctuation: lower case, punctuation removed (G6)."""
    return " ".join(strip_punctuation(unicodedata.normalize("NFC", text).lower()).split())


def kept_repeats(repeats: list, discard_first: int) -> list:
    return repeats[discard_first:]


def percentile_95(values: list) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    rank = -(-95 * len(ordered) // 100)
    return ordered[max(rank - 1, 0)]


def median(values: list) -> float | None:
    return statistics.median(values) if values else None


def utterance_time(times_per_repeat: list, discard_first: int) -> float | None:
    """Decode time of one utterance = median of the kept repeats (first repeat is warm-up)."""
    return median(kept_repeats(times_per_repeat, discard_first))


def to_mb(n_bytes: int) -> int:
    return int(round(n_bytes / BYTES_PER_MB))


def pooled_error_rates(pairs: list) -> dict:
    """pairs: [(reference_norm, hypothesis_norm)] -> pooled WER and CER (sum errors / sum reference units)."""
    counts = [count_errors(r, h) for r, h in pairs]
    words, chars = sum(c["ref_words"] for c in counts), sum(c["ref_chars"] for c in counts)
    return {"wer": sum(c["errors"] for c in counts) / words if words else None,
            "cer": sum(c["char_errors"] for c in counts) / chars if chars else None,
            "ref_words": words, "ref_chars": chars}


def split_for_streaming(n_samples: int, step: int) -> tuple:
    """S-021b: starts of the chunks fed before the timer, and the start of the final piece (fed inside the timer).
    The final piece always holds at least one sample (never empty), body chunks are exactly `step` long."""
    if n_samples <= 0 or step <= 0:
        raise ValueError("n_samples and step must be positive")
    last = ((n_samples - 1) // step) * step
    return list(range(0, last, step)), last
