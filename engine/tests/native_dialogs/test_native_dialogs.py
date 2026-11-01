"""E-010 Việc 2 và 8.1: ba lối vào js_bridge đúng tên/input/output hợp đồng, chỉ ba phương thức công khai, hủy ra null, target sai bị từ chối."""
from __future__ import annotations

import inspect
import tomllib
from pathlib import Path

import pytest

from contract_types import load_api_contract
from cross_cutting.native_dialogs.adapters import WebviewDialogBackend, first_path
from cross_cutting.native_dialogs.config import NativeDialogsConfig
from cross_cutting.native_dialogs.routers import NativeDialogsBridge
from cross_cutting.native_dialogs.services import NativeDialogsService, sanitize_name

ENGINE_TOML = Path(__file__).resolve().parents[2] / "configs" / "engine.toml"
CONTRACT_ENTRIES = load_api_contract()["clause_a_common"]["cross_cutting"]["native_dialogs"]["entries"]


def config() -> NativeDialogsConfig:
    return NativeDialogsConfig.from_values(tomllib.loads(ENGINE_TOML.read_text(encoding="utf-8"))["native_dialogs"])


class FakeBackend:
    def __init__(self, open_result=None, save_result=None, boom=None):
        self.open_result, self.save_result, self.boom = open_result, save_result, boom
        self.calls: list[tuple] = []

    def choose_open(self, label, pattern):
        self.calls.append(("open", label, pattern))
        if self.boom:
            raise self.boom
        return self.open_result

    def choose_save(self, name):
        self.calls.append(("save", name))
        if self.boom:
            raise self.boom
        return self.save_result

    def open_uri(self, uri):
        self.calls.append(("uri", uri))
        if self.boom:
            raise self.boom


ORIGIN = "http://127.0.0.1:50123"
OWN_URL = ORIGIN + "/#api=x&token=t"


def bridge(backend=None, url=OWN_URL, origin=ORIGIN) -> tuple[NativeDialogsBridge, FakeBackend]:
    backend = backend or FakeBackend()
    return NativeDialogsBridge(NativeDialogsService(config(), backend), lambda: url, lambda: origin), backend


def public_methods(obj) -> list[str]:
    return sorted(name for name in dir(obj) if not name.startswith("_"))


def test_exactly_the_three_contract_methods_are_public_and_nothing_else_is_exposed():
    b, _ = bridge()
    assert public_methods(b) == sorted(CONTRACT_ENTRIES)
    assert all(inspect.ismethod(getattr(b, name)) for name in public_methods(b))
    assert [vars(b)[k] for k in vars(b)] and all(key.startswith("_") for key in vars(b))  # pywebview đệ quy vào thuộc tính công khai


def test_parameter_names_match_the_contract_inputs():
    b, _ = bridge()
    assert list(inspect.signature(b.pick_pack_archive).parameters) == []
    assert list(inspect.signature(b.pick_save_path).parameters) == ["suggested_name"]
    assert list(inspect.signature(b.open_system_settings).parameters) == ["target"]
    assert CONTRACT_ENTRIES["open_system_settings"]["input"] == {"target": "'microphone_privacy'"}


def test_pick_pack_archive_returns_the_path_unchanged_including_non_ascii():
    path = "E:\\Dữ liệu\\gói mô hình.zip"
    b, backend = bridge(FakeBackend(open_result=path))
    assert b.pick_pack_archive() == {"path": path}
    assert backend.calls == [("open", "Gói ngôn ngữ", "*.zip")]


def test_cancelled_dialogs_return_null_path():
    b, _ = bridge(FakeBackend(open_result=None, save_result=None))
    assert b.pick_pack_archive() == {"path": None}
    assert b.pick_save_path("a.zip") == {"path": None}


def test_pick_save_path_sanitises_the_suggested_name():
    b, backend = bridge(FakeBackend(save_result="C:\\x\\d.zip"))
    assert b.pick_save_path("..\\..\\evil:name?.zip") == {"path": "C:\\x\\d.zip"}
    assert backend.calls == [("save", "evilname.zip")]


@pytest.mark.parametrize("raw,expected", [("", "diagnostics.zip"), ("////", "diagnostics.zip"), ("...", "diagnostics.zip"), ("báo cáo.zip", "báo cáo.zip")])
def test_sanitize_name_falls_back_and_keeps_unicode(raw, expected):
    assert sanitize_name(raw, config()) == expected


