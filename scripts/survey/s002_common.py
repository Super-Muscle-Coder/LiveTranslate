"""S-002 shared code: configs (every number has a name), text normalisation, error counting, paired bootstrap,
dataset loading with the hard `test` filter, envit5 prefix handling.

Stays torch-free (the ASR children import it). Normalisation copies rule S3 of plan B-003 (bench is NOT imported;
`s002_check_norm.py` compares the two implementations in a child process of bench\\.venv).
"""
import datetime
import json
import random
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

# ------------------------------------------------------------------------------------------------ configs
ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "results" / "survey"
MODELS_DIR = Path(r"E:\LiveTranslate_models")
DATASETS_DIR = Path(r"E:\LiveTranslateData\datasets")
COMET_DIR = MODELS_DIR / "comet"
BENCH_COMET_PYTHON = ROOT / "bench" / "comet" / ".venv" / "Scripts" / "python.exe"
BENCH_COMET_SCRIPT = ROOT / "bench" / "comet" / "score_comet.py"
BENCH_PYTHON = ROOT / "bench" / ".venv" / "Scripts" / "python.exe"
ENVIT5_PACK_ZIP = MODELS_DIR / "packs" / "mt-envit5-1.0.0.zip"

SESSION = "S-002"
SELECTION = "selection"
FORBIDDEN_SPLIT = "test"            # never loaded (doc 03 section 4.2); one-time use at the end of the project
SPLIT_NONE = "none"                 # ds-silence only (no reference text, no split)
ALLOWED_SPLITS = (SELECTION, SPLIT_NONE)

MAIN_DATASET = "ds-clean"
HARD_DATASETS = ("ds-quiet", "ds-loud", "ds-fast", "ds-slow", "ds-disfluent", "ds-mispron")
QUALITY_DATASETS = (MAIN_DATASET,) + HARD_DATASETS
SILENCE_DATASET = "ds-silence"
DISFLUENT_DATASET = "ds-disfluent"

ASR_THREADS = 2
MT_THREADS = 2
SAMPLE_RATE = 16000
WHISPER_WINDOW_S = 30
BEAM_SIZE = 1                       # greedy everywhere
MT_MAX_DECODING_LENGTH = 256
WHISPER_MAX_LENGTH = 224
BOOTSTRAP_ROUNDS = 1000
BOOTSTRAP_SEED = 20261030
CI_LOW_PERCENT = 2.5
CI_HIGH_PERCENT = 97.5
CHRF_WORD_ORDER = 2
COMET_BATCH_SIZE = 8
COMET_THREADS = 0                   # 0 = let torch choose
COMET_TIMEOUT_S = 7200
SILENCE_HEAD_WORDS = 8              # leading normalised words shown for ds-silence
MACHINE_BUSY_NOTE = "machine busy (P-000 ran at the same time): decode_seconds is NOT a speed measurement"

ASR_OUT = RESULTS / "s002_asr.jsonl"
MT_OUT = RESULTS / "s002_mt.jsonl"
RUN_LOG = RESULTS / "s002_run_log.jsonl"
NORM_CHECK_OUT = RESULTS / "s002_norm_check.json"
REPORT_OUT = RESULTS / "s002_report.md"
SUMMARY_OUT = RESULTS / "s002_summary.json"

# fillers removed from the HYPOTHESIS only (never from the reference), ds-disfluent only (plan 30/10)
FILLERS = {
    "vi": ("à", "ừm", "ừ", "ờ", "ơ", "ừa", "ạ"),
    "en": ("uh", "um", "uhm", "er", "ah", "hmm"),
}

# normalisation (rule S3 of plan B-003)
TONE_MARKS = frozenset(["\u0300", "\u0301", "\u0309", "\u0303", "\u0323"])   # grave, acute, hook, tilde, dot below
TONE_RULES = (("o", ("a", "e")), ("u", ("y",)))
APOSTROPHES = ("'", "\u2019")
NUMBER_PATTERN = r"(?<!\w)\d+(?!\w)"
MAX_SPOKEN_NUMBER = 999999

NUMBER_WORDS = {
    "vi": {
        "units": ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"], "teens": None,
        "ten_word": "mười", "tens_words": None, "tens_suffix": "mươi",
        "special_after_tens": {1: "mốt", 5: "lăm"}, "special_after_ten": {5: "lăm"},
        "hundred": "trăm", "thousand": "nghìn", "linh_word": "linh", "zero_hundred_after_thousand": True,
        "synonyms": {"ngàn": "nghìn", "lẻ": "linh", "nhăm": "lăm"},
    },
    "en": {
        "units": ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"],
        "teens": ["ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                  "nineteen"],
        "ten_word": "", "tens_words": ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty",
                                       "ninety"],
        "tens_suffix": "", "special_after_tens": {}, "special_after_ten": {},
        "hundred": "hundred", "thousand": "thousand", "linh_word": "", "zero_hundred_after_thousand": False,
        "synonyms": {},
    },
}


