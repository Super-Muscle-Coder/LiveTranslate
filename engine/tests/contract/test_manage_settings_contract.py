"""Đối chiếu manage_settings với hợp đồng hiện hành (test viết từ 1.1.0) (hình dạng, nhãn, khóa, địa chỉ). Không cần mô hình."""
from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path

from contract_types import load_api_contract, load_data_schema, object_fields, object_keys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "manage_settings"))
from ms_support import make_config, make_router, valid  # noqa: E402

from workflows.manage_settings import entities  # noqa: E402
from workflows.manage_settings.routers import ManageSettingsRouter  # noqa: E402

WORKFLOW_DIR = Path(__file__).resolve().parents[2] / "workflows" / "manage_settings"
IMPLICIT_LABELS = {401, 500}
ERROR_KEYS = {"code", "message", "details"}


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["manage_settings"]["endpoints"]


def test_entity_keys_match_contract_object_keys():
    assert list(entities.SETTINGS_KEYS) == object_keys("user_settings")
    assert list(entities.DIRECTION_KEYS) == object_keys("direction")


def test_theme_values_match_contract():
    theme = dict(object_fields(load_data_schema()["clause_a_common"]["types"]["user_settings"]))["subtitle_theme"]
    assert set(re.findall(r"'(\w+)'", theme)) == set(entities.THEMES)


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(ManageSettingsRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"get_settings", "save_settings", "get_settings_local"}
    assert {k: (e["form"], e["address"]) for k, e in endpoints.items()} == {
        "get_settings": ("http", "GET /settings"),
        "save_settings": ("http", "PUT /settings"),
        "get_settings_local": ("in_process", "get_user_settings"),
    }
    assert endpoints["get_settings_local"]["called_by"] == ["export_diagnostics", "translate_text"]  # translate_text: 1.2.0
    assert endpoints["get_settings"]["called_by"] == endpoints["save_settings"]["called_by"] == ["external"]


def test_declared_labels_and_error_codes():
    endpoints = _endpoints()
    assert {k: set(e["output"]) for k, e in endpoints.items()} == {
        "get_settings": {200}, "save_settings": {200, 400}, "get_settings_local": {200},
    }
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    from workflows.manage_settings import routers

    assert {routers.ERR_VALIDATION, routers.ERR_INTERNAL} <= codes
    assert endpoints["save_settings"]["output"][400]["code"] == routers.ERR_VALIDATION


def test_inputs_and_outputs_reference_the_contract_types():
    endpoints = _endpoints()
    assert endpoints["get_settings"]["input"] == "none" or endpoints["get_settings"]["input"] is None
    assert endpoints["save_settings"]["input"] == ["new_settings"]
    for endpoint in endpoints.values():
        assert endpoint["output"][200] == {"ref": "user_settings"}
    inputs = load_data_schema()["clause_b_engine"]["manage_settings"]["input_expected"]
    assert inputs["new_settings"]["type"] == "user_settings"
    assert inputs["settings_file"]["from"] == "environment_config"


def test_every_returned_label_is_declared_and_outputs_have_contract_shape(tmp_path):
    endpoints = _endpoints()
    router, _ = make_router(tmp_path)
    declared = {key: set(e["output"]) | IMPLICIT_LABELS for key, e in endpoints.items()}

    for key, call in (("get_settings", router.get_settings), ("get_settings_local", router.get_settings_local)):
        code, body = call()
        assert code in declared[key] and list(body) == object_keys("user_settings")
        assert list(body["direction"]) == object_keys("direction")
    code, body = router.save_settings(valid())
    assert code in declared["save_settings"] and list(body) == object_keys("user_settings")
    code, body = router.save_settings({})
    assert code == 400 and code in declared["save_settings"] and set(body) == ERROR_KEYS


def test_config_boundary_values_come_from_environment_config(tmp_path):
    config = make_config(tmp_path / "settings.json")
    assert config.settings_file == str(tmp_path / "settings.json")
    engine = __import__("tomllib").loads((WORKFLOW_DIR.parents[1] / "configs" / "engine.toml").read_text(encoding="utf-8"))
    assert engine["environment_config"]["paths"]["settings_file"] == "settings.json"


def test_workflow_imports_no_other_workflow_and_python_names_no_language_or_model():
    forbidden_imports = re.compile(r"workflows\.(?!manage_settings)\w+")
    forbidden_names = re.compile(r"\"vi\"|\"en\"|envit5|en: |vi: ")
    for path in WORKFLOW_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not forbidden_imports.search(text), path.name
        assert not forbidden_names.search(text), path.name
        assert not re.search(r"from \.\.", text), path.name


def test_user_settings_shape_returned_by_engine_matches_contract_2_7_0_keys(tmp_path):
    from ms_support import make_router

    router, _ = make_router(tmp_path)
    body = router.get_settings()[1]
    assert list(body) == object_keys("user_settings") and "ui_theme" in body and len(body) == 13