def test_sanitize_name_truncates():
    assert len(sanitize_name("a" * 500, config())) == config().max_save_name_chars


@pytest.mark.parametrize("bad", [None, 3, ["a"], {"a": 1}])
def test_pick_save_path_rejects_a_non_string(bad):
    b, backend = bridge()
    result = b.pick_save_path(bad)
    assert result["code"] == "ERR_VALIDATION" and list(result) == ["code", "message", "details"] and backend.calls == []


def test_open_system_settings_opens_only_the_microphone_page():
    b, backend = bridge()
    assert b.open_system_settings("microphone_privacy") is None
    assert backend.calls == [("uri", "ms-settings:privacy-microphone")]


@pytest.mark.parametrize("bad", ["location_privacy", "", None, 1, "ms-settings:privacy-camera", "microphone_privacy "])
def test_open_system_settings_rejects_any_other_target_and_opens_nothing(bad):
    b, backend = bridge()
    result = b.open_system_settings(bad)
    assert result["code"] == "ERR_VALIDATION" and backend.calls == []


def test_unexpected_error_becomes_err_internal_with_only_the_class_name():
    b, _ = bridge(FakeBackend(boom=OSError("C:\\secret\\path")))
    for result in (b.pick_pack_archive(), b.pick_save_path("a.zip"), b.open_system_settings("microphone_privacy")):
        assert result == {"code": "ERR_INTERNAL", "message": "OSError", "details": None}


def test_contract_declares_only_err_internal_for_the_entries():
    for entry in CONTRACT_ENTRIES.values():
        assert entry["output"][500] == {"code": "ERR_INTERNAL"}
        assert entry["form"] == "js_bridge" and entry["called_by"] == ["external"]


def test_config_rejects_missing_or_extra_keys():
    values = tomllib.loads(ENGINE_TOML.read_text(encoding="utf-8"))["native_dialogs"]
    with pytest.raises(ValueError):
        NativeDialogsConfig.from_values({k: v for k, v in values.items() if k != "default_save_name"})
    with pytest.raises(ValueError):
        NativeDialogsConfig.from_values({**values, "extra": 1})


def test_first_path_handles_pywebview_result_shapes():
    assert first_path(None) is None and first_path(()) is None and first_path("") is None
    assert first_path(("a.zip",)) == "a.zip" and first_path(["b", "c"]) == "b" and first_path("d.zip") == "d.zip"


def test_webview_backend_without_a_window_raises_so_the_router_reports_err_internal():
    b = NativeDialogsBridge(NativeDialogsService(config(), WebviewDialogBackend(lambda: None)), lambda: OWN_URL, lambda: ORIGIN)
    assert b.pick_pack_archive()["code"] == "ERR_INTERNAL"


FOREIGN_URLS = [
    "https://example.com/", "http://127.0.0.1:50124/", "http://localhost:50123/", "http://127.0.0.1:50123.evil.test/",
    "https://127.0.0.1:50123/", "http://user@evil.test:50123/", "", None, "about:blank", "file:///C:/x.html", "http://127.0.0.1/", "not a url",
]


def call_all(b):
    return [b.pick_pack_archive(), b.pick_save_path("a.zip"), b.open_system_settings("microphone_privacy")]


@pytest.mark.parametrize("url", FOREIGN_URLS)
def test_all_three_entries_refuse_a_window_outside_our_origin_and_touch_nothing(url):
    b, backend = bridge(FakeBackend(open_result="x", save_result="y"), url=url)
    for result in call_all(b):
        assert result["code"] == "ERR_VALIDATION" and result["details"] is None
    assert backend.calls == []


def test_same_origin_passes_whatever_the_path_or_fragment():
    for url in (ORIGIN + "/", ORIGIN + "/settings?x=1#token=t", ORIGIN):
        b, backend = bridge(FakeBackend(open_result="x", save_result="y"), url=url)
        assert call_all(b) == [{"path": "x"}, {"path": "y"}, None]
        assert len(backend.calls) == 3


def test_refuses_when_the_server_origin_is_not_known_yet():
    b, backend = bridge(origin=None)
    assert all(r["code"] == "ERR_VALIDATION" for r in call_all(b)) and backend.calls == []


def test_refuses_when_reading_the_window_url_fails():
    def boom():
        raise RuntimeError("no window")

    b = NativeDialogsBridge(NativeDialogsService(config(), FakeBackend()), boom, lambda: ORIGIN)
    assert all(r["code"] == "ERR_VALIDATION" for r in call_all(b))
