from __future__ import annotations

import re
from dataclasses import dataclass

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_DATASET_INVALID = "ERR_DATASET_INVALID"
ERR_ENGINE_FAILED = "ERR_ENGINE_FAILED"
ERR_INTERNAL = "ERR_INTERNAL"

DIRECTION_KEYS = ("source_lang", "target_lang")
ORDER_KEYS = ("label", "sentences_path", "direction", "mt_threads", "engine_data_root", "pack_archives", "out_dir")
MANIFEST_KEYS = (
    "run_id", "label", "direction", "sentences_path", "sentence_ids", "result_path", "engine_version", "pack_ids",
    "load_ms", "started_wall_ms",
)
ENGINE_ORDER_KEYS = ("direction", "mt_threads", "sentences", "output_path")
QUERY_KEYS = ("run_dir",)


class EvalError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None, không chứa đường dẫn đầy đủ."""

    code = ERR_INTERNAL

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class OrderInvalid(EvalError):
    code = ERR_VALIDATION


class EvalNotFound(EvalError):
    code = ERR_NOT_FOUND


class SentencesInvalid(EvalError):
    code = ERR_DATASET_INVALID


class EngineFailed(EvalError):
    code = ERR_ENGINE_FAILED


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True)
class Direction:
    source_lang: str
    target_lang: str


@dataclass(frozen=True)
class TextEvalOrder:
    label: str
    sentences_path: str
    direction: Direction
    mt_threads: int
    engine_data_root: str
    pack_archives: tuple[str, ...]
    out_dir: str


@dataclass(frozen=True)
class Sentence:
    sentence_id: str
    language: str
    text: str
    reference_translation: str | None
    translation_target_lang: str | None


@dataclass(frozen=True)
class EngineResult:
    returncode: int | None
    stdout: str
    stderr_tail: str
    timed_out: bool


@dataclass(frozen=True)
class EngineSummary:
    output_path: str
    sentence_count: int
    engine_version: str
    pack_ids: tuple[str, ...]
    load_ms: int


@dataclass(frozen=True)
class TextEvalManifest:
    run_id: str
    label: str
    direction: Direction
    sentences_path: str
    sentence_ids: tuple[str, ...]
    result_path: str
    engine_version: str
    pack_ids: tuple[str, ...]
    load_ms: int
    started_wall_ms: int


@dataclass(frozen=True)
class TextEvalConfig:
    engine_mode: str
    translate_command: str
    import_command: str
    details_max_chars: int
    sentences_copy_name: str
    engine_order_name: str
    result_name: str
    manifest_name: str
    environment_name: str
    run_id_repeat_infix: str
    id_pattern: str
    language_pattern: str
    id_max_chars: int
    timestamp_chars: int
    min_mt_threads: int
    translate_base_timeout_s: float
    translate_per_sentence_timeout_s: float
    import_timeout_s: float
    sentence_keys: tuple[str, ...]
    summary_keys: tuple[str, ...]
    result_keys: tuple[str, ...]
    item_keys: tuple[str, ...]
    environment_libraries: tuple[str, ...]
    code_file_unreadable: str
    code_line_shape: str
    code_id_format: str
    code_duplicate_id: str
    code_language_format: str
    code_text_empty: str
    code_reference_shape: str
    code_target_mismatch: str
    code_no_sentence: str

    @classmethod
    def from_toml(cls, raw: dict) -> "TextEvalConfig":
        codes = raw["issue_codes"]
        return cls(
            engine_mode=raw["engine_mode"], translate_command=raw["translate_command"],
            import_command=raw["import_command"], details_max_chars=raw["details_max_chars"],
            sentences_copy_name=raw["sentences_copy_name"], engine_order_name=raw["engine_order_name"],
            result_name=raw["result_name"], manifest_name=raw["manifest_name"],
            environment_name=raw["environment_name"], run_id_repeat_infix=raw["run_id_repeat_infix"],
            id_pattern=raw["id_pattern"], language_pattern=raw["language_pattern"], id_max_chars=raw["id_max_chars"],
            timestamp_chars=raw["timestamp_chars"], min_mt_threads=raw["min_mt_threads"],
            translate_base_timeout_s=float(raw["translate_base_timeout_s"]),
            translate_per_sentence_timeout_s=float(raw["translate_per_sentence_timeout_s"]),
            import_timeout_s=float(raw["import_timeout_s"]), sentence_keys=tuple(raw["sentence_keys"]),
            summary_keys=tuple(raw["summary_keys"]), result_keys=tuple(raw["result_keys"]),
            item_keys=tuple(raw["item_keys"]), environment_libraries=tuple(raw["environment_libraries"]),
            code_file_unreadable=codes["file_unreadable"], code_line_shape=codes["line_shape"],
            code_id_format=codes["id_format"], code_duplicate_id=codes["duplicate_id"],
            code_language_format=codes["language_format"], code_text_empty=codes["text_empty"],
            code_reference_shape=codes["reference_shape"], code_target_mismatch=codes["target_mismatch"],
            code_no_sentence=codes["no_sentence"],
        )

    def max_label_chars(self) -> int:
        """Nhãn dài nhất để run_id '<label>-r0-<dấu thời gian>' vẫn không quá id_max_chars."""
        return self.id_max_chars - len(self.run_id_repeat_infix) - self.timestamp_chars

    def id_regex(self) -> "re.Pattern[str]":
        return re.compile(self.id_pattern)

    def language_regex(self) -> "re.Pattern[str]":
        return re.compile(self.language_pattern)
