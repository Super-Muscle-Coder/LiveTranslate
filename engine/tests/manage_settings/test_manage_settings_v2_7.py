"""E-028: ui_theme (hợp đồng 2.7.0): lưu/trả, tệp cũ, độc lập với subtitle_theme."""
from __future__ import annotations

import json

import pytest

from ms_support import VALID, make_router, valid

V2_KEYS = ("session_mode", "conversation_languages", "read_language")


def without(*keys: str) -> dict:
    return {k: v for k, v in valid().items() if k not in keys}


def test_file_with_valid_ui_theme_is_read_as_saved(tmp_path):
    router, path = make_router(tmp_path)
    path.write_text(json.dumps(valid(ui_theme="dark")), encoding="utf-8")
    assert router.get_settings()[1]["ui_theme"] == "dark"


def test_file_missing_ui_theme_gets_default_and_is_not_rewritten(tmp_path, capsys):
    router, path = make_router(tmp_path)
    path.write_text(json.dumps(without("ui_theme")), encoding="utf-8")
    before = path.read_bytes()
    code, body = router.get_settings()
    assert code == 200 and body["ui_theme"] == "system"
    assert body["input_device_name"] == VALID["input_device_name"]  # giá trị đã lưu giữ nguyên
    assert path.read_bytes() == before
    assert "wrong shape" not in capsys.readouterr().err


def test_ui_theme_is_not_derived_from_saved_subtitle_theme(tmp_path):
    router, path = make_router(tmp_path)
    path.write_text(json.dumps(without("ui_theme") | {"subtitle_theme": "dark"}), encoding="utf-8")
    body = router.get_settings()[1]
    assert body["subtitle_theme"] == "dark" and body["ui_theme"] == "system"


def test_1x_file_missing_all_four_keys_is_readable(tmp_path):
    router, path = make_router(tmp_path)
    path.write_text(json.dumps(without("ui_theme", *V2_KEYS)), encoding="utf-8")
    code, body = router.get_settings()
    assert code == 200 and body["ui_theme"] == "system" and body["session_mode"] == "one_way"
    assert body["subtitle_font_scale"] == VALID["subtitle_font_scale"]


def test_put_without_ui_theme_is_rejected(tmp_path):
    router, path = make_router(tmp_path)
    code, body = router.save_settings(without("ui_theme"))
    assert code == 400 and body["code"] == "ERR_VALIDATION" and not path.exists()


@pytest.mark.parametrize("bad", ["blue", None, 1, "", "Dark"])
def test_unknown_ui_theme_is_rejected(tmp_path, bad):
    router, path = make_router(tmp_path)
    assert router.save_settings(valid(ui_theme=bad))[0] == 400 and not path.exists()


def test_ui_theme_and_subtitle_theme_are_independent(tmp_path):
    router, _ = make_router(tmp_path)
    router.save_settings(valid(ui_theme="light", subtitle_theme="light"))
    router.save_settings(valid(ui_theme="dark", subtitle_theme="light"))
    body = router.get_settings()[1]
    assert (body["ui_theme"], body["subtitle_theme"]) == ("dark", "light")
    router.save_settings(valid(ui_theme="dark", subtitle_theme="system"))
    body = router.get_settings()[1]
    assert (body["ui_theme"], body["subtitle_theme"]) == ("dark", "system")


@pytest.mark.parametrize("theme", ["light", "dark", "system"])
def test_get_after_put_returns_ui_theme(tmp_path, theme):
    router, _ = make_router(tmp_path)
    assert router.save_settings(valid(ui_theme=theme))[0] == 200
    assert router.get_settings()[1]["ui_theme"] == theme
