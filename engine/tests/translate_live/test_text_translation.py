"""E-018 (hợp đồng 2.1.0): translate_live.run_text_translation (engine translate-text) với cổng giả. Không cần mô hình."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import pytest
from tl_support import SESSION_ID, VI_EN, Harness, pack_dict, route_dict

ORDER_KEYS = ["direction", "mt_threads", "sentences", "output_path"]
SUMMARY_KEYS = ["output_path", "sentence_count", "engine_version", "pack_ids", "load_ms"]
RESULT_KEYS = ["items", "engine_version", "pack_ids", "load_ms"]
ITEM_KEYS = ["index", "source", "translation", "translate_ms"]
PORTS_NOT_USED_BY_TEXT = ("start_capture", "stop_capture", "begin_recognition", "end_recognition", "set_lane_gate", "wait_for_subscriber")


def order(tmp_path: Path, **overrides) -> dict:
    base = {"direction": dict(VI_EN), "mt_threads": 2, "sentences": ["một", "hai", "ba"], "output_path": str(tmp_path / "out.json")}
    return {**base, **overrides}


def read_result(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


class SequenceClock:
    """Đồng hồ đơn điệu giả đọc lần lượt từ một danh sách (giá trị nhị phân chính xác, tránh nhiễu dấu phẩy động)."""

    def __init__(self, values):
        self._values = list(values)

    def utc_stamp(self) -> str:
        return "20261020T095300"

    def monotonic(self) -> float:
        return self._values.pop(0) if len(self._values) > 1 else self._values[0]

    def sleep(self, seconds: float) -> None:
        pass

    def process_cpu(self) -> float:
        return 0.0


def test_items_follow_the_order_of_the_sentences_and_index_starts_at_zero(tmp_path):
    h = Harness()
    request = order(tmp_path, sentences=["một", "hai", "ba", "bốn"])
    label, summary = h.router.run_text_translation(request)
    assert label == 200 and list(summary) == SUMMARY_KEYS
    result = read_result(request["output_path"])
    assert list(result) == RESULT_KEYS
    assert [list(item) for item in result["items"]] == [ITEM_KEYS] * 4
    assert [item["index"] for item in result["items"]] == [0, 1, 2, 3]
    assert [item["source"] for item in result["items"]] == ["một", "hai", "ba", "bốn"]
    assert [item["translation"] for item in result["items"]] == ["T:một", "T:hai", "T:ba", "T:bốn"]
    sent = h.ports.payloads["translate_sentence"]
    assert [p["text"] for p in sent] == ["một", "hai", "ba", "bốn"]
    assert [p["segment_id"] for p in sent] == [1, 2, 3, 4]
    assert {p["lane_id"] for p in sent} == {1} and len({p["session_id"] for p in sent}) == 1


def test_summary_matches_the_file_and_carries_the_engine_version(tmp_path):
    h = Harness()
    request = order(tmp_path)
    label, summary = h.router.run_text_translation(request)
    result = read_result(request["output_path"])
    assert label == 200
    assert summary == {
        "output_path": request["output_path"], "sentence_count": 3, "engine_version": "9.9.9-test",
        "pack_ids": ["mt-test"], "load_ms": result["load_ms"],
    }
    assert result["engine_version"] == "9.9.9-test" and result["pack_ids"] == ["mt-test"] and len(result["items"]) == 3


def test_the_route_comes_from_resolve_route_and_one_lane_one_target_is_opened(tmp_path):
    h = Harness()
    request = order(tmp_path, mt_threads=3)
    assert h.router.run_text_translation(request)[0] == 200
    assert h.ports.payloads["resolve_route"] == [VI_EN]
    begin = h.ports.payloads["begin_translation"]
    assert len(begin) == 1
    assert begin[0]["lane_id"] == 1 and begin[0]["log_text"] is False
    assert begin[0]["tuning"]["mt_threads"] == 3
    assert list(begin[0]["tuning"]) == ["asr_threads", "mt_threads", "partials_enabled", "partial_interval_min_ms", "partial_interval_max_ms"]
    assert [t["target_lang"] for t in begin[0]["targets"]] == ["en"] and len(begin[0]["targets"]) == 1
    sid = begin[0]["session_id"]
    assert h.ports.payloads["end_translation"] == [{"session_id": sid, "lane_id": 1}]
    names = h.timeline.names({"port"})
    assert names == ["resolve_route", "begin_translation", *["translate_sentence"] * 3, "end_translation"]


def test_no_capture_recognition_or_subtitle_publishing_is_touched(tmp_path):
    h = Harness()
    assert h.router.run_text_translation(order(tmp_path))[0] == 200
    for name in PORTS_NOT_USED_BY_TEXT:
        assert h.ports.count(name) == 0, name
    assert not h.ports.items and not h.ports.notices
    assert h.timeline.names({"log"}) == []  # không mở nhật ký phiên


def test_the_file_is_utf8_without_bom_and_not_ascii_escaped(tmp_path):
    h = Harness()
    request = order(tmp_path, sentences=["Âm lượng tivi giảm."])
    assert h.router.run_text_translation(request)[0] == 200
    raw = Path(request["output_path"]).read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert "Âm lượng tivi giảm.".encode("utf-8") in raw and b"\\u" not in raw


def test_sources_are_kept_exactly_as_given_even_with_surrounding_spaces(tmp_path):
    h = Harness()
    request = order(tmp_path, sentences=["  xin chào  ", "a\tb"])
    assert h.router.run_text_translation(request)[0] == 200
    assert [i["source"] for i in read_result(request["output_path"])["items"]] == ["  xin chào  ", "a\tb"]
    assert h.ports.payloads["translate_sentence"][0]["text"] == "  xin chào  "


def test_timings_use_the_monotonic_clock_and_are_rounded_up(tmp_path):
    # Giá trị theo thứ tự lời gọi: bắt đầu nạp, xong nạp, rồi (bắt đầu, xong) của từng câu.
    clock = SequenceClock([0.0, 0.25, 1.0, 1.5, 2.0, 2.0009765625])
    h = Harness(clock=clock)
    request = order(tmp_path, sentences=["a", "b"])
    label, summary = h.router.run_text_translation(request)
    result = read_result(request["output_path"])
    assert label == 200 and summary["load_ms"] == result["load_ms"] == 250
    assert [i["translate_ms"] for i in result["items"]] == [500, math.ceil(0.9765625)]
    assert all(isinstance(i["translate_ms"], int) and i["translate_ms"] > 0 for i in result["items"])


def test_pack_ids_are_the_translation_packs_in_hop_order_without_repeats(tmp_path):
    h = Harness()
    mt_a, mt_b = pack_dict("mt-a", "mt", "ct2_seq2seq"), pack_dict("mt-b", "mt", "ct2_seq2seq")
    base = route_dict(VI_EN)
    hop = lambda src, dst, pack: {"hop_direction": {"source_lang": src, "target_lang": dst}, "pack": pack}  # noqa: E731
    h.ports.route = {**base, "pivot_used": True, "mt_hops": [hop("vi", "en", mt_a), hop("en", "vi", mt_b), hop("vi", "en", mt_a)]}
    label, summary = h.router.run_text_translation(order(tmp_path))
    assert label == 200 and summary["pack_ids"] == ["mt-a", "mt-b"]


def test_an_existing_file_is_replaced(tmp_path):
    h = Harness()
    request = order(tmp_path)
    Path(request["output_path"]).write_text("old", encoding="utf-8")
    assert h.router.run_text_translation(request)[0] == 200
    assert len(read_result(request["output_path"])["items"]) == 3


# ---- đầu vào sai: 400 trước khi chạm bất kỳ cổng nào ----

BAD_ORDERS = {
    "not_an_object": lambda p, t: [1, 2],
    "none": lambda p, t: None,
    "missing_direction": lambda p, t: {k: v for k, v in p.items() if k != "direction"},
    "missing_mt_threads": lambda p, t: {k: v for k, v in p.items() if k != "mt_threads"},
    "missing_sentences": lambda p, t: {k: v for k, v in p.items() if k != "sentences"},
    "missing_output_path": lambda p, t: {k: v for k, v in p.items() if k != "output_path"},
    "extra_key": lambda p, t: {**p, "context": []},
    "direction_extra_key": lambda p, t: {**p, "direction": {**VI_EN, "x": 1}},
    "direction_missing_key": lambda p, t: {**p, "direction": {"source_lang": "vi"}},
    "direction_not_a_code": lambda p, t: {**p, "direction": {"source_lang": "vie", "target_lang": "en"}},
    "direction_not_a_string": lambda p, t: {**p, "direction": {"source_lang": 1, "target_lang": "en"}},
    "direction_same_language": lambda p, t: {**p, "direction": {"source_lang": "vi", "target_lang": "vi"}},
    "mt_threads_string": lambda p, t: {**p, "mt_threads": "2"},
    "mt_threads_bool": lambda p, t: {**p, "mt_threads": True},
    "mt_threads_float": lambda p, t: {**p, "mt_threads": 2.0},
    "mt_threads_zero": lambda p, t: {**p, "mt_threads": 0},
    "mt_threads_negative": lambda p, t: {**p, "mt_threads": -1},
    "sentences_not_a_list": lambda p, t: {**p, "sentences": "một"},
    "sentences_empty": lambda p, t: {**p, "sentences": []},
    "sentence_not_a_string": lambda p, t: {**p, "sentences": ["a", 3]},
    "sentence_empty": lambda p, t: {**p, "sentences": ["a", ""]},
    "sentence_blank": lambda p, t: {**p, "sentences": ["a", " \t\n"]},
    "sentence_null": lambda p, t: {**p, "sentences": [None]},
    "output_path_not_a_string": lambda p, t: {**p, "output_path": 5},
    "output_path_empty": lambda p, t: {**p, "output_path": ""},
    "output_path_relative": lambda p, t: {**p, "output_path": "out.json"},
    "output_path_parent_missing": lambda p, t: {**p, "output_path": str(t / "nope" / "out.json")},
    "output_path_is_a_directory": lambda p, t: {**p, "output_path": str(t)},
}


@pytest.mark.parametrize("name", sorted(BAD_ORDERS))
def test_a_bad_order_is_a_400_before_any_port_is_called(tmp_path, name):
    h = Harness()
    payload = BAD_ORDERS[name](order(tmp_path), tmp_path)
    label, body = h.router.run_text_translation(payload)
    assert label == 400 and body["code"] == "ERR_VALIDATION" and list(body) == ["code", "message", "details"]
    assert h.timeline.names({"port", "log"}) == []
    assert not list(tmp_path.glob("*.json")) and not list(tmp_path.glob("*.tmp"))


def test_a_relative_path_with_a_real_folder_is_a_400_and_creates_nothing(tmp_path, monkeypatch):
    """F1 (audit wave36): đường dẫn tương đối có thư mục có thật vẫn bị từ chối vì không tuyệt đối, không phải vì thiếu thư mục."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "sub").mkdir()
    h = Harness()
    label, body = h.router.run_text_translation(order(tmp_path, output_path="sub/out.json"))
    assert label == 400 and body["code"] == "ERR_VALIDATION" and "absolute" in f"{body['message']} {body['details']}"
    assert h.timeline.names({"port", "log"}) == []
    assert list((tmp_path / "sub").iterdir()) == [] and not (tmp_path / "out.json").exists()


