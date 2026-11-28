"""Đối chiếu manage_glossary với hợp đồng hiện hành (test viết từ 1.1.0) (hình dạng, nhãn, khóa, địa chỉ). Không cần mô hình."""
from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path

from contract_types import load_api_contract, load_data_schema, object_keys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "manage_glossary"))
from mg_support import DIR_A, make_config, make_router, table  # noqa: E402

from workflows.manage_glossary import entities  # noqa: E402
from workflows.manage_glossary.routers import ManageGlossaryRouter  # noqa: E402

WORKFLOW_DIR = Path(__file__).resolve().parents[2] / "workflows" / "manage_glossary"
IMPLICIT_LABELS = {401, 500}
ERROR_KEYS = {"code", "message", "details"}


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["manage_glossary"]["endpoints"]


def test_entity_keys_match_contract_object_keys():
    assert list(entities.DIRECTION_KEYS) == object_keys("direction")
    assert list(entities.GLOSSARY_ENTRY_KEYS) == object_keys("glossary_entry")
    assert list(entities.GLOSSARY_TABLE_KEYS) == object_keys("glossary_table")


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(ManageGlossaryRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"get_glossary_http", "save_glossary", "get_glossary_local"}
    assert {k: (e["form"], e["address"]) for k, e in endpoints.items()} == {
        "get_glossary_http": ("http", "GET /glossary"),
        "save_glossary": ("http", "PUT /glossary"),
        "get_glossary_local": ("in_process", "get_glossary_table"),
    }
    assert endpoints["get_glossary_local"]["called_by"] == ["translate_text"]
    assert endpoints["get_glossary_http"]["called_by"] == endpoints["save_glossary"]["called_by"] == ["external"]


def test_declared_labels_and_error_codes():
    endpoints = _endpoints()
    assert {k: set(e["output"]) for k, e in endpoints.items()} == {
        "get_glossary_http": {200, 400}, "save_glossary": {200, 400}, "get_glossary_local": {200},
    }
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    from workflows.manage_glossary import routers

    assert {routers.ERR_VALIDATION, routers.ERR_INTERNAL} <= codes
    assert endpoints["get_glossary_http"]["output"][400]["code"] == routers.ERR_VALIDATION
    assert endpoints["save_glossary"]["output"][400]["code"] == routers.ERR_VALIDATION


def test_inputs_and_outputs_reference_the_contract_types():
    endpoints = _endpoints()
    assert endpoints["get_glossary_http"]["input"] == ["glossary_query"] == endpoints["get_glossary_local"]["input"]
    assert endpoints["save_glossary"]["input"] == ["glossary_update"]
    for endpoint in endpoints.values():
        assert endpoint["output"][200] == {"ref": "glossary_table"}
    inputs = load_data_schema()["clause_b_engine"]["manage_glossary"]["input_expected"]
    assert inputs["glossary_query"]["type"] == "direction" and inputs["glossary_update"]["type"] == "glossary_table"
    assert inputs["glossary_file"]["from"] == "environment_config"


def test_every_returned_label_is_declared_and_outputs_have_contract_shape(tmp_path):
    endpoints = _endpoints()
    router, _ = make_router(tmp_path)
    declared = {key: set(e["output"]) | IMPLICIT_LABELS for key, e in endpoints.items()}

    code, body = router.save_glossary(table(DIR_A, ("a", "b")))
    assert code in declared["save_glossary"] and list(body) == object_keys("glossary_table")
    assert list(body["direction"]) == object_keys("direction")
    assert all(list(e) == object_keys("glossary_entry") for e in body["entries"])
    code, body = router.get_glossary_http(DIR_A)
    assert code in declared["get_glossary_http"] and list(body) == object_keys("glossary_table")
    code, body = router.get_glossary_local(DIR_A)
    assert code in declared["get_glossary_local"] and list(body) == object_keys("glossary_table")
    code, body = router.get_glossary_http({"source_lang": "x"})
    assert code == 400 and code in declared["get_glossary_http"] and set(body) == ERROR_KEYS
    code, body = router.save_glossary({})
    assert code == 400 and code in declared["save_glossary"] and set(body) == ERROR_KEYS


def test_config_boundary_values_come_from_environment_config(tmp_path):
    config = make_config(tmp_path / "glossary.json")
    assert config.glossary_file == str(tmp_path / "glossary.json")
    engine = __import__("tomllib").loads((WORKFLOW_DIR.parents[1] / "configs" / "engine.toml").read_text(encoding="utf-8"))
    assert engine["environment_config"]["paths"]["glossary_file"] == "glossary.json"


def test_language_code_pattern_accepts_two_lowercase_letters_only():
    pattern = re.compile(make_config(Path("x")).language_code_pattern)
    assert pattern.fullmatch("vi") and pattern.fullmatch("en")
    for bad in ("", "v", "vie", "VI", "v1", "vi "):
        assert not pattern.fullmatch(bad)


def test_workflow_imports_no_other_workflow_and_names_no_language_or_model():
    forbidden_imports = re.compile(
        r"workflows\.(translate_text|manage_packs|recognize_speech|capture_audio|prepare_runtime|inspect_audio_input)")
    forbidden_names = re.compile(r"\"vi\"|\"en\"|envit5|en: |vi: ")
    for path in WORKFLOW_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not forbidden_imports.search(text), path.name
        assert not forbidden_names.search(text), path.name
    assert not re.search(r"from \.\.", "".join(p.read_text(encoding="utf-8") for p in WORKFLOW_DIR.glob("*.py")))
    assert not forbidden_names.search((WORKFLOW_DIR / "configs.toml").read_text(encoding="utf-8"))
