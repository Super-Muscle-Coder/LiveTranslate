from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

KIND_VAD = "vad"
KIND_ASR = "asr"
KIND_MT = "mt"
KIND_PUNCT = "punct"

INTEGRITY_OK = "ok"
INTEGRITY_NOT_VERIFIED = "not_verified"
INTEGRITY_FAILED = "failed"

ERR_VALIDATION = "ERR_VALIDATION"
ERR_CONFLICT = "ERR_CONFLICT"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_PACK_MISSING = "ERR_PACK_MISSING"
ERR_PACK_INVALID = "ERR_PACK_INVALID"
ERR_INTERNAL = "ERR_INTERNAL"


class PackError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None, không chứa đường dẫn tuyệt đối."""

    code = ERR_INTERNAL

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class PackInvalidError(PackError):
    code = ERR_PACK_INVALID


class PackNotFoundError(PackError):
    code = ERR_NOT_FOUND


class PackConflictError(PackError):
    code = ERR_CONFLICT


class PackMissingError(PackError):
    code = ERR_PACK_MISSING


class BadArchiveError(Exception):
    """Tệp không đọc được như zip (hỏng, mã hóa, nén không hỗ trợ)."""


@dataclass(frozen=True)
class ManagePacksConfig:
    packs_dir: str
    engine_version: str
    pivot_language: str
    supported_manifest_version: int
    pack_id_pattern: str
    version_pattern: str
    language_pattern: str
    path_pattern: str
    engine_version_pattern: str
    sha256_pattern: str
    max_entries: int
    max_total_uncompressed_mb: int
    max_file_mb: int
    max_manifest_kb: int
    max_compression_ratio: int
    ratio_check_min_bytes: int
    chunk_bytes: int
    bytes_per_mb: int
    rename_retries: int
    rename_retry_ms: int
    max_license_text_kb: int
    truncated_marker: str
    detail_max_chars: int
    staging_dir_name: str
    old_suffix: str
    removed_suffix: str
    manifest_name: str
    zip_suffix: str
    upload_temp_suffix: str
    windows_reserved_names: tuple[str, ...]
    tier_order: tuple[str, ...]
    commit_modes: tuple[str, ...]
    kind_engine_types: Mapping[str, tuple[str, ...]]

    @classmethod
    def from_toml(cls, packs_dir: str, engine_version: str, raw: Mapping) -> "ManagePacksConfig":
        values = dict(raw)
        for key in ("windows_reserved_names", "tier_order", "commit_modes"):
            values[key] = tuple(values[key])
        values["kind_engine_types"] = {k: tuple(v) for k, v in values["kind_engine_types"].items()}
        return cls(packs_dir=packs_dir, engine_version=engine_version, **values)


@dataclass(frozen=True)
class ZipEntryInfo:
    name: str
    file_size: int
    compress_size: int
    is_dir: bool
    encrypted: bool
    is_symlink: bool


@dataclass(frozen=True)
class Direction:
    source_lang: str
    target_lang: str


@dataclass(frozen=True)
class PackFile:
    path: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class PackLicense:
    name: str
    attribution_text: str
    license_text_file: str
    upstream_url: str
    upstream_revision: str


@dataclass(frozen=True)
class PackManifest:
    manifest_version: int
    pack_id: str
    version: str
    kind: str
    languages: tuple[str, ...]
    directions: tuple[Direction, ...]
    engine_type: str
    commit_mode: str | None
    needs_punctuation: bool
    min_tier: str
    recommended_threads: int
    min_engine_version: str
    files: tuple[PackFile, ...]
    license: PackLicense
    glossary_file: str | None


@dataclass(frozen=True)
class InstalledPack:
    pack_id: str
    version: str
    kind: str
    languages: tuple[str, ...]
    directions: tuple[Direction, ...]
    engine_type: str
    min_tier: str
    size_bytes: int
    integrity: str
    license_name: str
    bundled: bool


@dataclass(frozen=True)
class PackRuntimeInfo:
    pack_id: str
    version: str
    kind: str
    engine_type: str
    directions: tuple[Direction, ...]
    languages: tuple[str, ...]
    commit_mode: str | None
    needs_punctuation: bool
    recommended_threads: int
    files_dir: str
    glossary_file: str | None


@dataclass(frozen=True)
class RouteHop:
    hop_direction: Direction
    pack: PackRuntimeInfo


@dataclass(frozen=True)
class PackRoute:
    direction: Direction
    pivot_used: bool
    vad_pack: PackRuntimeInfo
    asr_pack: PackRuntimeInfo
    punct_pack: PackRuntimeInfo | None
    mt_hops: tuple[RouteHop, ...]


@dataclass(frozen=True)
class LanguageSupport:
    """language_support: ngôn ngữ nghe được (có gói nhận dạng và gói lọc tiếng nói dùng được) và các chiều dịch tới được."""

    speech_languages: tuple[str, ...]
    reachable: tuple[Direction, ...]


@dataclass(frozen=True)
class PackCheckReport:
    pack_id: str
    ok: bool
    files_checked: int
    files_failed: tuple[str, ...]
    reason: str | None


@dataclass(frozen=True)
class PackImportResult:
    pack_id: str
    version: str
    replaced_version: str | None
    files_verified: int


@dataclass(frozen=True)
class LicenseEntry:
    pack_id: str
    component_name: str
    license_name: str
    attribution_text: str
    license_text: str
    upstream_url: str
