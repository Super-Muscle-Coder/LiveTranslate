from __future__ import annotations

from dataclasses import dataclass

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_INTERNAL = "ERR_INTERNAL"


class DatasetError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None."""

    code = ERR_INTERNAL

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class OrderInvalid(DatasetError):
    code = ERR_VALIDATION


class DatasetNotFound(DatasetError):
    code = ERR_NOT_FOUND


class WavUnreadable(Exception):
    """Tệp không mở được bằng `wave` (không phải WAV PCM). Services đổi thành vấn đề E_AUDIO_FORMAT."""


@dataclass(frozen=True)
class WavInfo:
    channels: int
    sample_width_bytes: int
    sample_rate_hz: int
    frame_count: int


@dataclass(frozen=True)
class Issue:
    clip_id: str | None
    code: str
    message: str


@dataclass(frozen=True)
class DatasetReport:
    dataset_id: str
    ok: bool
    clip_count: int
    speaker_count: int
    issues: tuple[Issue, ...]


@dataclass(frozen=True)
class IssueCodes:
    manifest_shape: str
    id_format: str
    duplicate_clip_id: str
    language_format: str
    consent_missing: str
    audio_path: str
    audio_missing: str
    audio_format: str
    duration_mismatch: str
    silence_has_reference: str
    reference_missing: str
    translation_lang: str
    silence_flag: str
    no_terms: str
    speaker_in_both_splits: str
    split_none: str


@dataclass(frozen=True)
class ValidateConfig:
    manifest_name: str
    duration_tolerance_ms: int
    details_max_chars: int
    error_prefix: str
    id_pattern: str
    language_pattern: str
    manifest_keys: tuple[str, ...]
    clip_keys: tuple[str, ...]
    term_keys: tuple[str, ...]
    dataset_kinds: tuple[str, ...]
    splits: tuple[str, ...]
    split_selection: str
    split_test: str
    split_none: str
    no_speaker: str
    scored_kinds: tuple[str, ...]
    split_required_kinds: tuple[str, ...]
    terminology_kind: str
    silence_kind: str
    wav_channels: int
    wav_sample_width_bytes: int
    codes: IssueCodes

    @classmethod
    def from_toml(cls, raw: dict) -> "ValidateConfig":
        return cls(
            manifest_name=raw["manifest_name"],
            duration_tolerance_ms=raw["duration_tolerance_ms"],
            details_max_chars=raw["details_max_chars"],
            error_prefix=raw["error_prefix"],
            id_pattern=raw["id_pattern"],
            language_pattern=raw["language_pattern"],
            manifest_keys=tuple(raw["manifest_keys"]),
            clip_keys=tuple(raw["clip_keys"]),
            term_keys=tuple(raw["term_keys"]),
            dataset_kinds=tuple(raw["dataset_kinds"]),
            splits=tuple(raw["splits"]),
            split_selection=raw["split_selection"],
            split_test=raw["split_test"],
            split_none=raw["split_none"],
            no_speaker=raw["no_speaker"],
            scored_kinds=tuple(raw["scored_kinds"]),
            split_required_kinds=tuple(raw["split_required_kinds"]),
            terminology_kind=raw["terminology_kind"],
            silence_kind=raw["silence_kind"],
            wav_channels=raw["wav_channels"],
            wav_sample_width_bytes=raw["wav_sample_width_bytes"],
            codes=IssueCodes(**raw["issue_codes"]),
        )
