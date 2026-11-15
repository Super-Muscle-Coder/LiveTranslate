"""S-017 pure logic (no models, no torch): dataset loading with the hard `v3test-*` / `test` refusal, English clip
selection, segment joining, latency estimate, timing statistics (first repeat dropped), config labels.

Text normalisation and error counting are the functions of S-002 (`scripts/survey/s002_common.py`, read-only):
S-002 compared them with bench (`s002_norm_check.json`: 807 texts, 0 differences), so they are the bench rules (S3 of
plan B-003). They are imported, not copied.
"""
import json
import re
import statistics
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "survey"))
from s002_common import count_errors, normalize_text  # noqa: E402  (read-only reuse, see module docstring)

CONFIG_PATH = HERE / "asr_config.toml"
LABEL_PATTERN = re.compile(r"^E[0-3]@(?P<silence>\d{2,4})ms(?P<hot>\+hotwords)?$")
BYTES_PER_MB = 2**20


def load_config(path: Path = CONFIG_PATH) -> dict:
    with open(path, "rb") as handle:
        return tomllib.load(handle)


class ForbiddenData(Exception):
    """Raised when a request touches a v3test-* set or a `test` split."""


@dataclass(frozen=True)
class Clip:
    dataset_id: str
    clip_id: str
    split: str
    language: str
    audio_path: Path
    duration_ms: int
    reference_text: str
    terms: tuple


def check_dataset_allowed(dataset_id: str, cfg: dict) -> None:
    data = cfg["data"]
    if any(dataset_id.startswith(prefix) for prefix in data["forbidden_dataset_prefixes"]):
        raise ForbiddenData(f"dataset {dataset_id!r} is a v3 test set: never loaded")
    if dataset_id not in data["dev_datasets"]:
        raise ForbiddenData(f"dataset {dataset_id!r} is not in the development list of asr_config.toml")


def load_clips(dataset_id: str, cfg: dict, datasets_dir: Path | None = None) -> list:
    """English `selection` clips of one allowed development set. Clips of any other split are dropped before an
    audio path is built; a dataset id that is forbidden raises before the manifest is opened."""
    check_dataset_allowed(dataset_id, cfg)
    data = cfg["data"]
    base = Path(datasets_dir or data["datasets_dir"]) / dataset_id
    manifest = json.loads((base / "dataset_manifest.json").read_text(encoding="utf-8"))
    clips = []
    for raw in manifest["clips"]:
        if raw["split"] in data["forbidden_splits"] or raw["split"] != data["allowed_split"]:
            continue
        if raw["language"] != data["language"] or not raw.get("reference_text"):
            continue
        clips.append(Clip(dataset_id=dataset_id, clip_id=raw["clip_id"], split=raw["split"], language=raw["language"],
                          audio_path=base / raw["audio_file"], duration_ms=raw["duration_ms"],
                          reference_text=raw["reference_text"],
                          terms=tuple(t["term"] for t in raw.get("terms", []))))
    return clips


def join_segment_texts(texts: list) -> str:
    """Segment texts of one turn, in the order the VAD produced them (time order), joined by one space."""
    return " ".join(t.strip() for t in texts if t and t.strip())


def estimated_endpoint_latency_ms(min_silence_ms: float, decode_ms: float) -> float:
    """Estimated sentence-final latency = silence the VAD waits for + decode time of the segment."""
    return min_silence_ms + decode_ms


def kept_repeats(repeats: list, discard_first: int) -> list:
    """Repeats used for time statistics: the first `discard_first` (warm-up) are dropped."""
    return repeats[discard_first:]


def percentile_95(values: list) -> float | None:
    """Nearest-rank 95th percentile (same rule as S-001 `stats`)."""
    if not values:
        return None
    ordered = sorted(values)
    rank = -(-95 * len(ordered) // 100)          # ceil(0.95 n) in integers
    return ordered[max(rank - 1, 0)]


def median(values: list) -> float | None:
    return statistics.median(values) if values else None


def peak_ram_mb(peak_working_set_bytes: int) -> int:
    """Whole megabytes (the plan wants an integer)."""
    return int(round(peak_working_set_bytes / BYTES_PER_MB))


def make_label(model_key: str, silence_ms: int, hotwords: bool = False) -> str:
    label = f"{model_key}@{silence_ms}ms" + ("+hotwords" if hotwords else "")
    if not LABEL_PATTERN.match(label):
        raise ValueError(f"invalid config label {label!r}")
    return label


def parse_label(label: str) -> dict:
    match = LABEL_PATTERN.match(label)
    if not match:
        raise ValueError(f"invalid config label {label!r}")
    return {"model": label.split("@")[0], "silence_ms": int(match.group("silence")),
            "hotwords": bool(match.group("hot"))}


def term_hits(terms: tuple, hypothesis_text: str) -> tuple:
    """(found, total) of the English term forms (normalised, whole words) in the normalised hypothesis."""
    hyp = f" {normalize_text(hypothesis_text, 'en')} "
    found = sum(1 for t in terms if f" {normalize_text(t, 'en')} " in hyp)
    return found, len(terms)


def is_odd_one_word(text: str) -> bool:
    """Hotword-trial failure marker: empty text, or a single token that is not an ordinary word (non-alphabetic,
    or a piece starting with '<' / '▁' leftovers)."""
    tokens = text.split()
    if not tokens:
        return True
    if len(tokens) > 1:
        return False
    token = tokens[0]
    return not re.fullmatch(r"[A-Za-z][A-Za-z'\-]*[.,!?]?", token)


LATIN_LAST_CODEPOINT = 0x024F    # end of Latin Extended-B
ASCII_LAST_CODEPOINT = 0x7F


def alphabet_flag(text: str) -> str | None:
    """E2 wrong-language check by alphabet only (no language identifier is available in the venv):
    'non_latin' = a letter beyond Latin Extended-B (Cyrillic, CJK, ...); 'non_ascii_latin' = an accented Latin letter,
    which the English reference texts never contain; None = plain English alphabet."""
    flag = None
    for ch in text:
        if ch.isalpha():
            if ord(ch) > LATIN_LAST_CODEPOINT:
                return "non_latin"
            if ord(ch) > ASCII_LAST_CODEPOINT:
                flag = "non_ascii_latin"
    return flag


__all__ = ["count_errors", "normalize_text"]
