"""Đọc .contracts/data_schema.yaml (chỉ đọc) và tách khóa cấp ngoài của kiểu `object { ... }`.

Các phiên sau dùng lại để đối chiếu Entities với hợp đồng:
    from contract_types import object_keys
    object_keys("log_event")  # -> danh sách khóa theo thứ tự của hợp đồng
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
CONTRACTS_DIR = REPO_ROOT / ".contracts"

_OPENERS = {"{": "}", "[": "]", "(": ")"}
_CLOSERS = set(_OPENERS.values())


@lru_cache(maxsize=None)
def load_yaml(name: str) -> dict:
    with open(CONTRACTS_DIR / name, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_data_schema() -> dict:
    return load_yaml("data_schema.yaml")


def load_api_contract() -> dict:
    return load_yaml("api_contract.yaml")


def common_types() -> dict[str, str]:
    return load_data_schema()["clause_a_common"]["types"]


def shared_values() -> dict:
    return load_data_schema()["clause_a_common"]["shared_values"]


def split_top_level(text: str, separator: str) -> list[str]:
    """Tách `text` tại `separator` ở độ sâu 0 (ngoài ngoặc nhọn, vuông, tròn và dấu nháy đơn)."""
    parts: list[str] = []
    stack: list[str] = []
    in_quote = False
    start = 0
    for i, ch in enumerate(text):
        if in_quote:
            if ch == "'":
                in_quote = False
        elif ch == "'":
            in_quote = True
        elif ch in _OPENERS:
            stack.append(_OPENERS[ch])
        elif ch in _CLOSERS:
            if not stack or stack.pop() != ch:
                raise ValueError(f"unbalanced bracket at {i} in {text!r}")
        elif ch == separator and not stack:
            parts.append(text[start:i])
            start = i + 1
    if in_quote or stack:
        raise ValueError(f"unbalanced text: {text!r}")
    parts.append(text[start:])
    return parts


def object_body(type_string: str) -> str:
    """Phần giữa cặp ngoặc nhọn ngoài cùng của chuỗi `object { ... }`."""
    text = type_string.strip()
    if not text.startswith("object"):
        raise ValueError(f"not an object type: {type_string!r}")
    text = text[len("object"):].strip()
    if not (text.startswith("{") and text.endswith("}")):
        raise ValueError(f"object type without braces: {type_string!r}")
    return text[1:-1]


def object_fields(type_string: str) -> list[tuple[str, str]]:
    """Danh sách (khóa, kiểu) cấp ngoài của một chuỗi `object { ... }`, theo thứ tự."""
    fields: list[tuple[str, str]] = []
    for part in split_top_level(object_body(type_string), ","):
        if not part.strip():
            continue
        key, colon, value = _split_key(part)
        if not colon:
            raise ValueError(f"field without type: {part!r}")
        fields.append((key, value))
    return fields


def _split_key(part: str) -> tuple[str, str, str]:
    pieces = split_top_level(part, ":")
    key = pieces[0].strip()
    if len(pieces) == 1:
        return key, "", ""
    return key, ":", ":".join(pieces[1:]).strip()


def object_keys_of(type_string: str) -> list[str]:
    return [key for key, _ in object_fields(type_string)]


def object_keys(type_name: str) -> list[str]:
    """Khóa cấp ngoài của một kiểu có tên trong clause_a_common.types."""
    return object_keys_of(common_types()[type_name])
