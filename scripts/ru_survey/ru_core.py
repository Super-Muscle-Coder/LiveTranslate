"""S-018 pure logic (no models, no torch): deterministic selection, Russian normalisation, alphabet checks,
timing statistics (first repeat dropped). Error counting reuses the S-002 function (read-only, bench rules)."""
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
CYRILLIC_FIRST, CYRILLIC_LAST = 0x0400, 0x04FF
CYRILLIC_MIN_RATIO = 0.5
VI_ONLY_LETTERS = set("ăâđêôơưĂÂĐÊÔƠƯ")
VI_TONE_MARKS = {"̀", "́", "̃", "̉", "̣"}   # grave, acute, tilde, hook above, dot below
BYTES_PER_MB = 2**20


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


def select_ids(ids: list, size: int, seed: int) -> list:
    """Deterministic subset: sort the ids, then `random.Random(seed).sample`. Returned in sample order."""
    ordered = sorted(set(ids))
    return random.Random(seed).sample(ordered, min(size, len(ordered)))


def normalize_ru(text: str) -> str:
    """NFC, lower case, yo -> ye, punctuation removed (apostrophe rule of S-002), digits kept as written."""
    text = unicodedata.normalize("NFC", text).lower().replace("ё", "е")
    return " ".join(strip_punctuation(text).split())


def has_digit(text: str) -> bool:
    return any(ch.isdigit() for ch in text)


def has_punctuation(text: str) -> bool:
    return any(unicodedata.category(ch).startswith("P") for ch in text)


def cyrillic_ratio(text: str) -> float | None:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return None
    return sum(CYRILLIC_FIRST <= ord(ch) <= CYRILLIC_LAST for ch in letters) / len(letters)


def is_cyrillic_text(text: str) -> bool:
    """Russian-alphabet check: at least half of the letters are Cyrillic (empty / letterless text: False)."""
    ratio = cyrillic_ratio(text)
    return ratio is not None and ratio >= CYRILLIC_MIN_RATIO


def is_non_cyrillic_output(text: str) -> bool:
    """ASR output that has letters but is not Cyrillic: sign of a wrong-language guess."""
    ratio = cyrillic_ratio(text)
    return ratio is not None and ratio < CYRILLIC_MIN_RATIO


def has_vietnamese_marks(text: str) -> bool:
    decomposed = unicodedata.normalize("NFD", text)
    return any(ch in VI_ONLY_LETTERS for ch in text) or any(ch in VI_TONE_MARKS for ch in decomposed)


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
