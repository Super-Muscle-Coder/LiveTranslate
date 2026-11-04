"""E-014a (hợp đồng 2.0.0): nhiều làn, nhiều đích, trung gian dùng chung, khóa dịch theo mô hình. Bộ dịch giả; chạy được cả Windows lẫn Linux."""
from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest

from tt_support import (
    EN_DE, EN_VI, OTHER_SESSION_ID, SESSION_ID, TUNING, VI_EN, FakeClock, FakeEventLog, FakeModel, hop, make_config,
    make_pack_dir, pack_payload, request_payload, target,
)
from workflows.translate_text.adapters import read_workflow_configs
from workflows.translate_text.routers import TranslateTextRouter


class Lanes:
    def __init__(self, tmp_path: Path, *, config: dict | None = None, user_glossary: dict | None = None, model_factory=None):
        self.tmp_path = tmp_path
        self.log = FakeEventLog()
        self.models: dict[str, FakeModel] = {}
        self.loads: list[str] = []
        self.user_glossary = user_glossary or {}
        self._factory = model_factory
        self.router = TranslateTextRouter(
            make_config(**(config or {})), self.log, self._lookup, lambda: (200, {"glossary_enabled": True}),
            model_factory=self._model_factory, clock=FakeClock(),
        )

    def _lookup(self, direction):
        pairs = self.user_glossary.get((direction["source_lang"], direction["target_lang"]), [])
        return 200, {"direction": direction, "entries": [{"source_term": s, "target_term": t} for s, t in pairs]}

    def _model_factory(self, pack, required_files, threads, config):
        self.loads.append(pack.pack_id)
        if self._factory is not None:
            return self._factory(pack)
        return self.models.setdefault(pack.pack_id, FakeModel())

    def pack(self, name: str, *directions) -> dict:
        return pack_payload(make_pack_dir(self.tmp_path, name), pack_id=name, directions=directions or (VI_EN, EN_VI))

    def begin(self, lane: int, targets: list[dict], *, session_id: str = SESSION_ID, mt_threads: int = 2):
        return self.router.begin_translation({
            "session_id": session_id, "lane_id": lane, "targets": targets,
            "tuning": {**TUNING, "mt_threads": mt_threads}, "log_text": False,
        })

    def say(self, lane: int, text: str, segment_id: int = 1, session_id: str = SESSION_ID):
        return self.router.translate_sentence(request_payload(text, segment_id, session_id, lane))

    def end(self, lane: int, session_id: str = SESSION_ID):
        return self.router.end_translation({"session_id": session_id, "lane_id": lane})


@pytest.fixture
def lanes(tmp_path):
    return Lanes(tmp_path)


def pivot_targets(l: Lanes):
    """Một làn vi -> [en (một chặng), de (hai chặng qua en)]."""
    p_en, p_de = l.pack("p_en", VI_EN, EN_VI), l.pack("p_de", EN_DE)
    return [target([hop(VI_EN, p_en)]), target([hop(VI_EN, p_en), hop(EN_DE, p_de)])]


# ---- nhiều đích ----

def test_one_sentence_goes_to_every_target_in_order_with_the_contract_shape(lanes):
    """Phép cắn (i): bỏ đích."""
    assert lanes.begin(1, pivot_targets(lanes)) == (200, None)
    code, body = lanes.say(1, "xin chào", segment_id=5)
    assert code == 200 and isinstance(body, list)
    assert [list(item) for item in body] == [["session_id", "lane_id", "segment_id", "target_lang", "text"]] * 2
    assert [(i["lane_id"], i["segment_id"], i["target_lang"]) for i in body] == [(1, 5, "en"), (1, 5, "de")]
    assert body[0]["text"] == "XIN CHÀO"
    assert body[1]["text"] == "XIN CHÀO"  # chặng hai dịch lại chuỗi tiếng Anh trung gian


def test_the_english_intermediate_is_translated_once_for_all_targets(lanes):
    """Phép cắn (h): trung gian dùng chung giữa các đích của cùng một câu."""
    lanes.begin(1, pivot_targets(lanes))
    lanes.say(1, "xin chào")
    assert len(lanes.models["p_en"].calls) == 1  # vi -> en đúng một lần cho cả hai đích
    assert len(lanes.models["p_de"].calls) == 1
    lanes.say(1, "xin chào", segment_id=2)  # câu khác, bộ nhớ chung không giữ lại giữa các câu
    assert len(lanes.models["p_en"].calls) == 2


