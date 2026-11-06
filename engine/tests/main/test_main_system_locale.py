"""E-014b Việc 4: Main đọc ngôn ngữ hiển thị của hệ điều hành và trao xuống manage_settings như một giá trị môi trường có tên."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ENGINE_DIR))
import main as engine_main  # noqa: E402


@pytest.mark.parametrize("name, expected", [("vi-VN", "vi-VN"), ("en-US", "en-US"), ("ru-RU", "ru-RU")])
def test_the_locale_name_is_passed_through(name, expected):
    assert engine_main.detect_system_locale(lambda: name) == expected


@pytest.mark.parametrize("reader", [lambda: None, lambda: "", lambda: "   ", lambda: 5, lambda: (_ for _ in ()).throw(OSError("no locale"))])
def test_unknown_or_failing_sources_give_none(reader):
    assert engine_main.detect_system_locale(reader) is None


def test_the_real_reader_never_raises():
    value = engine_main.detect_system_locale()
    assert value is None or isinstance(value, str)


def _failing_reader():
    raise OSError("no locale")


@pytest.mark.parametrize("reader, expected", [
    (lambda: "vi-VN", "vi"), (lambda: "en-US", "en"), (lambda: "vi", "vi"), (lambda: "fr-FR", "en"),
    (lambda: "", "vi"), (_failing_reader, "vi"),
])
def test_injected_os_ui_language_maps_to_the_default_ui_language(tmp_path, monkeypatch, reader, expected):
    """E-015 Việc 5: the injected reader path (no Windows needed) -> detect_system_locale -> settings default."""
    monkeypatch.setattr(engine_main, "_read_os_locale_name", reader)
    locale_name = engine_main.detect_system_locale()
    from tests.manage_settings.ms_support import make_router  # noqa: PLC0415
    router, _ = make_router(tmp_path, system_locale=locale_name)
    label, body = router.get_settings()
    assert label == 200 and body["ui_language"] == expected


@pytest.mark.skipif(sys.platform != "win32", reason="Windows API")
def test_windows_reader_returns_the_name_of_the_ui_language():
    import ctypes
    kernel32 = ctypes.windll.kernel32
    language_id = kernel32.GetUserDefaultUILanguage()
    buffer = ctypes.create_unicode_buffer(engine_main.LOCALE_NAME_MAX_LENGTH)
    kernel32.LCIDToLocaleName(language_id, buffer, engine_main.LOCALE_NAME_MAX_LENGTH, 0)
    assert language_id and buffer.value
    assert engine_main._read_os_locale_name() == buffer.value


@pytest.mark.parametrize("locale_name, expected", [("vi-VN", "vi"), ("en-US", "en"), ("ru-RU", "en"), (None, "vi")])
def test_main_wires_the_locale_into_the_settings_defaults(tmp_path, monkeypatch, locale_name, expected):
    monkeypatch.setattr(engine_main, "detect_system_locale", lambda reader=None: locale_name)
    config = engine_main.build_config(engine_main.read_toml(engine_main.ENGINE_TOML), str(tmp_path / "data"))
    Path(config.log_dir).mkdir(parents=True)
    event_log = engine_main.build_event_log(config)
    try:
        routers = engine_main.build_pipeline_routers(engine_main.EngineContext(config=config, event_log=event_log))
        label, body = routers["manage_settings"].get_settings()
        assert label == 200 and body["ui_language"] == expected
        assert not Path(config.settings_file).exists()
    finally:
        event_log.close()
