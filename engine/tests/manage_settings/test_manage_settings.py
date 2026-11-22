from __future__ import annotations

import json
import threading

import pytest

from ms_support import VALID, make_router, valid
from workflows.manage_settings import adapters


def test_defaults_when_no_file(tmp_path):
    router, path = make_router(tmp_path)
    code, body = router.get_settings()
    assert code == 200
    assert body == {
        "ui_language": "vi", "direction": {"source_lang": "vi", "target_lang": "en"},
        "session_mode": "one_way", "conversation_languages": [], "read_language": None,
        "input_device_name": None, "input_host_api": None, "subtitle_font_scale": 1.0,
        "subtitle_theme": "system", "ui_theme": "system", "show_source_line": True, "measurement_mode": False, "glossary_enabled": True,
    }
    assert not path.exists()  # đọc không bao giờ ghi


def test_save_then_get_round_trip_and_survives_new_router(tmp_path):
    router, path = make_router(tmp_path)
    code, body = router.save_settings(valid())
    assert code == 200 and body == VALID
    assert router.get_settings() == (200, VALID)
    again, _ = make_router(tmp_path)
    assert again.get_settings() == (200, VALID)
    assert json.loads(path.read_text(encoding="utf-8")) == VALID
    assert router.get_settings_local() == (200, VALID)


def test_integer_font_scale_is_accepted_and_stored_as_float(tmp_path):
    router, _ = make_router(tmp_path)
    code, body = router.save_settings(valid(subtitle_font_scale=2))
    assert code == 200 and body["subtitle_font_scale"] == 2.0 and isinstance(body["subtitle_font_scale"], float)


def test_save_replaces_whole_previous_value(tmp_path):
    router, _ = make_router(tmp_path)
    router.save_settings(valid())
    router.save_settings(valid(subtitle_theme="light", input_device_name=None, input_host_api=None))
    code, body = router.get_settings()
    assert body["subtitle_theme"] == "light" and body["input_device_name"] is None


def test_corrupt_file_gives_defaults_and_stays_untouched_until_save(tmp_path, capsys):
    router, path = make_router(tmp_path)
    path.write_bytes(b"{not json")
    for _ in range(3):
        code, body = router.get_settings()
        assert code == 200 and body["subtitle_theme"] == "system"
    assert path.read_bytes() == b"{not json"
    assert capsys.readouterr().err.count("unreadable") == 1  # cảnh báo đúng một lần
    assert router.save_settings(valid())[0] == 200
    assert json.loads(path.read_text(encoding="utf-8")) == VALID


@pytest.mark.parametrize("content", ['[]', '{"ui_language": "vi"}', json.dumps({**VALID, "extra": 1}),
                                     json.dumps({**VALID, "subtitle_font_scale": True}), "null"])
def test_wrong_shape_file_gives_defaults_and_is_not_overwritten(tmp_path, content):
    router, path = make_router(tmp_path)
    path.write_text(content, encoding="utf-8")
    assert router.get_settings()[1]["subtitle_theme"] == "system"
    assert path.read_text(encoding="utf-8") == content


def test_invalid_utf8_file_is_treated_as_corrupt(tmp_path):
    router, path = make_router(tmp_path)
    path.write_bytes(b"\xff\xfe\x00bad")
    assert router.get_settings()[0] == 200
    assert path.read_bytes() == b"\xff\xfe\x00bad"


def test_orphan_temp_file_is_ignored(tmp_path):
    router, path = make_router(tmp_path)
    router.save_settings(valid())
    (tmp_path / "settings.json.orphan.tmp").write_text("{garbage", encoding="utf-8")
    assert router.get_settings() == (200, VALID)