# ------------------------------------------------------------------------------------------------ normalisation
def _below_100(w: dict, number: int) -> str:
    if number < 10:
        return w["units"][number]
    if number < 20:
        if w["teens"] is not None:
            return w["teens"][number - 10]
        unit = number - 10
        return w["ten_word"] if unit == 0 else f"{w['ten_word']} {w['special_after_ten'].get(unit, w['units'][unit])}"
    tens, unit = divmod(number, 10)
    base = w["tens_words"][tens] if w["tens_words"] is not None else f"{w['units'][tens]} {w['tens_suffix']}"
    return base if unit == 0 else f"{base} {w['special_after_tens'].get(unit, w['units'][unit])}"


def _below_1000(w: dict, number: int, zero_hundreds: bool) -> str:
    hundreds, rest = divmod(number, 100)
    parts = []
    if hundreds:
        parts.append(f"{w['units'][hundreds]} {w['hundred']}")
    elif zero_hundreds and rest:
        parts.append(f"{w['units'][0]} {w['hundred']}")
    if rest:
        if rest < 10 and parts:
            if w["linh_word"]:
                parts.append(w["linh_word"])
            parts.append(w["units"][rest])
        else:
            parts.append(_below_100(w, rest))
    return " ".join(parts)


def spell_number(language: str, number: int) -> str:
    w = NUMBER_WORDS[language]
    if number == 0:
        return w["units"][0]
    thousands, rest = divmod(number, 1000)
    parts = []
    if thousands:
        parts.append(f"{_below_1000(w, thousands, False)} {w['thousand']}")
    if rest:
        parts.append(_below_1000(w, rest, bool(thousands) and w["zero_hundred_after_thousand"]))
    return " ".join(parts)


def unify_tone_position(text: str) -> str:
    """o+tone+a -> oa+tone, u+tone+y -> uy+tone (hòa -> hoà, thủy -> thuỷ)."""
    decomposed = unicodedata.normalize("NFD", text)
    out = []
    i, size = 0, len(decomposed)
    while i < size:
        moved = False
        if i + 2 < size and decomposed[i + 1] in TONE_MARKS:
            for first, second in TONE_RULES:
                if decomposed[i] == first and decomposed[i + 2] in second \
                        and (i + 3 >= size or unicodedata.combining(decomposed[i + 3]) == 0):
                    out.append(decomposed[i] + decomposed[i + 2] + decomposed[i + 1])
                    i += 3
                    moved = True
                    break
        if not moved:
            out.append(decomposed[i])
            i += 1
    return unicodedata.normalize("NFC", "".join(out))


def strip_punctuation(text: str) -> str:
    """Every Unicode P* character becomes a space, except an apostrophe between two letters (don't)."""
    out = []
    for index, ch in enumerate(text):
        if not unicodedata.category(ch).startswith("P"):
            out.append(ch)
        elif ch in APOSTROPHES and 0 < index < len(text) - 1 and text[index - 1].isalpha() and text[index + 1].isalpha():
            out.append(APOSTROPHES[0])
        else:
            out.append(" ")
    return "".join(out)


def normalize_text(text: str, language: str) -> str:
    text = unicodedata.normalize("NFC", text).lower()
    text = unify_tone_position(text)
    if language in NUMBER_WORDS:
        def spell(match):
            digits = match.group(0)
            if (len(digits) > 1 and digits[0] == "0") or int(digits) > MAX_SPOKEN_NUMBER:
                return digits
            return f" {spell_number(language, int(digits))} "

        text = re.sub(NUMBER_PATTERN, spell, text)
    text = strip_punctuation(text)
    tokens = text.split()
    synonyms = NUMBER_WORDS.get(language, {}).get("synonyms", {})
    if synonyms:
        tokens = [synonyms.get(token, token) for token in tokens]
    return " ".join(tokens)


def remove_fillers(normalized: str, language: str) -> str:
    """Drop fillers standing alone as a word of a NORMALISED hypothesis (ds-disfluent only)."""
    fillers = set(FILLERS.get(language, ()))
    return " ".join(token for token in normalized.split() if token not in fillers)


# ------------------------------------------------------------------------------------------------ error counting
def edit_distance(ref: list, hyp: list) -> int:
    """Levenshtein distance (substitutions + deletions + insertions, each 1)."""
    previous = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        current = [i]
        for j, h in enumerate(hyp, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (r != h)))
        previous = current
    return previous[-1]


def count_errors(reference_norm: str, hypothesis_norm: str) -> dict:
    """Word errors (whitespace tokens; Vietnamese: one syllable per token) and character errors (spaces ignored)."""
    ref_words, hyp_words = reference_norm.split(), hypothesis_norm.split()
    ref_chars, hyp_chars = list(reference_norm.replace(" ", "")), list(hypothesis_norm.replace(" ", ""))
    return {"ref_words": len(ref_words), "errors": edit_distance(ref_words, hyp_words),
            "ref_chars": len(ref_chars), "char_errors": edit_distance(ref_chars, hyp_chars)}


