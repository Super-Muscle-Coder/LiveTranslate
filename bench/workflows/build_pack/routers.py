from __future__ import annotations

import re

from .entities import (
    ERR_INTERNAL,
    ERR_VALIDATION,
    BuildError,
    BuildPackConfig,
    Direction,
    OrderInvalid,
    PackArchive,
    PackBuildOrder,
    PackLicense,
)
from .services import BuildPackService

LABEL_OK = 200
LABEL_VALIDATION = 400
LABEL_NOT_FOUND = 404
LABEL_INTERNAL = 500
LABELS_BY_CODE = {ERR_VALIDATION: LABEL_VALIDATION, "ERR_NOT_FOUND": LABEL_NOT_FOUND, ERR_INTERNAL: LABEL_INTERNAL}

ORDER_KEYS = (
    "source_dir", "output_dir", "pack_id", "version", "kind", "languages", "directions", "engine_type",
    "commit_mode", "needs_punctuation", "min_tier", "recommended_threads", "min_engine_version", "license",
    "glossary_source_file", "convert_from", "quantization",
)
LICENSE_KEYS = ("name", "attribution_text", "license_text_file", "upstream_url", "upstream_revision")
DIRECTION_KEYS = ("source_lang", "target_lang")
ARCHIVE_KEYS = ("zip_path", "pack_id", "version", "sha256", "size_bytes")

Result = tuple[int, object]


def error_body(code: str, message: str, details: str | None = None) -> dict:
    return {"code": code, "message": message, "details": details}


def archive_dict(archive: PackArchive) -> dict:
    data = {
        "zip_path": archive.zip_path, "pack_id": archive.pack_id, "version": archive.version,
        "sha256": archive.sha256, "size_bytes": archive.size_bytes,
    }
    assert tuple(data) == ARCHIVE_KEYS
    return data


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class BuildPackRouter:
    """Điểm giao tiếp build_cli (form cli, `bench build-pack`). Chỉ kiểm hình dạng và đổi định dạng."""

    def __init__(self, service: BuildPackService, config: BuildPackConfig) -> None:
        self._service = service
        self._c = config
        self._pack_id_re = re.compile(config.pack_id_pattern)
        self._version_re = re.compile(config.version_pattern)
        self._language_re = re.compile(config.language_pattern)
        self._engine_version_re = re.compile(config.engine_version_pattern)
        self._reserved = frozenset(n.upper() for n in config.windows_reserved_names)

    def build_cli(self, order: object) -> Result:
        try:
            parsed = self._parse_order(order)
            return LABEL_OK, archive_dict(self._service.build(parsed))
        except BuildError as exc:
            return LABELS_BY_CODE[exc.code], error_body(exc.code, exc.message, exc.details)
        except Exception as exc:  # noqa: BLE001 - lỗi không lường trước
            return LABEL_INTERNAL, error_body(ERR_INTERNAL, f"{type(exc).__name__}: {exc}")

    # ------------------------------------------------------------------ kiểm hình dạng pack_build_order
    def _parse_order(self, raw: object) -> PackBuildOrder:
        if not isinstance(raw, dict):
            raise OrderInvalid("order is not a JSON object")
        if set(raw) != set(ORDER_KEYS):
            missing = sorted(set(ORDER_KEYS) - set(raw))
            extra = sorted(set(raw) - set(ORDER_KEYS))
            raise OrderInvalid("order keys are wrong", f"missing={missing} extra={extra}")
        c = self._c
        for key in ("source_dir", "output_dir"):
            self._string(raw, key)
        pack_id = self._string(raw, "pack_id")
        if (not self._pack_id_re.match(pack_id) or pack_id.endswith(".")
                or pack_id.split(".")[0].upper() in self._reserved):
            raise OrderInvalid("pack_id has wrong format", "pack_id")
        version = self._string(raw, "version")
        if not self._version_re.match(version):
            raise OrderInvalid("version has wrong format", "version")
        kind = self._enum(raw, "kind", c.pack_kinds)
        languages = self._languages(raw["languages"], "languages")
        directions = self._directions(raw["directions"])
        engine_type = self._enum(raw, "engine_type", tuple(c.engine_types))
        commit_mode = raw["commit_mode"]
        if commit_mode is not None and commit_mode not in c.commit_modes:
            raise OrderInvalid("unknown commit_mode", "commit_mode")
        if not isinstance(raw["needs_punctuation"], bool):
            raise OrderInvalid("needs_punctuation must be boolean", "needs_punctuation")
        min_tier = self._enum(raw, "min_tier", c.tier_names)
        threads = raw["recommended_threads"]
        if not _is_int(threads) or threads < 1:
            raise OrderInvalid("recommended_threads must be an integer >= 1", "recommended_threads")
        min_engine = self._string(raw, "min_engine_version")
        if not self._engine_version_re.match(min_engine):
            raise OrderInvalid("min_engine_version cannot be parsed", "min_engine_version")
        license_ = self._license(raw["license"])
        glossary = raw["glossary_source_file"]
        if glossary is not None and not isinstance(glossary, str):
            raise OrderInvalid("glossary_source_file must be a string or null", "glossary_source_file")
        return PackBuildOrder(
            source_dir=raw["source_dir"], output_dir=raw["output_dir"], pack_id=pack_id, version=version, kind=kind,
            languages=languages, directions=directions, engine_type=engine_type, commit_mode=commit_mode,
            needs_punctuation=raw["needs_punctuation"], min_tier=min_tier, recommended_threads=threads,
            min_engine_version=min_engine, license=license_, glossary_source_file=glossary,
            convert_from=self._enum(raw, "convert_from", c.convert_from_values),
            quantization=self._enum(raw, "quantization", c.quantization_values),
        )

    @staticmethod
    def _string(raw: dict, key: str) -> str:
        value = raw[key]
        if not isinstance(value, str) or not value:
            raise OrderInvalid(f"{key} must be a non-empty string", key)
        return value

    @staticmethod
    def _enum(raw: dict, key: str, allowed: tuple[str, ...]) -> str:
        value = raw[key]
        if not isinstance(value, str) or value not in allowed:
            raise OrderInvalid(f"{key} has an unknown value", key)
        return value

    def _languages(self, value: object, key: str) -> tuple[str, ...]:
        if not isinstance(value, list) or not all(isinstance(x, str) and self._language_re.match(x) for x in value):
            raise OrderInvalid("language list has wrong format", key)
        return tuple(value)

    def _directions(self, value: object) -> tuple[Direction, ...]:
        if not isinstance(value, list):
            raise OrderInvalid("directions must be a list", "directions")
        found = []
        for item in value:
            if not isinstance(item, dict) or set(item) != set(DIRECTION_KEYS):
                raise OrderInvalid("direction has wrong keys", "directions")
            for lang in (item["source_lang"], item["target_lang"]):
                if not isinstance(lang, str) or not self._language_re.match(lang):
                    raise OrderInvalid("direction language has wrong format", "directions")
            found.append(Direction(item["source_lang"], item["target_lang"]))
        return tuple(found)

    @staticmethod
    def _license(value: object) -> PackLicense:
        if not isinstance(value, dict) or set(value) != set(LICENSE_KEYS):
            raise OrderInvalid("license has wrong keys", "license")
        if not all(isinstance(value[k], str) for k in LICENSE_KEYS):
            raise OrderInvalid("license values must be strings", "license")
        return PackLicense(**{k: value[k] for k in LICENSE_KEYS})
