"""Đối chiếu workflow manage_packs với hợp đồng hiện hành (test viết từ 1.0.0) (chỉ đọc hợp đồng)."""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pytest

from contract_types import load_api_contract, object_keys, object_keys_of

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "manage_packs"))

from mp_support import make_pack, make_stack  # noqa: E402

ENDPOINTS = load_api_contract()["clause_b_engine"]["manage_packs"]["endpoints"]
RETURNED_TYPES = ["installed_pack", "pack_import_result", "pack_check_report", "license_entry", "pack_route",
                  "pack_runtime_info", "route_hop"]


def declared_labels(key: str) -> set[int]:
    return set(ENDPOINTS[key]["output"])


@pytest.fixture
def world(tmp_path):
    packs_dir = tmp_path / "packs"
    _, router, _ = make_stack(packs_dir)
    zips = [
        make_pack(tmp_path, "vad-one", "1.0.0", "vad"),
        make_pack(tmp_path, "asr-aa", "1.0.0", "asr", languages=("aa",), commit_mode="streaming"),
        make_pack(tmp_path, "mt-a", "1.0.0", "mt", directions=[("aa", "bb")], glossary=True),
    ]
    for pack in zips:
        assert router.import_pack_http({"archive_path": str(pack.path)})[0] == 200
    return router, zips[0], tmp_path


def test_every_contract_endpoint_has_a_router_method(world):
    router = world[0]
    for key in ENDPOINTS:
        assert callable(getattr(router, key)), key


def test_router_has_no_endpoint_the_contract_does_not_declare(world):
    router = world[0]
    public = {n for n in dir(router) if not n.startswith("_") and callable(getattr(router, n))}
    assert public == set(ENDPOINTS)


def test_endpoint_forms_and_addresses_are_as_the_plan_assumes():
    assert ENDPOINTS["import_pack_cli"]["form"] == "cli"
    assert ENDPOINTS["import_pack_cli"]["address"] == "engine import-pack"
    assert ENDPOINTS["resolve_route"]["address"] == "resolve_pack_route"
    assert ENDPOINTS["import_pack_upload"]["form"] == "http_upload"


def test_returned_object_keys_match_the_contract(world):
    router, _, _ = world
    _, installed = router.list_installed_http()
    _, imported = router.import_pack_http({"archive_path": str(world[1].path)})
    _, reports = router.verify_installed()
    _, licenses = router.list_licenses()
    _, route = router.resolve_route({"source_lang": "aa", "target_lang": "bb"})
    _, support = router.get_language_support()
    assert list(support) == object_keys("language_support")
    assert list(support["reachable"][0]) == object_keys("direction")
    assert list(installed[0]) == object_keys("installed_pack")
    assert list(imported) == object_keys("pack_import_result")
    assert list(reports[0]) == object_keys("pack_check_report")
    assert list(licenses[0]) == object_keys("license_entry")
    assert list(route) == object_keys("pack_route")
    assert list(route["asr_pack"]) == object_keys("pack_runtime_info")
    assert list(route["mt_hops"][0]) == object_keys("route_hop")
    assert list(route["direction"]) == object_keys("direction")
    assert list(installed[0]["directions"][0] if installed[0]["directions"] else route["direction"]) == \
        object_keys("direction")


def test_error_body_matches_the_contract(world):
    router = world[0]
    _, body = router.import_pack_http({})
    assert list(body) == object_keys_of(load_api_contract()["clause_a_common"]["error_body"])


def test_labels_and_codes_of_every_scenario_are_declared(world):
    router, vad_zip, tmp_path = world
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"nope")
    empty = tmp_path / "empty.zip"
    zipfile.ZipFile(empty, "w").close()
    scenarios = {
        "list_installed_http": [router.list_installed_http()],
        "list_installed_local": [router.list_installed_local()],
        "get_language_support": [router.get_language_support()],
        "verify_installed": [router.verify_installed()],
        "list_licenses": [router.list_licenses()],
        "import_pack_http": [
            router.import_pack_http({"archive_path": str(vad_zip.path)}),
            router.import_pack_http({}),
            router.import_pack_http({"archive_path": str(tmp_path / "missing.zip")}),
            router.import_pack_http({"archive_path": str(bad)}),
        ],
        "import_pack_cli": [
            router.import_pack_cli({"archive_path": str(vad_zip.path)}),
            router.import_pack_cli({"archive_path": 3}),
            router.import_pack_cli({"archive_path": str(tmp_path / "missing.zip")}),
            router.import_pack_cli({"archive_path": str(empty)}),
        ],
        "import_pack_upload": [
            router.import_pack_upload({"file_name": "a.zip", "content": vad_zip.path.read_bytes()}),
            router.import_pack_upload({"file_name": "a.txt", "content": b"x"}),
            router.import_pack_upload({"file_name": "a.zip", "content": b"garbage"}),
        ],
        "resolve_route": [
            router.resolve_route({"source_lang": "aa", "target_lang": "bb"}),
            router.resolve_route({"source_lang": "cc", "target_lang": "bb"}),
        ],
        "remove_pack": [
            router.remove_pack({"pack_id": "vad-one"}),
            router.remove_pack({"pack_id": "../x"}),
            router.remove_pack({"pack_id": "never-installed"}),
        ],
    }
    assert set(scenarios) == set(ENDPOINTS)
    for key, results in scenarios.items():
        labels = declared_labels(key)
        for label, body in results:
            assert label in labels, (key, label, body)
            declared = ENDPOINTS[key]["output"][label]
            if "code" in declared:
                assert body["code"] == declared["code"], (key, label, body)
            elif declared.get("ref") == "none":
                assert body is None
    seen = {key: {label for label, _ in results} for key, results in scenarios.items()}
    assert seen["import_pack_http"] == {200, 400, 404, 422}
    assert seen["import_pack_cli"] == {200, 400, 404, 422}
    assert seen["remove_pack"] == {200, 400, 404}
    assert seen["resolve_route"] == {200, 404}
    assert 409 not in set().union(*seen.values())


def test_no_409_is_returned_by_remove_pack_in_this_session():
    assert 409 in declared_labels("remove_pack")  # hợp đồng khai báo; E-002 chưa có cơ chế "gói đang dùng"
