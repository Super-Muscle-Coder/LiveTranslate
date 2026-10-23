"""Dụng cụ chung cho test manage_glossary: cấu hình test, bộ định tuyến trên thư mục tạm."""
from __future__ import annotations

from pathlib import Path

from workflows.manage_glossary.adapters import read_workflow_configs
from workflows.manage_glossary.entities import ManageGlossaryConfig
from workflows.manage_glossary.routers import ManageGlossaryRouter

# Ngôn ngữ trong test chỉ là dữ liệu mẫu; workflow không biết ngôn ngữ nào.
DIR_A = {"source_lang": "vi", "target_lang": "en"}
DIR_B = {"source_lang": "en", "target_lang": "vi"}


def make_config(path: Path, **overrides) -> ManageGlossaryConfig:
    return ManageGlossaryConfig.from_values(str(path), {**read_workflow_configs(), **overrides})


def make_router(tmp_path: Path, **overrides) -> tuple[ManageGlossaryRouter, Path]:
    path = tmp_path / "glossary.json"
    return ManageGlossaryRouter(make_config(path, **overrides)), path


def table(direction: dict, *pairs: tuple[str, str]) -> dict:
    return {"direction": dict(direction), "entries": [{"source_term": s, "target_term": t} for s, t in pairs]}
