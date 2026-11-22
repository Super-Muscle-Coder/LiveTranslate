"""Dụng cụ chung cho test manage_settings: cấu hình test, bộ định tuyến trên thư mục tạm."""
from __future__ import annotations

import copy
import tomllib
from pathlib import Path

from workflows.manage_settings.adapters import read_workflow_configs
from workflows.manage_settings.entities import ManageSettingsConfig
from workflows.manage_settings.routers import ManageSettingsRouter

# Dải cỡ chữ lấy từ shared_values (nguồn duy nhất), như Main.
with open(Path(__file__).resolve().parents[2] / "configs" / "shared_values.toml", "rb") as _f:
    FONT_SCALE_RANGE = tomllib.load(_f)["subtitle_font_scale_range"]

# Ngôn ngữ trong test chỉ là dữ liệu mẫu; workflow không biết ngôn ngữ nào.
VALID = {
    "ui_language": "vi",
    "direction": {"source_lang": "vi", "target_lang": "en"},
    "session_mode": "conversation",
    "conversation_languages": ["vi", "en"],
    "read_language": "en",
    "input_device_name": "Mic A",
    "input_host_api": "MME",
    "subtitle_font_scale": 1.5,
    "subtitle_theme": "dark",
    "ui_theme": "light",
    "show_source_line": False,
    "measurement_mode": True,
    "glossary_enabled": False,
}


def valid(**changes) -> dict:
    value = copy.deepcopy(VALID)
    value.update(changes)
    return value


def make_config(path: Path, system_locale: str | None = None, **overrides) -> ManageSettingsConfig:
    return ManageSettingsConfig.from_values(str(path), FONT_SCALE_RANGE, {**read_workflow_configs(), **overrides}, system_locale)


def make_router(tmp_path: Path, system_locale: str | None = None, **overrides) -> tuple[ManageSettingsRouter, Path]:
    path = tmp_path / "settings.json"
    return ManageSettingsRouter(make_config(path, system_locale, **overrides)), path
