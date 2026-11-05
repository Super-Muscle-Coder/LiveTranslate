"""Đối chiếu phần 1.2.0 của B-004 với .contracts (chỉ đọc): `bench run-ui`, web_replay_order, web_ready_info, các trường mới."""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

from contract_types import (
    CONTRACTS_DIR,
    common_types,
    load_api_contract,
    object_fields,
    object_keys,
    shared_values,
)

from workflows.run_replay import entities as run_entities
from workflows.run_replay import routers as run_routers
from workflows.score_run import entities as score_entities

BENCH_DIR = Path(__file__).resolve().parents[2]
ENGINE_UI_WAIT_RANGE_MS = (1_000, 600_000)      # miền engine nhận (plan E-009b R2/R5; hợp đồng không ghi miền)
ENGINE_UI_LINGER_RANGE_MS = (0, 60_000)


def toml(relative: str) -> dict:
    with open(BENCH_DIR / relative, "rb") as handle:
        return tomllib.load(handle)


def endpoint() -> dict:
    return load_api_contract()["clause_c_bench"]["run_replay"]["endpoints"]["run_ui_cli"]


def test_the_web_order_and_ready_info_keys_equal_the_contract():
    assert list(run_entities.WEB_REPLAY_ORDER_KEYS) == object_keys("web_replay_order")
    assert list(run_entities.WEB_READY_INFO_KEYS) == object_keys("web_ready_info")


def test_the_web_order_session_is_a_file_session_request():
    fields = dict(object_fields(common_types()["web_replay_order"]))
    assert fields["session"] == "file_session_request"
    assert fields["ui_wait_ms"] == fields["ui_linger_ms"] == "integer"


def test_run_ui_cli_is_the_bench_run_ui_command_with_the_replay_order_input():
    spec = endpoint()
    assert spec["form"] == "cli" and spec["address"] == "bench run-ui"
    assert spec["input"] == ["replay_order"] and spec["called_by"] == ["external"]
    assert spec["output"][200] == {"ref": "list[run_manifest]"}


def test_run_ui_cli_labels_and_codes_equal_the_contract():
    outputs = {int(label): value for label, value in endpoint()["output"].items()}
    assert set(outputs) == {200, 400, 404, 422, 502}
    for label in (400, 404, 422, 502):
        assert run_routers.LABELS_BY_CODE[outputs[label]["code"]] == label


def test_the_new_manifest_and_score_fields_exist_in_the_contract():
    assert run_entities.RUN_MANIFEST_KEYS[-2:] == ("ui_client_id", "ui_browser")
    assert dict(object_fields(common_types()["run_manifest"]))["ui_client_id"] == "string|null"
    assert dict(object_fields(common_types()["run_manifest"]))["ui_browser"] == "string|null"
    assert score_entities.RUN_SCORE_KEYS[-1] == "unassigned_segments"
    assert score_entities.LATENCY_KEYS[-1] == "finalize_decode_ms"
    assert dict(object_fields(common_types()["latency_stats"]))["finalize_decode_ms"] == "percentile_pair"


def test_err_engine_failed_covers_the_browser_and_ui_detail_prefixes():
    codes = {c["code"]: c["meaning"] for c in load_api_contract()["clause_a_common"]["error_codes"]}
    web = toml("workflows/run_replay/configs.toml")["web"]
    assert web["prefix_browser"].rstrip(":") in codes["ERR_ENGINE_FAILED"] and web["prefix_ui"].rstrip(":") in codes["ERR_ENGINE_FAILED"]
    assert codes["ERR_NOT_READY"] and web["code_not_ready"] == "ERR_NOT_READY"


def test_the_view_fragment_is_the_contract_rule():
    text = (CONTRACTS_DIR / "data_schema.yaml").read_text(encoding="utf-8")
    web = toml("workflows/run_replay/configs.toml")["web"]
    assert web["view_fragment"] == "&view=subtitles_only" and "view=subtitles_only" in text


def test_the_ready_file_shape_and_address_prefix_follow_the_contract():
    web = toml("workflows/run_replay/configs.toml")["web"]
    assert web["ready_url_prefix"] == "http://127.0.0.1:"
    rules = " ".join(shared_values_text())
    assert "ghi nguyên tử" in rules and "xóa ngay sau khi đọc" in rules


def shared_values_text() -> list[str]:
    from contract_types import load_data_schema

    return load_data_schema()["clause_a_common"]["mandatory_rules"]


def test_the_configured_waits_are_inside_the_engine_domain():
    web = toml("workflows/run_replay/configs.toml")["web"]
    assert ENGINE_UI_WAIT_RANGE_MS[0] <= web["ui_wait_ms"] <= ENGINE_UI_WAIT_RANGE_MS[1]
    assert ENGINE_UI_LINGER_RANGE_MS[0] <= web["ui_linger_ms"] <= ENGINE_UI_LINGER_RANGE_MS[1]


def test_the_log_fields_and_events_read_for_the_ui_latency_exist():
    keys = object_keys("log_event")
    for name in ("wall_ms", "session_id", "peer_wall_ms", "clock_offset_ms", "client_id", "count", "value_ms", "detail"):
        assert name in keys
    flat = {event for events in shared_values()["log_event_names"]["value"].values() for event in events}
    assert {"clock_offset_estimated", "ui_rendered", "message_sent", "partial_emitted", "final_emitted"} <= flat
    events = toml("workflows/score_run/configs.toml")["events"]
    assert events["clock_offset_estimated"] == "clock_offset_estimated" and events["ui_rendered"] == "ui_rendered"


def test_the_message_kinds_are_the_display_item_kinds():
    kinds = re.search(r"kind: ([^,]+),", common_types()["display_item"]).group(1)
    allowed = {x.strip().strip("'") for x in kinds.split("|")}
    fields = toml("workflows/score_run/configs.toml")["log_fields"]
    assert {fields["message_kind_partial"], fields["message_kind_final"], fields["message_kind_translation"]} == allowed


def test_the_decode_ms_pattern_accepts_the_contract_shape_only():
    pattern = re.compile(toml("workflows/score_run/configs.toml")["log_fields"]["decode_ms_pattern"])
    assert pattern.match("decode_ms=574.3") and pattern.match("decode_ms=0.0")
    for bad in ("decode_ms=574", "decode_ms=574.33", "decode_ms=", "x decode_ms=1.0", "decode_ms=1.0;x=2", "decode_ms=-1.0"):
        assert not pattern.match(bad), bad


# B-006: hợp đồng 2.0.0 thêm `;lane=<lane_id>`; dạng cũ vẫn hợp lệ; nhóm 1 vẫn là mili-giây.
def test_the_decode_ms_pattern_accepts_the_lane_suffix_and_keeps_group_one_as_ms():
    pattern = re.compile(toml("workflows/score_run/configs.toml")["log_fields"]["decode_ms_pattern"])
    for detail, ms in (("decode_ms=574.3", "574.3"), ("decode_ms=574.3;lane=1", "574.3"), ("decode_ms=574.3;lane=2", "574.3")):
        match = pattern.match(detail)
        assert match and match.group(1) == ms, detail
    for bad in ("decode_ms=12.3;lane=", "decode_ms=12.3;lane=x", "decode_ms=12.3;lane=1;x=2", "decode_ms=12;lane=1",
                "decode_ms=12.3;lane=-1", "decode_ms=12.3;lane=1 ", "decode_ms=12.3;lane =1"):
        assert not pattern.match(bad), bad