def pooled_rate(errors: list, totals: list) -> float | None:
    """Pooled rate = sum of errors / sum of reference units (never an average of per-sentence rates)."""
    total = sum(totals)
    return None if total == 0 else sum(errors) / total


# ------------------------------------------------------------------------------------------------ bootstrap
def paired_bootstrap(n: int, statistic, rounds: int = BOOTSTRAP_ROUNDS, seed: int = BOOTSTRAP_SEED) -> dict:
    """Paired bootstrap over clips: every round draws n clip indices WITH replacement ONCE and evaluates `statistic`
    (which scores both systems on the same drawn indices and returns A - B). One speaker, so no stratification."""
    rng = random.Random(seed)
    values = []
    for _ in range(rounds):
        indices = [rng.randrange(n) for _ in range(n)]
        values.append(statistic(indices))
    values.sort()
    low = values[round(CI_LOW_PERCENT / 100 * (rounds - 1))]
    high = values[round(CI_HIGH_PERCENT / 100 * (rounds - 1))]
    point = statistic(list(range(n)))
    return {"point": point, "ci_low": low, "ci_high": high, "rounds": rounds, "seed": seed, "n": n,
            "excludes_zero": bool(low > 0 or high < 0), "mean_of_rounds": sum(values) / len(values)}


# ------------------------------------------------------------------------------------------------ punctuation forms
SENTENCE_ENDINGS = (".", "?", "!", "\u2026")


def engine_punctuation(text: str) -> str:
    """Engine rule R10 (needs_punctuation=true): trim extra spaces, lower-case, capitalise the first letter,
    add '.' unless the last character is . ? ! …"""
    text = " ".join(text.split()).lower()
    if not text:
        return text
    for index, ch in enumerate(text):
        if ch.isalpha():
            text = text[:index] + ch.upper() + text[index + 1:]
            break
    if text[-1] not in SENTENCE_ENDINGS:
        text += "."
    return text


def source_forms(reference_text: str, direction: str) -> dict:
    """Source-text forms of doc 02 section 4.5: a = exact text, b = punctuation stripped then engine rule R10,
    c = punctuation stripped, lower case."""
    stripped = " ".join(strip_punctuation(reference_text).lower().split())
    return {"a": reference_text, "b": engine_punctuation(stripped), "c": stripped}


# ------------------------------------------------------------------------------------------------ envit5 prefix handling
def envit5_source_text(text: str, source_lang: str, template: str) -> str:
    return template.format(source_lang=source_lang) + text


def strip_output_prefix(text: str, source_lang: str, target_lang: str, templates: list) -> str:
    """Cut a leading '<lang>: ' prefix the model echoes (engine reads the templates from ct2_options.json)."""
    for template in templates:
        prefix = template.format(source_lang=source_lang, target_lang=target_lang)
        if text.startswith(prefix):
            return text[len(prefix):]
    return text


# ------------------------------------------------------------------------------------------------ data loading
@dataclass(frozen=True)
class Clip:
    dataset_id: str
    clip_id: str
    speaker_id: str
    split: str
    language: str
    audio_path: Path
    duration_ms: int
    reference_text: str | None
    reference_translation: str | None
    translation_target_lang: str | None
    expect_silence: bool


class TestSplitRefused(Exception):
    pass


def load_clips(dataset_id: str, requested_splits: tuple = (SELECTION,), datasets_dir: Path = DATASETS_DIR) -> tuple:
    """Read the manifest, keep only allowed splits. Returns (clips, dropped_counts).
    A request that names `test` is refused. Clips whose split is `test` are counted and dropped HERE, before any
    audio path is built."""
    if FORBIDDEN_SPLIT in requested_splits:
        raise TestSplitRefused("split 'test' is reserved for the one-time final evaluation")
    for split in requested_splits:
        if split not in ALLOWED_SPLITS:
            raise TestSplitRefused(f"split {split!r} is not allowed in S-002")
    base = datasets_dir / dataset_id
    manifest = json.loads((base / "dataset_manifest.json").read_text(encoding="utf-8"))
    kept, dropped = [], {}
    for raw in manifest["clips"]:
        split = raw["split"]
        if split not in requested_splits:
            dropped[split] = dropped.get(split, 0) + 1
            continue
        kept.append(Clip(dataset_id=dataset_id, clip_id=raw["clip_id"], speaker_id=raw["speaker_id"], split=split,
                         language=raw["language"], audio_path=base / raw["audio_file"], duration_ms=raw["duration_ms"],
                         reference_text=raw["reference_text"], reference_translation=raw["reference_translation"],
                         translation_target_lang=raw["translation_target_lang"],
                         expect_silence=bool(raw["expect_silence"])))
    return kept, dropped


# ------------------------------------------------------------------------------------------------ small helpers
def now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat()


def append_jsonl(path: Path, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def lib_version(name: str) -> str | None:
    from importlib import metadata
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None
