import tomllib
from pathlib import Path

from contract_types import load_api_contract, shared_values

ENGINE_DIR = Path(__file__).resolve().parents[2]


def _toml(relative: str) -> dict:
    with open(ENGINE_DIR / relative, "rb") as f:
        return tomllib.load(f)


def _result_labels(node) -> set[int]:
    labels: set[int] = set()
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "output" and isinstance(value, dict):
                labels.update(k for k in value if isinstance(k, int))
            labels |= _result_labels(value)
    elif isinstance(node, list):
        for item in node:
            labels |= _result_labels(item)
    return labels


def test_shared_values_toml_matches_contract_verbatim():
    expected = {name: entry["value"] for name, entry in shared_values().items()}
    assert _toml("configs/shared_values.toml") == expected


def test_every_result_label_has_exit_code():
    # 401 và 500 áp dụng ngầm cho mọi điểm giao tiếp (mandatory_rules), không khai báo từng điểm.
    labels = _result_labels(load_api_contract()) | {401, 500}
    assert labels == {200, 400, 401, 404, 409, 422, 424, 500, 502, 503}
    exit_codes = _toml("configs/engine.toml")["cli_exit_codes"]
    assert labels <= {int(k) for k in exit_codes}
    assert exit_codes["200"] == 0
    assert all(code != 0 for label, code in exit_codes.items() if label != "200")
    assert len(set(exit_codes.values())) == len(exit_codes)


def test_exit_code_table_is_the_agreed_one():
    assert _toml("configs/engine.toml")["cli_exit_codes"] == {
        "200": 0, "500": 1, "400": 2, "404": 3, "409": 4, "422": 5, "424": 6, "502": 7, "503": 8, "401": 9,
    }


def test_session_id_pattern_matches_contract_example():
    import re

    pattern = _toml("workflows/prepare_runtime/configs.toml")["session_id_pattern"]
    assert re.match(pattern, "s20261020T095300-a1b2")
    assert not re.match(pattern, "S20261020T095300-a1b2")


CONTRACT_VERSION = "2.6.0"


def test_contract_version_pin_is_2_6_0_in_both_contract_files_and_the_shared_values_copy():
    from contract_types import CONTRACTS_DIR

    for name, key in (("api_contract.yaml", "api_version"), ("data_schema.yaml", "schema_version")):
        text = (CONTRACTS_DIR / name).read_text(encoding="utf-8")
        line = next(l for l in text.splitlines() if l.startswith(key + ":"))
        assert line.split(":", 1)[1].strip() == CONTRACT_VERSION, (name, line)
    header = (ENGINE_DIR / "configs" / "shared_values.toml").read_text(encoding="utf-8").splitlines()[0]
    assert f"({CONTRACT_VERSION})" in header


def test_2_6_0_shared_values_are_in_the_copy():
    toml = _toml("configs/shared_values.toml")
    assert toml["pack_file_layouts"]["onnx_token_classifier"] == {"required_files": ["model.onnx", "tokenizer.json", "config.json"]}
    assert "pack_load_failed" in toml["log_event_names"]["pack"]
    assert toml["log_event_names"]["commit"] == ["partial_revised", "sentence_committed", "punct_applied"]
