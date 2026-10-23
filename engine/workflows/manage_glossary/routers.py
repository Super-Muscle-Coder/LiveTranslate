from __future__ import annotations

import re
import sys
import traceback

from .adapters import GlossaryStore
from .entities import (
    DIRECTION_KEYS,
    GLOSSARY_ENTRY_KEYS,
    GLOSSARY_TABLE_KEYS,
    Direction,
    GlossaryEntry,
    GlossaryInvalid,
    GlossaryTable,
    ManageGlossaryConfig,
)
from .services import ManageGlossaryService

ERR_VALIDATION = "ERR_VALIDATION"
ERR_INTERNAL = "ERR_INTERNAL"


def _error(label: int, code: str, message: str, details: str | None = None) -> tuple[int, dict]:
    return label, {"code": code, "message": message, "details": details}


def _exact_keys(value, keys: tuple, what: str) -> None:
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"{what} must be an object with exactly the keys {', '.join(keys)}")


class ManageGlossaryRouter:
    """Khuôn Routers của plan E-005: mỗi điểm giao tiếp là một phương thức, nhận dict, trả (nhãn, thân).

    Chưa có máy chủ HTTP: hai phương thức http chỉ được gọi trong test cho tới khi có máy chủ cục bộ.
    """

    def __init__(self, config: ManageGlossaryConfig, *, store=None):
        self._config = config
        self._language_re = re.compile(config.language_code_pattern)
        self._service = ManageGlossaryService(config, store or GlossaryStore(config.glossary_file))

    # address: "GET /glossary"
    def get_glossary_http(self, payload: dict) -> tuple[int, dict]:
        try:
            direction = self._parse_direction(payload)
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, "invalid direction", str(exc))
        try:
            return 200, self._service.get(direction).as_dict()
        except Exception as exc:
            return self._internal(exc)

    # address: "PUT /glossary"
    def save_glossary(self, payload: dict) -> tuple[int, dict]:
        try:
            table = self._parse_table(payload)
        except ValueError as exc:
            return _error(400, ERR_VALIDATION, "invalid glossary table", str(exc))
        try:
            return 200, self._service.save(table).as_dict()
        except GlossaryInvalid as exc:
            return _error(400, ERR_VALIDATION, "glossary table breaks a limit", str(exc))
        except Exception as exc:
            return self._internal(exc)

    # address: "get_glossary_table"
    def get_glossary_local(self, payload: dict) -> tuple[int, dict]:
        direction = self._parse_direction(payload)
        return 200, self._service.get(direction).as_dict()

    @staticmethod
    def _internal(exc: Exception) -> tuple[int, dict]:
        traceback.print_exc(file=sys.stderr)
        return _error(500, ERR_INTERNAL, "internal error", type(exc).__name__)

    def _parse_direction(self, value) -> Direction:
        _exact_keys(value, DIRECTION_KEYS, "direction")
        for key in DIRECTION_KEYS:
            if not isinstance(value[key], str) or not self._language_re.fullmatch(value[key]):
                raise ValueError(f"direction.{key} is not a language code")
        return Direction(value["source_lang"], value["target_lang"])

    def _parse_table(self, value) -> GlossaryTable:
        _exact_keys(value, GLOSSARY_TABLE_KEYS, "glossary_table")
        direction = self._parse_direction(value["direction"])
        if not isinstance(value["entries"], list):
            raise ValueError("entries must be a list")
        entries = []
        for item in value["entries"]:
            _exact_keys(item, GLOSSARY_ENTRY_KEYS, "glossary_entry")
            if not all(isinstance(item[k], str) for k in GLOSSARY_ENTRY_KEYS):
                raise ValueError("glossary_entry terms must be strings")
            entries.append(GlossaryEntry(item["source_term"], item["target_term"]))
        return GlossaryTable(direction, tuple(entries))