def test_an_intermediate_is_not_shared_when_one_target_masks_terms_the_other_does_not(tmp_path):
    l = Lanes(tmp_path, user_glossary={("vi", "en"): [("học máy", "machine learning")]})
    l.begin(1, pivot_targets(l))
    code, body = l.say(1, "tôi thích học máy")
    assert code == 200
    assert body[0]["text"] == "TÔI THÍCH machine learning"  # đích en có thuật ngữ của chiều vi->en
    assert body[1]["text"] == "TÔI THÍCH HỌC MÁY"  # đích de qua en chỉ dùng bộ của chiều tổng vi->de (không có)
    assert len(l.models["p_en"].calls) == 2  # chuỗi vào chặng khác nhau nên không dùng chung (đúng hơn là nhanh hơn)


def test_blank_text_gives_an_empty_item_per_target_without_calling_the_models(lanes):
    lanes.begin(1, pivot_targets(lanes))
    code, body = lanes.say(1, "   ", segment_id=3)
    assert code == 200 and [(i["target_lang"], i["text"]) for i in body] == [("en", ""), ("de", "")]
    assert all(m.calls == [] for m in lanes.models.values())


# ---- nhiều làn ----

def test_two_lanes_run_at_once_and_end_independently(lanes):
    p = lanes.pack("p_both", VI_EN, EN_VI)
    assert lanes.begin(1, [target([hop(VI_EN, p)])]) == (200, None)
    assert lanes.begin(2, [target([hop(EN_VI, p)])]) == (200, None)
    assert lanes.loads == ["p_both"]  # mô hình dùng chung, không nạp bản sao thừa
    assert lanes.say(1, "a")[1][0]["target_lang"] == "en"
    assert lanes.say(2, "b")[1][0]["target_lang"] == "vi"
    assert lanes.end(1) == (200, None)
    assert lanes.say(1, "a")[0] == 409
    assert lanes.say(2, "b")[0] == 200  # phép cắn (f): end làn này không kết thúc làn kia
    assert lanes.end(1)[0] == 404
    assert lanes.end(2) == (200, None)


def test_begin_conflicts_same_lane_and_other_session(lanes):
    p = lanes.pack("p", VI_EN, EN_VI)
    assert lanes.begin(1, [target([hop(VI_EN, p)])]) == (200, None)
    code, body = lanes.begin(1, [target([hop(VI_EN, p)])])
    assert code == 409 and body["code"] == "ERR_CONFLICT"
    assert lanes.begin(2, [target([hop(EN_VI, p)])], session_id=OTHER_SESSION_ID)[0] == 409
    assert lanes.say(3, "x")[0] == 409
    assert lanes.say(1, "x", session_id=OTHER_SESSION_ID)[0] == 409


def test_lane_gets_a_pack_error_without_leaving_a_reservation(lanes):
    good = lanes.pack("p", VI_EN, EN_VI)
    bad = {**good, "kind": "asr"}
    assert lanes.begin(1, [target([hop(VI_EN, bad)])])[0] == 422
    assert lanes.begin(1, [target([hop(VI_EN, good)])]) == (200, None)


@pytest.mark.parametrize("mutate", [
    lambda p: {**p, "targets": []},
    lambda p: {**p, "targets": "x"},
    lambda p: {**p, "lane_id": 0},
    lambda p: {**p, "lane_id": "1"},
    lambda p: {k: v for k, v in p.items() if k != "lane_id"},
    lambda p: {**p, "hops": []},
    lambda p: {**p, "targets": [{**p["targets"][0], "target_lang": "fr"}]},      # chặng cuối không tới target_lang
    lambda p: {**p, "targets": [p["targets"][0], p["targets"][0]]},               # đích trùng
    lambda p: {**p, "targets": [{"target_lang": "en"}]},
    lambda p: {**p, "targets": [{**p["targets"][0], "extra": 1}]},
    lambda p: {**p, "targets": [{**p["targets"][0], "hops": []}]},
])
def test_begin_rejects_malformed_targets_with_value_error(lanes, mutate):
    p = lanes.pack("p", VI_EN, EN_VI)
    payload = {"session_id": SESSION_ID, "lane_id": 1, "targets": [target([hop(VI_EN, p)])],
               "tuning": TUNING, "log_text": False}
    with pytest.raises(ValueError):
        lanes.router.begin_translation(mutate(payload))


def test_targets_of_one_lane_must_share_the_source_language(lanes):
    p = lanes.pack("p", VI_EN, EN_VI)
    with pytest.raises(ValueError):
        lanes.begin(1, [target([hop(VI_EN, p)]), target([hop(EN_VI, p)])])


# ---- khóa dịch ----

