from __future__ import annotations

from dataclasses import dataclass

ERR_VALIDATION = "ERR_VALIDATION"
ERR_NOT_FOUND = "ERR_NOT_FOUND"
ERR_INTERNAL = "ERR_INTERNAL"


class BuildError(Exception):
    """Lỗi nghiệp vụ có mã của hợp đồng. `details` là chuỗi hoặc None, không chứa đường dẫn đầy đủ."""

    code = ERR_INTERNAL

    def __init__(self, message: str, details: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details


class OrderInvalid(BuildError):
    code = ERR_VALIDATION


class SourceMissing(BuildError):
    code = ERR_NOT_FOUND


class BuildFailed(BuildError):
    code = ERR_INTERNAL


class ConversionFailed(Exception):
    """Tiến trình chuyển đổi CTranslate2 thoát lỗi hoặc quá hạn. Services đổi thành BuildFailed."""


@dataclass(frozen=True)
class Direction:
    source_lang: str
    target_lang: str


@dataclass(frozen=True)
class PackLicense:
    name: str
    attribution_text: str
    license_text_file: str
    upstream_url: str
    upstream_revision: str


@dataclass(frozen=True)
class PackBuildOrder:
    source_dir: str
    output_dir: str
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
    license: PackLicense
    glossary_source_file: str | None
    convert_from: str
    quantization: str


@dataclass(frozen=True)
class PackFile:
    path: str
    sha256: str
    size_bytes: int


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
class PackArchive:
    zip_path: str
    pack_id: str
    version: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class RoleFile:
    target: str
    pattern: str


@dataclass(frozen=True)
class Ct2Layout:
    model_files: tuple[str, ...]
    extra_patterns: tuple[str, ...]
    shared_vocabulary_pattern: str
    pair_vocabulary_patterns: tuple[str, ...]
    sentencepiece_pair: tuple[str, str]
    sentencepiece_single: str
    options_file: str


@dataclass(frozen=True)
class EngineTypeSpec:
    plain_files: tuple[str, ...]
    role_files: tuple[RoleFile, ...]
    ct2: Ct2Layout | None
    required_files: tuple[str, ...]
    extra_files: tuple[str, ...] = ()  # tệp nguồn phải có và đi kèm gói, ngoài bố cục bắt buộc (vd. NOTICE)


@dataclass(frozen=True)
class BuildPackConfig:
    manifest_version: int
    manifest_name: str
    glossary_name: str
    zip_suffix: str
    work_dir_prefix: str
    hash_chunk_bytes: int
    converter_timeout_seconds: int
    converter_module: str
    details_max_chars: int
    zip_entry_timestamp: tuple[int, int, int, int, int, int]
    stored_suffixes: tuple[str, ...]
    pack_id_pattern: str
    version_pattern: str
    language_pattern: str
    path_pattern: str
    engine_version_pattern: str
    windows_reserved_names: tuple[str, ...]
    pack_kinds: tuple[str, ...]
    commit_modes: tuple[str, ...]
    tier_names: tuple[str, ...]
    convert_from_values: tuple[str, ...]
    quantization_values: tuple[str, ...]
    ct2_placeholders: tuple[str, ...]
    quantized_marker: str
    kind_engine_types: dict[str, tuple[str, ...]]
    engine_types: dict[str, EngineTypeSpec]

    @classmethod
    def from_toml(cls, raw: dict, layouts: dict) -> "BuildPackConfig":
        """`raw`: configs.toml của workflow; `layouts`: shared_values.pack_file_layouts (đã đọc ở Main)."""
        specs: dict[str, EngineTypeSpec] = {}
        for name, spec in raw["engine_types"].items():
            ct2 = spec.get("ct2")
            specs[name] = EngineTypeSpec(
                plain_files=tuple(spec["plain_files"]),
                role_files=tuple(RoleFile(r["target"], r["pattern"]) for r in spec["role_files"]),
                ct2=None if ct2 is None else Ct2Layout(
                    model_files=tuple(ct2["model_files"]),
                    extra_patterns=tuple(ct2["extra_patterns"]),
                    shared_vocabulary_pattern=ct2["shared_vocabulary_pattern"],
                    pair_vocabulary_patterns=tuple(ct2["pair_vocabulary_patterns"]),
                    sentencepiece_pair=tuple(ct2["sentencepiece_pair"]),
                    sentencepiece_single=ct2["sentencepiece_single"],
                    options_file=ct2["options_file"],
                ),
                required_files=tuple(layouts[name]["required_files"]),
                extra_files=tuple(spec.get("extra_files", ())),
            )
        return cls(
            manifest_version=raw["manifest_version"],
            manifest_name=raw["manifest_name"],
            glossary_name=raw["glossary_name"],
            zip_suffix=raw["zip_suffix"],
            work_dir_prefix=raw["work_dir_prefix"],
            hash_chunk_bytes=raw["hash_chunk_bytes"],
            converter_timeout_seconds=raw["converter_timeout_seconds"],
            converter_module=raw["converter_module"],
            details_max_chars=raw["details_max_chars"],
            zip_entry_timestamp=tuple(raw["zip_entry_timestamp"]),
            stored_suffixes=tuple(raw["stored_suffixes"]),
            pack_id_pattern=raw["pack_id_pattern"],
            version_pattern=raw["version_pattern"],
            language_pattern=raw["language_pattern"],
            path_pattern=raw["path_pattern"],
            engine_version_pattern=raw["engine_version_pattern"],
            windows_reserved_names=tuple(raw["windows_reserved_names"]),
            pack_kinds=tuple(raw["pack_kinds"]),
            commit_modes=tuple(raw["commit_modes"]),
            tier_names=tuple(raw["tier_names"]),
            convert_from_values=tuple(raw["convert_from_values"]),
            quantization_values=tuple(raw["quantization_values"]),
            ct2_placeholders=tuple(raw["ct2_placeholders"]),
            quantized_marker=raw["quantized_marker"],
            kind_engine_types={k: tuple(v) for k, v in raw["kind_engine_types"].items()},
            engine_types=specs,
        )