# ---- gói thiếu hoặc hỏng ----

def test_missing_pack_route_is_404_and_nothing_is_written(tmp_path):
    h = Harness()
    body = {"code": "ERR_PACK_MISSING", "message": "no pack", "details": None}
    h.ports.overrides["resolve_route"] = lambda payload: (404, body)
    request = order(tmp_path)
    assert h.router.run_text_translation(request) == (404, body)
    assert h.timeline.names({"port"}) == ["resolve_route"]
    assert not Path(request["output_path"]).exists()


def test_invalid_pack_is_422_and_the_translation_that_never_opened_is_not_ended(tmp_path):
    h = Harness()
    body = {"code": "ERR_PACK_INVALID", "message": "bad pack", "details": "pack is missing files"}
    h.ports.overrides["begin_translation"] = lambda payload: (422, body)
    request = order(tmp_path)
    assert h.router.run_text_translation(request) == (422, body)
    assert h.ports.count("translate_sentence") == 0 and h.ports.count("end_translation") == 0
    assert not Path(request["output_path"]).exists()


def test_a_route_without_a_translation_hop_is_an_internal_error(tmp_path):
    h = Harness(mt=False)
    label, body = h.router.run_text_translation(order(tmp_path))
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    assert h.ports.count("begin_translation") == 0


