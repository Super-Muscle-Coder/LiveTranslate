"""E-014b Việc 4: ba trường mới của user_settings (hợp đồng 2.0.0), tương thích tệp cũ, ui_language mặc định theo hệ điều hành."""
from __future__ import annotations

import json

import pytest

from ms_support import VALID, make_router, valid

OLD_KEYS = ("session_mode", "conversation_languages", "read_language")


def old_file_content() -> dict:
    return {k: v for k, v in valid().items() if k not in OLD_KEYS}


# ---------- tệp cài đặt cũ (thiếu ba trường mới) ----------

def test_an_old_settings_file_is_valid_gets_defaults_and_is_not_rewritten(tmp_path, capsys):
    router, path = make_router(tmp_path)
    path.write_text(json.dumps(old_file_content()), encoding="utf-8")
    before = path.read_bytes()
    code, body = router.get_settings()
    assert code == 200
    assert (body["session_mode"], body["conversation_languages"], body["read_language"]) == ("one_way", [], None)
    assert body["input_device_name"] == VALID["input_device_name"] and body["subtitle_font_scale"] == VALID["subtitle_font_scale"]
    assert path.read_bytes() == before  # không ghi đè cho tới khi người dùng lưu
    assert "wrong shape" not in capsys.readouterr().err  # không báo lỗi


def test_an_old_file_keeps_its_saved_values_not_the_defaults(tmp_path):
    router, path = make_router(tmp_path, system_locale="ru-RU")
    path.write_text(json.dumps(old_file_content()), encoding="utf-8")
    assert router.get_settings()[1]["ui_language"] == VALID["ui_language"]  # đã lưu -> thắng mặc định theo hệ điều hành


def test_a_file_with_an_unknown_key_is_still_rejected_and_falls_back_to_defaults(tmp_path):
    router, path = make_router(tmp_path)
    path.write_text(json.dumps({**old_file_content(), "extra": 1}), encoding="utf-8")
    assert router.get_settings()[1]["input_device_name"] is None  # mặc định


def test_put_requires_all_thirteen_keys_and_refuses_extra(tmp_path):
    router, _ = make_router(tmp_path)
    assert router.save_settings(old_file_content())[0] == 400
    assert router.save_settings({**valid(), "extra": 1})[0] == 400
    assert router.save_settings(valid())[0] == 200


@pytest.mark.parametrize("change", [
    {"session_mode": "meeting"}, {"session_mode": 1}, {"conversation_languages": "vi"}, {"conversation_languages": ["vietnamese"]},
    {"conversation_languages": [3]}, {"read_language": "english"}, {"read_language": 5},
])
def test_new_fields_are_validated(tmp_path, change):
    router, _ = make_router(tmp_path)
    assert router.save_settings(valid(**change))[0] == 400


def test_new_fields_round_trip_and_null_read_language_is_valid(tmp_path):
    router, _ = make_router(tmp_path)
    value = valid(session_mode="one_way", conversation_languages=[], read_language=None)
    assert router.save_settings(value) == (200, value)
    assert router.get_settings() == (200, value)


# ---------- ui_language mặc định theo hệ điều hành ----------

@pytest.mark.parametrize("locale_name, expected", [
    ("vi-VN", "vi"), ("vi", "vi"), ("VI_vn", "vi"), ("en-US", "en"), ("ru-RU", "en"), (None, "vi"), ("", "vi"), ("  ", "vi"),
])
def test_default_ui_language_follows_the_system_locale_when_there_is_no_file(tmp_path, locale_name, expected):
    router, path = make_router(tmp_path, system_locale=locale_name)
    assert router.get_settings()[1]["ui_language"] == expected
    assert not path.exists()


def test_a_saved_ui_language_always_wins_over_the_system_locale(tmp_path):
    """Phép cắn (h): mặc định theo hệ điều hành ghi đè giá trị đã lưu."""
    router, _ = make_router(tmp_path, system_locale="vi-VN")
    assert router.save_settings(valid(ui_language="en"))[0] == 200
    assert router.get_settings()[1]["ui_language"] == "en"
    again, _ = make_router(tmp_path, system_locale="vi-VN")
    assert again.get_settings()[1]["ui_language"] == "en"


def test_a_corrupt_file_uses_the_locale_based_default(tmp_path):
    router, path = make_router(tmp_path, system_locale="en-US")
    path.write_text("{not json", encoding="utf-8")
    assert router.get_settings()[1]["ui_language"] == "en"
