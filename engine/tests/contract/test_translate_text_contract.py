"""Đối chiếu translate_text với hợp đồng hiện hành (test viết từ 1.1.0) (hình dạng, nhãn, khóa, tên sự kiện, tên tệp). Không cần mô hình."""
from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path

from contract_types import (
    common_types,
    load_api_contract,
    load_data_schema,
    object_keys,
    shared_values,
)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "translate_text"))
from tt_support import (  # noqa: E402
    OTHER_SESSION_ID,
    SESSION_ID,
    VI_EN,
    Harness,
    hop,
    make_config,
)

from workflows.translate_text import entities  # noqa: E402
from workflows.translate_text.routers import TranslateTextRouter  # noqa: E402

WORKFLOW_DIR = Path(__file__).resolve().parents[2] / "workflows" / "translate_text"
IMPLICIT_LABELS = {401, 500}
ERROR_KEYS = {"code", "message", "details"}


def _endpoints() -> dict:
    return load_api_contract()["clause_b_engine"]["translate_text"]["endpoints"]


def test_entity_keys_match_contract_object_keys():
    assert list(entities.TRANSLATION_BEGIN_KEYS) == object_keys("translation_begin")
    assert list(entities.TRANSLATION_REQUEST_KEYS) == object_keys("translation_request")
    assert list(entities.TRANSLATION_END_KEYS) == object_keys("translation_end")
    assert list(entities.TRANSLATED_SEGMENT_KEYS) == object_keys("translated_segment")
    assert list(entities.ROUTE_HOP_KEYS) == object_keys("route_hop")
    assert list(entities.PACK_RUNTIME_INFO_KEYS) == object_keys("pack_runtime_info")
    assert list(entities.DIRECTION_KEYS) == object_keys("direction")
    assert list(entities.SESSION_TUNING_KEYS) == object_keys("session_tuning")
    assert list(entities.CT2_OPTIONS_KEYS) == object_keys("ct2_options")
    assert list(entities.GLOSSARY_TABLE_KEYS) == object_keys("glossary_table")
    assert list(entities.GLOSSARY_ENTRY_KEYS) == object_keys("glossary_entry")


def test_enum_values_match_contract():
    types = common_types()
    for name, values in (("pack_kind", entities.PACK_KINDS), ("engine_type", entities.ENGINE_TYPES),
                         ("commit_mode", entities.COMMIT_MODES)):
        assert set(re.findall(r"'(\w+)'", types[name])) == set(values)
    assert entities.KIND_MT in entities.PACK_KINDS and entities.ENGINE_CT2_SEQ2SEQ in entities.ENGINE_TYPES


def test_endpoint_keys_are_router_methods_and_addresses_match():
    endpoints = _endpoints()
    public = {n for n, _ in inspect.getmembers(TranslateTextRouter, inspect.isfunction) if not n.startswith("_")}
    assert set(endpoints) == public == {"begin_translation", "translate_sentence", "end_translation"}
    assert {k: e["address"] for k, e in endpoints.items()} == {
        "begin_translation": "begin_translation", "translate_sentence": "translate_sentence",
        "end_translation": "end_translation",
    }
    for endpoint in endpoints.values():
        assert endpoint["form"] == "in_process" and endpoint["called_by"] == ["translate_live"]
    assert {k: e["input"] for k, e in endpoints.items()} == {
        "begin_translation": ["translation_begin"], "translate_sentence": ["translation_request"],
        "end_translation": ["translation_end"],
    }


def test_declared_labels_and_error_codes():
    endpoints = _endpoints()
    assert {k: set(e["output"]) for k, e in endpoints.items()} == {
        "begin_translation": {200, 409, 422, 500}, "translate_sentence": {200, 409}, "end_translation": {200, 404},
    }
    codes = {e["code"] for e in load_api_contract()["clause_a_common"]["error_codes"]}
    from workflows.translate_text import routers

    assert {routers.ERR_CONFLICT, routers.ERR_NOT_FOUND, routers.ERR_PACK_INVALID, routers.ERR_INTERNAL} <= codes
    assert endpoints["begin_translation"]["output"][409]["code"] == routers.ERR_CONFLICT
    assert endpoints["begin_translation"]["output"][422]["code"] == routers.ERR_PACK_INVALID
    assert endpoints["begin_translation"]["output"][500]["code"] == routers.ERR_INTERNAL
    assert endpoints["translate_sentence"]["output"][409]["code"] == routers.ERR_CONFLICT
    assert endpoints["end_translation"]["output"][404]["code"] == routers.ERR_NOT_FOUND
    assert endpoints["translate_sentence"]["output"][200] == {"ref": "list[translated_segment]"}