# ---- lỗi giữa chừng ----

def fail_on_call(n: int, exc: Exception):
    calls = {"n": 0}

    def override(payload):
        calls["n"] += 1
        if calls["n"] == n:
            raise exc
        return 200, [{
            "session_id": payload["session_id"], "lane_id": payload["lane_id"], "segment_id": payload["segment_id"],
            "target_lang": "en", "text": "T:" + payload["text"],
        }]

    return override


def test_a_failing_sentence_fails_the_command_leaves_no_file_and_still_ends_the_translation(tmp_path):
    h = Harness()
    h.ports.overrides["translate_sentence"] = fail_on_call(3, RuntimeError("boom"))
    request = order(tmp_path, sentences=["a", "b", "c", "d"])
    label, body = h.router.run_text_translation(request)
    assert label == 500 and body["code"] == "ERR_INTERNAL" and body["details"] == "RuntimeError"
    assert h.ports.count("translate_sentence") == 3  # không dịch tiếp các câu sau
    assert h.ports.count("end_translation") == 1
    assert list(tmp_path.iterdir()) == []


def test_a_port_that_answers_with_an_error_label_fails_the_command(tmp_path):
    h = Harness()
    h.ports.overrides["translate_sentence"] = lambda payload: (409, {"code": "ERR_CONFLICT", "message": "x", "details": None})
    request = order(tmp_path)
    label, body = h.router.run_text_translation(request)
    assert label == 500 and body["code"] == "ERR_INTERNAL"
    assert h.ports.count("end_translation") == 1 and not Path(request["output_path"]).exists()


