from __future__ import annotations

import statistics
import unicodedata
from dataclasses import dataclass

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_DATASET_INVALID = "ERR_DATASET_INVALID"

ORDER_KEYS = ("run_dir", "meta_path")
DIRECTION_KEYS = ("source_lang", "target_lang")
SENTENCE_SCORE_KEYS = (
    "sentence_id", "owner_reference", "chrf_plus_plus", "comet", "translate_ms", "terms_total", "terms_correct",
)
STATS_KEYS = (
    "sentences", "chrf_plus_plus_mean", "comet_mean", "terms_total", "terms_correct", "translate_ms",
    "translate_ms_without_first",
)
PERCENTILE_KEYS = ("median", "p95", "sample_count")
TEXT_SCORE_KEYS = (
    "run_id", "label", "direction", "comet_model", "sentence_scores", "overall", "owner_rewritten",
)


class ScoreError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None, không chứa đường dẫn đầy đủ hay chữ của câu."""

    code = ""

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class OrderInvalid(ScoreError):
    code = ERR_VALIDATION


class NotFound(ScoreError):
    code = ERR_NOT_FOUND


class InputInvalid(ScoreError):
    code = ERR_DATASET_INVALID


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True)
class TermRef:
    term: str
    acceptable: tuple[str, ...]


@dataclass(frozen=True)
class RunInfo:
    """Phần text_eval_manifest mà việc chấm cần."""

    run_id: str
    label: str
    source_lang: str
    target_lang: str
    sentences_path: str
    sentence_ids: tuple[str, ...]
    result_path: str


@dataclass(frozen=True)
class SentenceRow:
    sentence_id: str
    text: str
    reference_translation: str | None


@dataclass(frozen=True)
class ResultItem:
    index: int
    translation: str
    translate_ms: int


@dataclass(frozen=True)
class MetaRow:
    sentence_id: str
    owner_reference: bool
    terms: tuple[TermRef, ...]


@dataclass(frozen=True)
class SentenceScore:
    index: int
    sentence_id: str
    owner_reference: bool
    chrf_plus_plus: float | None
    comet: float | None
    translate_ms: int
    terms_total: int
    terms_correct: int


@dataclass(frozen=True)
class TextScore:
    run_id: str
    label: str
    source_lang: str
    target_lang: str
    comet_model: str
    rows: tuple[SentenceScore, ...]
    overall: dict
    owner_rewritten: dict | None


@dataclass(frozen=True)
class ScoreTextConfig:
    output_name: str
    details_max_chars: int
    chrf_word_order: int
    p95_percent: int
    first_index: int
    comet_script: str
    comet_batch_size: int
    comet_threads: int
    comet_timeout_s: float
    comet_model_name: str
    comet_model_dir_name: str
    comet_revision_file_parts: tuple[str, ...]
    order_keys: tuple[str, ...]
    sentence_keys: tuple[str, ...]
    result_keys: tuple[str, ...]
    item_keys: tuple[str, ...]
    meta_keys: tuple[str, ...]
    term_keys: tuple[str, ...]
    codes: dict

    @classmethod
    def from_toml(cls, raw: dict) -> "ScoreTextConfig":
        comet, shapes = raw["comet"], raw["shapes"]
        return cls(
            output_name=raw["output_name"], details_max_chars=raw["details_max_chars"],
            chrf_word_order=raw["chrf_word_order"], p95_percent=raw["p95_percent"], first_index=raw["first_index"],
            comet_script=comet["script"], comet_batch_size=comet["batch_size"], comet_threads=comet["threads"],
            comet_timeout_s=float(comet["timeout_s"]), comet_model_name=comet["model_name"],
            comet_model_dir_name=comet["model_dir_name"], comet_revision_file_parts=tuple(comet["revision_file_parts"]),
            order_keys=tuple(shapes["order_keys"]), sentence_keys=tuple(shapes["sentence_keys"]),
            result_keys=tuple(shapes["result_keys"]), item_keys=tuple(shapes["item_keys"]),
            meta_keys=tuple(shapes["meta_keys"]), term_keys=tuple(shapes["term_keys"]), codes=dict(raw["issue_codes"]),
        )


def nfc_fold(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def terms_correct(terms: tuple[TermRef, ...], translation: str) -> int:
    """Số thuật ngữ mà bản dịch chứa một cách dịch chấp nhận được (NFC, casefold; như `_terms_correct` của score_run)."""
    folded = nfc_fold(translation)
    return sum(1 for term in terms if any(nfc_fold(x) in folded for x in term.acceptable))


def percentile_pair(values: list[float], p95_percent: int) -> dict:
    """median thường; p95 theo thứ hạng gần nhất (phần tử thứ ceil(p*n/100)), không nội suy. n = 0 -> toàn 0 (như score_run)."""
    count = len(values)
    if count == 0:
        return {"median": 0.0, "p95": 0.0, "sample_count": 0}
    ordered = sorted(values)
    rank = (p95_percent * count + 99) // 100
    return {"median": float(statistics.median(ordered)), "p95": float(ordered[max(rank, 1) - 1]), "sample_count": count}


def mean_or_none(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def stats_of(rows: list[SentenceScore], config: ScoreTextConfig) -> dict:
    """text_score_stats của một tập câu. `translate_ms_without_first` bỏ câu có index first_index của CẢ lần chạy."""
    p = config.p95_percent
    data = {
        "sentences": len(rows),
        "chrf_plus_plus_mean": mean_or_none([r.chrf_plus_plus for r in rows if r.chrf_plus_plus is not None]),
        "comet_mean": mean_or_none([r.comet for r in rows if r.comet is not None]),
        "terms_total": sum(r.terms_total for r in rows),
        "terms_correct": sum(r.terms_correct for r in rows),
        "translate_ms": percentile_pair([r.translate_ms for r in rows], p),
        "translate_ms_without_first": percentile_pair(
            [r.translate_ms for r in rows if r.index != config.first_index], p),
    }
    assert tuple(data) == STATS_KEYS
    return data


def text_score_dict(score: TextScore) -> dict:
    """Đúng các trường của kiểu text_score; không trường nội bộ nào (như index) đi ra ranh giới."""
    data = {
        "run_id": score.run_id, "label": score.label,
        "direction": {"source_lang": score.source_lang, "target_lang": score.target_lang},
        "comet_model": score.comet_model,
        "sentence_scores": [
            {"sentence_id": r.sentence_id, "owner_reference": r.owner_reference, "chrf_plus_plus": r.chrf_plus_plus,
             "comet": r.comet, "translate_ms": r.translate_ms, "terms_total": r.terms_total,
             "terms_correct": r.terms_correct}
            for r in score.rows
        ],
        "overall": score.overall, "owner_rewritten": score.owner_rewritten,
    }
    assert tuple(data) == TEXT_SCORE_KEYS
    return data
