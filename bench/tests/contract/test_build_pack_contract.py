"""Đối chiếu bench với hợp đồng 1.1.0 (chỉ đọc hợp đồng): khóa kiểu, shared_values, nhãn của build_cli."""
from __future__ import annotations

import sys
import tomllib
from pathlib import Path

from contract_types import common_types, load_api_contract, object_keys, object_keys_of, shared_values

BENCH_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BENCH_DIR / "tests" / "build_pack"))

from bp_support import make_stack, vad_order  # noqa: E402
from workflows.build_pack import routers  # noqa: E402
from workflows.build_pack.entities import BuildPackConfig  # noqa: E402
from workflows.build_pack.services import MANIFEST_KEYS  # noqa: E402

ENDPOINT = load_api_contract()["clause_c_bench"]["build_pack"]["endpoints"]["build_cli"]


def error_body_type() -> str:
    def find(node):
        if isinstance(node, dict):
            if isinstance(node.get("error_body"), str):
                return node["error_body"]
            for value in node.values():
                found = find(value)
                if found:
                    return found
        return None

    return find(load_api_contract())


def toml(relative: str) -> dict:
    with open(BENCH_DIR / relative, "rb") as f:
        return tomllib.load(f)


def test_shared_values_toml_matches_contract_verbatim():
    expected = {name: entry["value"] for name, entry in shared_values().items()}
    assert toml("configs/shared_values.toml") == expected


def test_order_keys_are_the_contract_keys_in_order():
    assert list(routers.ORDER_KEYS) == object_keys("pack_build_order")
    assert len(routers.ORDER_KEYS) == 17


def test_archive_keys_are_the_contract_keys_in_order():
    assert list(routers.ARCHIVE_KEYS) == object_keys("pack_archive")
    assert len(routers.ARCHIVE_KEYS) == 5


def test_manifest_license_direction_keys_are_the_contract_keys():
    assert list(MANIFEST_KEYS) == object_keys("pack_manifest")
    assert list(routers.LICENSE_KEYS) == object_keys("pack_license")
    assert list(routers.DIRECTION_KEYS) == object_keys("direction")


def test_enum_values_in_configs_match_the_contract_types():
    config = toml("workflows/build_pack/configs.toml")
    types = common_types()
    for key, type_name in [("pack_kinds", "pack_kind"), ("commit_modes", "commit_mode"), ("tier_names", "tier_name")]:
        assert all(f"'{v}'" in types[type_name] for v in config[key]), key
        assert types[type_name].count("'") == 2 * len(config[key]), key
    spec = common_types()["pack_build_order"]
    for key in ("convert_from_values", "quantization_values"):
        assert all(f"'{v}'" in spec for v in config[key])


def test_engine_types_in_configs_are_the_contract_ones_and_have_layouts():
    config = toml("workflows/build_pack/configs.toml")
    declared = {t.strip().strip("'") for t in common_types()["engine_type"].split("|")}
    assert set(config["engine_types"]) <= declared
    assert set(config["engine_types"]) <= set(shared_values()["pack_file_layouts"]["value"])
    assert {t for types in config["kind_engine_types"].values() for t in types} <= declared


def test_role_and_plain_targets_are_exactly_the_required_files_of_each_layout():
    raw = toml("workflows/build_pack/configs.toml")
    layouts = shared_values()["pack_file_layouts"]["value"]
    config = BuildPackConfig.from_toml(raw, layouts)
    for engine_type, spec in config.engine_types.items():
        produced = {r.target for r in spec.role_files} | set(spec.plain_files)
        if spec.ct2 is not None:
            produced |= set(spec.ct2.model_files) | set(spec.ct2.sentencepiece_pair) | {spec.ct2.options_file}
        assert produced == set(layouts[engine_type]["required_files"]), engine_type


def test_contract_declares_one_cli_endpoint_with_the_assumed_labels():
    assert ENDPOINT["form"] == "cli" and ENDPOINT["address"] == "bench build-pack"
    assert ENDPOINT["input"] == ["pack_build_order"]
    assert ENDPOINT["output"] == {200: {"ref": "pack_archive"}, 400: {"code": "ERR_VALIDATION"},
                                  404: {"code": "ERR_NOT_FOUND"}}


def test_router_method_name_is_the_endpoint_key_and_is_the_only_public_method(tmp_path):
    _, router, _ = make_stack()
    assert callable(router.build_cli)
    public = {n for n in dir(router) if not n.startswith("_") and callable(getattr(router, n))}
    assert public == {"build_cli"}


def test_router_returns_only_labels_the_contract_declares_or_implies(tmp_path):
    _, router, _ = make_stack()
    declared = set(ENDPOINT["output"]) | {500}  # 500 áp dụng ngầm cho mọi điểm giao tiếp
    labels = {router.build_cli(vad_order(tmp_path))[0], router.build_cli({})[0],
              router.build_cli(vad_order(tmp_path, source_dir=str(tmp_path / "gone")))[0]}
    assert labels == {200, 400, 404}
    assert labels <= declared


def test_error_bodies_have_the_error_body_keys(tmp_path):
    _, router, _ = make_stack()
    _, body = router.build_cli({})
    assert list(body) == object_keys_of(error_body_type())