def test_an_answer_that_is_not_one_translation_per_target_fails_the_command(tmp_path):
    h = Harness()
    two = lambda payload: (200, [  # noqa: E731
        {"session_id": payload["session_id"], "lane_id": 1, "segment_id": payload["segment_id"], "target_lang": t, "text": "x"} for t in ("en", "fr")
    ])
    h.ports.overrides["translate_sentence"] = two
    request = order(tmp_path)
    label, body = h.router.run_text_translation(request)
    assert label == 500 and body["code"] == "ERR_INTERNAL" and not Path(request["output_path"]).exists()
    assert h.ports.count("end_translation") == 1


def test_a_failed_run_keeps_the_file_that_was_there_before(tmp_path):
    h = Harness()
    request = order(tmp_path)
    Path(request["output_path"]).write_text("previous", encoding="utf-8")
    h.ports.overrides["translate_sentence"] = fail_on_call(2, RuntimeError("boom"))
    assert h.router.run_text_translation(request)[0] == 500
    assert Path(request["output_path"]).read_text(encoding="utf-8") == "previous"
    assert [p.name for p in tmp_path.iterdir()] == ["out.json"]


def test_a_failure_while_writing_leaves_no_half_written_file_and_no_temp_file(tmp_path, monkeypatch):
    h = Harness()
    request = order(tmp_path)

    def broken_replace(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", broken_replace)
    label, body = h.router.run_text_translation(request)
    assert label == 500 and body["code"] == "ERR_INTERNAL" and body["details"] == "OSError"
    assert list(tmp_path.iterdir()) == []


def test_the_file_appears_in_one_step_not_by_appending(tmp_path, monkeypatch):
    h = Harness()
    request = order(tmp_path)
    seen = []
    real_replace = os.replace

    def spy(src, dst):
        seen.append((Path(src).parent, Path(dst), Path(src).exists(), Path(dst).exists()))
        real_replace(src, dst)

    monkeypatch.setattr(os, "replace", spy)
    assert h.router.run_text_translation(request)[0] == 200
    assert seen == [(tmp_path, Path(request["output_path"]), True, False)]  # tệp tạm cùng thư mục, đích chưa có trước bước thay thế


# ---- quyền riêng tư (quy ước 6) ----

def test_no_sentence_or_translation_reaches_the_event_log(tmp_path):
    h = Harness()
    decoy = "câu-mồi-duy-nhất-7f3a9c"
    request = order(tmp_path, sentences=[decoy])
    assert h.router.run_text_translation(request)[0] == 200
    assert h.ports.payloads["begin_translation"][0]["log_text"] is False
    assert all(e.get("text") is None for e in h.log.events)
    assert decoy not in json.dumps(h.log.events, ensure_ascii=False)
    assert [p.name for p in tmp_path.iterdir()] == ["out.json"]


def test_a_session_id_in_the_contract_format_is_used_for_the_translation(tmp_path):
    h = Harness()
    assert h.router.run_text_translation(order(tmp_path))[0] == 200
    assert h.ports.payloads["begin_translation"][0]["session_id"] == SESSION_ID
