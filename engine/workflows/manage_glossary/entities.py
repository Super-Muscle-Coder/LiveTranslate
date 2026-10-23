from __future__ import annotations

from dataclasses import dataclass

# Khóa đúng như object_keys của hợp đồng (data_schema).
DIRECTION_KEYS = ("source_lang", "target_lang")
GLOSSARY_ENTRY_KEYS = ("source_term", "target_term")
GLOSSARY_TABLE_KEYS = ("direction", "entries")


class GlossaryInvalid(Exception):
    """Bảng thuật ngữ vi phạm giới hạn nghiệp vụ (độ dài, trùng, số mục); message là lý do ngắn."""


@dataclass(frozen=True)
class ManageGlossaryConfig:
    # Giá trị ranh giới (environment_config).
    glossary_file: str
    # Giá trị nội bộ (configs.toml).
    max_term_chars: int
    max_entries: int
    language_code_pattern: str

    @classmethod
    def from_values(cls, glossary_file: str, internal: dict) -> "ManageGlossaryConfig":
        return cls(glossary_file=glossary_file, **internal)


@dataclass(frozen=True)
class Direction:
    source_lang: str
    target_lang: str

    def as_dict(self) -> dict:
        return {"source_lang": self.source_lang, "target_lang": self.target_lang}


@dataclass(frozen=True)
class GlossaryEntry:
    source_term: str
    target_term: str

    def as_dict(self) -> dict:
        return {"source_term": self.source_term, "target_term": self.target_term}


@dataclass(frozen=True)
class GlossaryTable:
    direction: Direction
    entries: tuple

    def as_dict(self) -> dict:
        return {"direction": self.direction.as_dict(), "entries": [e.as_dict() for e in self.entries]}


def table_from_dict(value) -> GlossaryTable | None:
    """Dựng bảng từ dữ liệu đã đọc; None nếu sai hình dạng (kiểu dữ liệu, khóa thừa/thiếu)."""
    if not isinstance(value, dict) or set(value) != set(GLOSSARY_TABLE_KEYS):
        return None
    direction, entries = value["direction"], value["entries"]
    if not isinstance(direction, dict) or set(direction) != set(DIRECTION_KEYS):
        return None
    if not all(isinstance(direction[k], str) for k in DIRECTION_KEYS):
        return None
    if not isinstance(entries, list):
        return None
    parsed = []
    for item in entries:
        if not isinstance(item, dict) or set(item) != set(GLOSSARY_ENTRY_KEYS):
            return None
        if not all(isinstance(item[k], str) for k in GLOSSARY_ENTRY_KEYS):
            return None
        parsed.append(GlossaryEntry(item["source_term"], item["target_term"]))
    return GlossaryTable(Direction(direction["source_lang"], direction["target_lang"]), tuple(parsed))


def normalize_table(table: GlossaryTable, config: ManageGlossaryConfig) -> GlossaryTable:
    """G3: bỏ khoảng trắng hai đầu rồi kiểm giới hạn. Ném GlossaryInvalid nếu vi phạm."""
    if len(table.entries) > config.max_entries:
        raise GlossaryInvalid(f"more than {config.max_entries} entries")
    seen = set()
    cleaned = []
    for entry in table.entries:
        source, target = entry.source_term.strip(), entry.target_term.strip()
        if not source or not target:
            raise GlossaryInvalid("source_term and target_term must not be empty")
        if len(source) > config.max_term_chars or len(target) > config.max_term_chars:
            raise GlossaryInvalid(f"a term is longer than {config.max_term_chars} characters")
        key = source.casefold()
        if key in seen:
            raise GlossaryInvalid("duplicate source_term")
        seen.add(key)
        cleaned.append(GlossaryEntry(source, target))
    return GlossaryTable(table.direction, tuple(cleaned))