def test_write_is_atomic_when_replace_fails(tmp_path, monkeypatch):
    router, path = make_router(tmp_path)
    router.save_settings(valid())
    before = path.read_bytes()

    def boom(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(adapters.os, "replace", boom)
    code, body = router.save_settings(valid(subtitle_theme="light"))
    assert code == 500 and body["code"] == "ERR_INTERNAL" and body["details"] == "OSError"
    assert path.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == ["settings.json"]


def test_write_is_atomic_when_dumping_fails_midway(tmp_path, monkeypatch):
    router, path = make_router(tmp_path)
    router.save_settings(valid())
    before = path.read_bytes()

    def half_dump(_data, handle, **_kw):
        handle.write('{"ui_lang')
        raise OSError("io error")

    monkeypatch.setattr(adapters.json, "dump", half_dump)
    assert router.save_settings(valid(subtitle_theme="light"))[0] == 500
    assert path.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == ["settings.json"]


def test_unwritable_location_is_500_not_exception(tmp_path):
    blocker = tmp_path / "blocker"
    blocker.write_text("file, not a directory")
    from workflows.manage_settings.routers import ManageSettingsRouter
    from ms_support import make_config

    router = ManageSettingsRouter(make_config(blocker / "settings.json"))
    assert router.save_settings(valid())[0] == 500


@pytest.mark.parametrize("payload", [
    None, [], "x", {}, {k: v for k, v in VALID.items() if k != "ui_language"},
    {**VALID, "extra": 1},
])
def test_whole_object_shape_is_rejected(tmp_path, payload):
    router, path = make_router(tmp_path)
    code, body = router.save_settings(payload)
    assert code == 400 and body["code"] == "ERR_VALIDATION" and set(body) == {"code", "message", "details"}
    assert not path.exists()


@pytest.mark.parametrize("change", [
    {"direction": {"source_lang": "vi"}},
    {"direction": {"source_lang": "vi", "target_lang": "en", "x": 1}},
    {"direction": "vi-en"},
    {"ui_language": "VI"}, {"ui_language": "vie"}, {"ui_language": ""}, {"ui_language": 5},
    {"direction": {"source_lang": "v1", "target_lang": "en"}},
    {"direction": {"source_lang": "vi", "target_lang": None}},
    {"subtitle_font_scale": True}, {"subtitle_font_scale": "1"}, {"subtitle_font_scale": None},
    {"subtitle_font_scale": float("nan")}, {"subtitle_font_scale": float("inf")},
    {"subtitle_font_scale": -1.0}, {"subtitle_font_scale": 0.49}, {"subtitle_font_scale": 3.01},
    {"subtitle_theme": "blue"}, {"subtitle_theme": None}, {"subtitle_theme": 1},
    {"show_source_line": 1}, {"show_source_line": "true"}, {"show_source_line": None},
    {"measurement_mode": 0}, {"glossary_enabled": 1},
    {"input_device_name": None},  # lệch cặp
    {"input_host_api": None},
    {"input_device_name": "", "input_host_api": "MME"}, {"input_device_name": 5},
    {"input_device_name": "x" * 257}, {"input_host_api": "y" * 257},
])
def test_each_constraint_is_rejected_with_400(tmp_path, change):
    router, path = make_router(tmp_path)
    code, body = router.save_settings(valid(**change))
    assert code == 400 and body["code"] == "ERR_VALIDATION"
    assert not path.exists()


def test_boundary_values_accepted(tmp_path):
    router, _ = make_router(tmp_path)
    for scale in (0.5, 3.0):
        assert router.save_settings(valid(subtitle_font_scale=scale))[0] == 200
    assert router.save_settings(valid(input_device_name="x" * 256, input_host_api="y" * 256))[0] == 200
    for theme in ("light", "dark", "system"):
        assert router.save_settings(valid(subtitle_theme=theme))[0] == 200


def test_language_with_no_pack_is_still_accepted(tmp_path):
    router, _ = make_router(tmp_path)
    assert router.save_settings(valid(ui_language="zz", direction={"source_lang": "qq", "target_lang": "zz"}))[0] == 200


def test_concurrent_saves_never_corrupt_the_file(tmp_path):
    router, path = make_router(tmp_path)
    errors = []

    def worker(n):
        for i in range(20):
            code, _ = router.save_settings(valid(subtitle_font_scale=0.5 + (n + i) % 5 * 0.5))
            if code != 200:
                errors.append(code)
            code, body = router.get_settings()
            if code != 200 or body["subtitle_theme"] != "dark":
                errors.append(("read", code))

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    json.loads(path.read_text(encoding="utf-8"))
    assert sorted(p.name for p in tmp_path.iterdir()) == ["settings.json"]


def test_vietnamese_device_name_round_trips_as_utf8(tmp_path):
    router, path = make_router(tmp_path)
    router.save_settings(valid(input_device_name="Micrô (Realtek)", input_host_api="Windows WASAPI"))
    assert "Micrô" in path.read_text(encoding="utf-8")
    assert router.get_settings()[1]["input_device_name"] == "Micrô (Realtek)"


def test_font_scale_range_comes_from_shared_values_only(tmp_path):
    """A2: không có hai nguồn. configs.toml không có dải; đổi dải ở shared_values thì đổi giới hạn."""
    from workflows.manage_settings.adapters import read_workflow_configs

    assert "font_scale_min" not in read_workflow_configs() and "font_scale_max" not in read_workflow_configs()
    from workflows.manage_settings.entities import ManageSettingsConfig
    from workflows.manage_settings.routers import ManageSettingsRouter

    narrow = ManageSettingsConfig.from_values(str(tmp_path / "s.json"), {"min": 1.0, "max": 2.0}, read_workflow_configs())
    router = ManageSettingsRouter(narrow)
    assert router.save_settings(valid(subtitle_font_scale=2.0))[0] == 200
    assert router.save_settings(valid(subtitle_font_scale=0.9))[0] == 400
    assert router.save_settings(valid(subtitle_font_scale=2.1))[0] == 400


@pytest.mark.parametrize("scale,label", [(0.5, 200), (3.0, 200), (0.49, 400), (3.01, 400)])
def test_font_scale_range_edges_from_contract_values(tmp_path, scale, label):
    router, _ = make_router(tmp_path)
    assert router.save_settings(valid(subtitle_font_scale=scale))[0] == label