def test_translate_live_has_no_endpoint_the_workflow_would_have_to_call():
    # translate_text là bên được gọi; glossary_lookup là lối vào của manage_glossary do Main trao.
    glossary = load_api_contract()["clause_b_engine"]["manage_glossary"]["endpoints"]["get_glossary_local"]
    assert glossary["called_by"] == ["translate_text"] and glossary["input"] == ["glossary_query"]
    assert common_types()["glossary_query"] if "glossary_query" in common_types() else True


def test_config_boundary_values_equal_contract_shared_values():
    config = make_config()
    assert config.pack_file_layouts == shared_values()["pack_file_layouts"]["value"]
    assert config.pack_file_layouts["ct2_seq2seq"]["required_files"] == [
        "model.bin", "config.json", "source.spm", "target.spm", "ct2_options.json"]


def test_session_id_pattern_accepts_contract_example_and_rejects_variants():
    prose = load_data_schema()["clause_a_common"]["formats"]["id"]
    example = re.search(r"ví dụ (s\d{8}T\d{6}-[0-9a-f]{4})", prose).group(1)
    pattern = re.compile(make_config().session_id_pattern)
    assert pattern.fullmatch(example) and pattern.fullmatch(SESSION_ID) and pattern.fullmatch(OTHER_SESSION_ID)
    for bad in ("", "s20261020T095300-A1B2", "s20261020T095300-a1b", "s20261020T095300-a1b2x"):
        assert not pattern.fullmatch(bad)


def test_every_returned_label_is_declared_and_outputs_have_contract_shape(tmp_path):
    endpoints = _endpoints()
    h = Harness(tmp_path)
    declared = {key: set(e["output"]) | IMPLICIT_LABELS for key, e in endpoints.items()}
    code, body = h.say("a")
    assert code == 409 and code in declared["translate_sentence"] and set(body) == ERROR_KEYS
    code, body = h.end()
    assert code == 404 and code in declared["end_translation"] and set(body) == ERROR_KEYS
    code, body = h.begin([hop(VI_EN, h.pack(kind="asr"))])
    assert code == 422 and code in declared["begin_translation"] and set(body) == ERROR_KEYS
    h500 = Harness(tmp_path / "e500")
    h500.router._service._model_factory = lambda *a: (_ for _ in ()).throw(RuntimeError("boom"))
    code, body = h500.begin([hop(VI_EN, h500.pack("ok"))])
    assert code == 500 and code in declared["begin_translation"] and set(body) == ERROR_KEYS
    assert h.begin([hop(VI_EN, h.pack("ok"))]) == (200, None)
    code, body = h.begin([hop(VI_EN, h.pack("ok"))], session_id=OTHER_SESSION_ID)
    assert code == 409 and code in declared["begin_translation"] and set(body) == ERROR_KEYS
    code, body = h.say("xin chào")
    assert code == 200 and list(body) == object_keys("translated_segment")  # say() bóc phần tử duy nhất của list[translated_segment]
    code, items = h.say_all("xin chào")
    assert code == 200 and isinstance(items, list) and len(items) == 1
    assert h.end() == (200, None)


def test_log_events_used_are_declared_with_their_stage(tmp_path):
    names = shared_values()["log_event_names"]["value"]
    assert {"translate_done", "placeholder_broken"} <= set(names["mt"]) and "pack_loaded" in names["pack"]
    h = Harness(tmp_path)
    h.begin([hop(VI_EN, h.pack("ok"))])
    h.say("xin chào")
    seen = {(e["stage"], e["event"]) for e in h.log.events}
    assert seen == {("pack", "pack_loaded"), ("mt", "translate_done")}
    for stage, event in seen:
        assert event in names[stage]
    assert all(e["session_id"] == SESSION_ID for e in h.log.events)


def test_workflow_imports_no_other_workflow_and_names_no_language_or_model():
    forbidden_imports = re.compile(
        r"workflows\.(manage_glossary|manage_packs|recognize_speech|capture_audio|prepare_runtime|inspect_audio_input)")
    forbidden_names = re.compile(r"\"vi\"|\"en\"|envit5|en: |vi: ")
    for path in WORKFLOW_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not forbidden_imports.search(text), path.name
        assert not forbidden_names.search(text), path.name
    assert not re.search(r"from \.\.", "".join(p.read_text(encoding="utf-8") for p in WORKFLOW_DIR.glob("*.py")))
    assert not forbidden_names.search((WORKFLOW_DIR / "configs.toml").read_text(encoding="utf-8"))


def test_file_names_come_from_the_layout_not_from_code():
    # Chỉ xét mã; khối checkpoint (dòng comment) được phép nhắc tên tệp để giải thích.
    code_lines = (line for p in WORKFLOW_DIR.glob("*.py") for line in p.read_text(encoding="utf-8").splitlines()
                  if not line.lstrip().startswith("#"))
    text = "\n".join(code_lines)
    for name in ("model.bin", "config.json", "source.spm", "target.spm", "ct2_options.json"):
        assert name not in text, name
