"""E-026 (hợp đồng 2.6.0): translate_live nhận cờ sentence_assembly (mặc định phát hành là true ở engine.toml từ E-030; mặc định của tham số dataclass trong test vẫn false). Tắt -> punct_pack gửi xuống recognize_speech luôn null;
bật -> chuyển punct_pack của pack_route xuống. Chưa có ghép câu (E-027). Cổng giả."""
from __future__ import annotations

import pytest
from tl_support import Harness, make_config, route_dict

from workflows.translate_live.entities import RouteInvalid, parse_pack_route

LANE_VI = {"source_lang": "vi", "target_langs": ["en"]}
LANE_EN = {"source_lang": "en", "target_langs": ["vi"]}


def begin_payloads(h) -> list[dict]:
    return h.ports.payloads["begin_recognition"]


def start(h, **kwargs):
    h.ready()
    h.start_ok(**kwargs)


def test_config_dataclass_default_stays_false_the_shipped_default_is_in_engine_toml():
    # E-030: mặc định BẬT nằm ở engine.toml (Main đọc); tham số của TranslateLiveConfig.from_values vẫn mặc định false cho test.
    assert make_config().sentence_assembly is False


def test_flag_off_sends_null_even_when_the_route_has_a_punct_pack():
    h = Harness(sentence_assembly=False)  # E-030: tường minh, không dựa vào mặc định
    h.ports.route = route_dict(punct=True)
    start(h)
    assert begin_payloads(h)[0]["punct_pack"] is None
    h.stop()


def test_flag_on_forwards_the_punct_pack_of_the_route():
    h = Harness(sentence_assembly=True)
    h.ports.route = route_dict(punct=True)
    start(h)
    sent = begin_payloads(h)[0]["punct_pack"]
    assert sent == h.ports.route["punct_pack"] and sent["pack_id"] == "punct-test" and sent["kind"] == "punct"
    h.stop()


def test_flag_on_without_a_punct_pack_sends_null():
    h = Harness(sentence_assembly=True)
    start(h)
    assert begin_payloads(h)[0]["punct_pack"] is None
    h.stop()


def test_each_lane_gets_its_own_punct_pack_when_on():
    h = Harness(sentence_assembly=True)
    h.ports.routes_by_direction[("vi", "en")] = route_dict(punct=True)
    h.ports.routes_by_direction[("en", "vi")] = route_dict(direction={"source_lang": "en", "target_lang": "vi"})
    start(h, lanes=[LANE_VI, LANE_EN])
    by_lane = {p["lane_id"]: p["punct_pack"] for p in begin_payloads(h)}
    assert by_lane[1]["pack_id"] == "punct-test" and by_lane[2] is None
    h.stop()


def test_flag_off_sends_null_for_every_lane():
    h = Harness(sentence_assembly=False)  # E-030: tường minh
    h.ports.routes_by_direction[("vi", "en")] = route_dict(punct=True)
    h.ports.routes_by_direction[("en", "vi")] = route_dict(direction={"source_lang": "en", "target_lang": "vi"}, punct=True)
    start(h, lanes=[LANE_VI, LANE_EN])
    assert [p["punct_pack"] for p in begin_payloads(h)] == [None, None]
    h.stop()


def test_flag_must_be_boolean():
    with pytest.raises(ValueError):
        make_config(sentence_assembly="yes")


def test_pack_route_parsing_keeps_punct_pack_and_ignores_extras():
    raw = route_dict(punct=True)
    raw["punct_pack"]["surprise"] = 1
    route = parse_pack_route(raw)
    assert route.punct_pack is not None and "surprise" not in route.punct_pack
    assert parse_pack_route(route_dict()).punct_pack is None
    broken = route_dict()
    del broken["punct_pack"]
    with pytest.raises(RouteInvalid):
        parse_pack_route(broken)


# ---- E-031 (hợp đồng 2.8.0): gói punct nạp lỗi -> recognize_speech chạy làn đường 4.0.x; translate_live xử lý làn như punct_pack null ----

def _lane_output(punct: bool):
    from tl_support import SESSION_ID, final, partial, wait_until

    h = Harness(sentence_assembly=True)
    h.ports.route = route_dict(punct=punct)
    start(h)
    assert h.router.on_partial_segment(partial(SESSION_ID, 1, "xin", prefix=2, start_ms=500)) == (200, None)
    assert h.router.on_final_segment(final(SESSION_ID, 1, "Xin chào.", 500, 1500)) == (200, None)
    wait_until(lambda: h.ports.items_of("translation"))
    label, summary = h.stop()
    items = [(i["kind"], i.get("segment_id"), i.get("text")) for i in h.ports.items]
    return label, summary, items, h.log.of("session_start")[0]["detail"]


def test_lane_whose_punct_pack_fell_back_is_handled_exactly_like_a_null_punct_pack():
    # begin_recognition (cổng giả) nhận làn có punct_pack như khi recognize_speech đã lùi về 4.0.x: phiên, khung và bản dịch trùng làn không có gói punct.
    with_pack, without = _lane_output(True), _lane_output(False)
    assert with_pack[0] == without[0] == 200
    assert with_pack[2] == without[2] and with_pack[3] == without[3]
    assert with_pack[1]["final_segment_count"] == without[1]["final_segment_count"] == 1
