"""Đối chiếu export_diagnostics với hợp đồng hiện hành (test viết từ 1.1.0) (hình dạng, nhãn, khóa, địa chỉ). Không cần mô hình."""
from __future__ import annotations

import inspect
import sys
from pathlib import Path

from contract_types import load_api_contract, load_data_schema, object_keys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "export_diagnostics"))
from xd_support import Rig, line  # noqa: E402

from workflows.export_diagnostics import entities  # noqa: E402
from workflows.export_diagnostics.routers import ExportDiagnosticsRouter  # noqa: E402

IMPLICIT_LABELS = {401, 500}
ERROR_KEYS = {"code", "message", "details"}


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["export_diagnostics"]["endpoints"]


def test_entity_keys_match_contract_object_keys():
    assert list(entities.EXPORT_REQUEST_KEYS) == object_keys("export_request")
    assert list(entities.BUNDLE_REF_KEYS) == object_keys("bundle_ref")
    assert list(entities.DIAGNOSTIC_BUNDLE_KEYS) == object_keys("diagnostic_bundle")
    assert list(entities.DIAGNOSTIC_FILE_KEYS) == object_keys("diagnostic_file")
    assert list(entities.USER_SETTINGS_KEYS) == object_keys("user_settings")


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(ExportDiagnosticsRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"export_bundle", "download_bundle"}
    assert {k: (e["form"], e["address"], e["called_by"]) for k, e in endpoints.items()} == {
        "export_bundle": ("http", "POST /diagnostics/export", ["external"]),
        "download_bundle": ("http_download", "GET /diagnostics/download", ["external"]),
    }
    assert endpoints["export_bundle"]["input"] == ["export_request"] and endpoints["download_bundle"]["input"] == ["bundle_ref"]


def test_declared_labels_and_error_codes():
    endpoints = _endpoints()
    assert {k: set(e["output"]) for k, e in endpoints.items()} == {"export_bundle": {200, 400}, "download_bundle": {200, 400, 404}}
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    from workflows.export_diagnostics import routers

    assert {routers.ERR_VALIDATION, routers.ERR_NOT_FOUND, routers.ERR_INTERNAL} <= codes
    assert endpoints["export_bundle"]["output"][400]["code"] == routers.ERR_VALIDATION
    assert endpoints["download_bundle"]["output"][404]["code"] == routers.ERR_NOT_FOUND
    assert endpoints["export_bundle"]["output"][200] == {"ref": "diagnostic_bundle"}
    assert endpoints["download_bundle"]["output"][200] == {"ref": "diagnostic_file"}


def test_inputs_come_from_the_contract_and_the_only_settings_source_is_manage_settings():
    inputs = load_data_schema()["clause_b_engine"]["export_diagnostics"]["input_expected"]
    assert inputs["log_dir"]["from"] == inputs["exports_dir"]["from"] == "environment_config"
    assert inputs["user_settings"]["from"] == "manage_settings"
    assert set(inputs) == {"log_dir", "exports_dir", "logged_events", "user_settings", "export_request", "bundle_ref", "event_log"}  # event_log: 1.2.0
    assert inputs["event_log"]["from"] == "prepare_runtime"
    settings_endpoint = load_api_contract()["clause_b_engine"]["manage_settings"]["endpoints"]["get_settings_local"]
    assert settings_endpoint["called_by"] == ["export_diagnostics", "translate_text"]  # translate_text: 1.2.0


def test_every_returned_label_is_declared_and_outputs_have_contract_shape(tmp_path):
    endpoints = _endpoints()
    rig = Rig(tmp_path)
    rig.write_log("s20261025T100000-ab12.jsonl", [line()])
    declared = {key: set(e["output"]) | IMPLICIT_LABELS for key, e in endpoints.items()}

    label, bundle = rig.router.export_bundle({"target_path": None})
    assert label in declared["export_bundle"] and list(bundle) == object_keys("diagnostic_bundle")
    label, error = rig.router.export_bundle({"target_path": "x.zip"})
    assert label in declared["export_bundle"] and set(error) == ERROR_KEYS

    name = Path(bundle["zip_path"]).name
    label, file = rig.router.download_bundle({"file_name": name})
    assert label in declared["download_bundle"] and list(file) == object_keys("diagnostic_file") and isinstance(file["content"], bytes)
    for payload in ({"file_name": "../x"}, {"file_name": "diagnostics-20261025T100001-ffff.zip"}):
        label, error = rig.router.download_bundle(payload)
        assert label in declared["download_bundle"] and label != 200 and set(error) == ERROR_KEYS