def test_default_lock_is_per_model():
    """Phép cắn (k): mặc định phải là per_model (G0 chưa đo)."""
    assert read_workflow_configs()["translate_model_lock"] == "per_model"
    assert make_config().translate_model_lock == "per_model"
    with pytest.raises(ValueError):
        make_config(translate_model_lock="global")


class Probe:
    """Mô hình giả đo số lần dịch chồng nhau."""

    def __init__(self, hold_s: float = 0.05):
        self.hold_s = hold_s
        self.active = 0
        self.peak = 0
        self.lock = threading.Lock()
        self.model = FakeModel(delay=self._delay)

    def _delay(self):
        with self.lock:
            self.active += 1
            self.peak = max(self.peak, self.active)
        time.sleep(self.hold_s)
        with self.lock:
            self.active -= 1


def two_threads(fn_a, fn_b):
    results = {}
    threads = [threading.Thread(target=lambda k=k, f=f: results.__setitem__(k, f()), name=f"tt-lane-{k}") for k, f in (("a", fn_a), ("b", fn_b))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert not any(t.is_alive() for t in threads)
    return results


def test_per_model_lock_serializes_lanes_that_share_a_model(tmp_path):
    probe = Probe()
    l = Lanes(tmp_path, model_factory=lambda pack: probe.model)
    p = l.pack("shared", VI_EN, EN_VI)
    l.begin(1, [target([hop(VI_EN, p)])])
    l.begin(2, [target([hop(EN_VI, p)])])
    results = two_threads(lambda: l.say(1, "a b"), lambda: l.say(2, "c d"))
    assert results["a"][0] == 200 and results["b"][0] == 200
    assert probe.peak == 1


def test_lock_none_lets_lanes_sharing_a_model_translate_at_once(tmp_path):
    probe = Probe()
    l = Lanes(tmp_path, config={"translate_model_lock": "none"}, model_factory=lambda pack: probe.model)
    p = l.pack("shared", VI_EN, EN_VI)
    l.begin(1, [target([hop(VI_EN, p)])])
    l.begin(2, [target([hop(EN_VI, p)])])
    two_threads(lambda: l.say(1, "a b"), lambda: l.say(2, "c d"))
    assert probe.peak == 2


def test_lanes_on_different_models_translate_in_parallel(tmp_path):
    """Phép cắn (g): khóa toàn dịch vụ làm hai làn tuần tự. Hàng rào chỉ qua nếu cả hai cùng đang trong mô hình."""
    barrier = threading.Barrier(2, timeout=3)
    models: dict[str, FakeModel] = {}

    def factory(pack):
        return models.setdefault(pack.pack_id, FakeModel(delay=barrier.wait))

    l = Lanes(tmp_path, model_factory=factory)
    l.begin(1, [target([hop(VI_EN, l.pack("p1", VI_EN))])])
    l.begin(2, [target([hop(EN_VI, l.pack("p2", EN_VI))])])
    results = two_threads(lambda: l.say(1, "a"), lambda: l.say(2, "b"))
    assert results["a"][0] == 200 and results["b"][0] == 200


def test_translating_on_one_lane_is_not_blocked_by_another_lane_loading_a_model(tmp_path):
    entered, release = threading.Event(), threading.Event()

    def factory(pack):
        if pack.pack_id == "slow":
            entered.set()
            release.wait(5)
        return FakeModel()

    l = Lanes(tmp_path, model_factory=factory)
    l.begin(1, [target([hop(VI_EN, l.pack("fast", VI_EN))])])
    slow_pack = l.pack("slow", EN_VI)
    loader = threading.Thread(target=lambda: l.begin(2, [target([hop(EN_VI, slow_pack)])]), name="tt-loader")
    loader.start()
    try:
        assert entered.wait(3)
        started = time.monotonic()
        assert l.say(1, "a")[0] == 200
        assert time.monotonic() - started < 1.0  # làn 1 dịch được trong lúc làn 2 đang nạp mô hình
    finally:
        release.set()
        loader.join(5)
    assert l.say(2, "b")[0] == 200


def test_a_model_held_by_a_running_lane_is_not_evicted_from_the_cache(tmp_path):
    l = Lanes(tmp_path, config={"model_cache_max": 1})
    pa, pb = l.pack("a", VI_EN), l.pack("b", EN_VI)
    l.begin(1, [target([hop(VI_EN, pa)])])
    l.begin(2, [target([hop(EN_VI, pb)])])
    assert l.loads == ["a", "b"]
    l.end(1)
    l.begin(1, [target([hop(VI_EN, pa)])])
    assert l.loads == ["a", "b"]  # a ở lại bộ nhớ đệm vì làn 1 giữ nó lúc nạp b
