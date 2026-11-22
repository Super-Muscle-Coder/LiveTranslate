"""E-024 (D-6): lỗi nạp mô hình không phải PackInvalid không được báo thành 422 ERR_PACK_INVALID."""
from __future__ import annotations

from tt_support import Harness, VI_EN, hop
from workflows.translate_text.entities import PackInvalid


def _fail_with(harness: Harness, make_exc, fail_times: int):
    state = {"calls": 0}
    original = harness.model_factory

    def factory(pack, required_files, threads, config):
        state["calls"] += 1
        if state["calls"] <= fail_times:
            raise make_exc()
        return original(pack, required_files, threads, config)

    harness.router._service._model_factory = factory
    return state


def test_runtime_error_on_load_is_retried_then_returns_500(tmp_path):
    h = Harness(tmp_path)
    state = _fail_with(h, lambda: RuntimeError("out of memory while mapping model.bin"), fail_times=99)
    code, body = h.begin([hop(VI_EN, h.pack("ok"))])
    assert code == 500 and body["code"] == "ERR_INTERNAL"
    assert state["calls"] == 2                                   # model_load_retries = 1: lần đầu + một lần thử lại
    events = h.log.of("pack_load_failed")
    assert len(events) == 2
    pack_version, attempt, error = events[0]["detail"].split(";")
    assert "@" in pack_version and attempt == "attempt=1/2" and error == "RuntimeError: out of memory while mapping model.bin"   # 2.6.0 (làm rõ 22/11)
    assert events[1]["detail"].split(";")[1] == "attempt=2/2"
    assert h.log.of("pack_rejected") == []                          # tên cũ không còn dùng (2.6.0)


def test_transient_runtime_error_recovers_on_retry(tmp_path):
    h = Harness(tmp_path)
    state = _fail_with(h, lambda: RuntimeError("transient"), fail_times=1)
    assert h.begin([hop(VI_EN, h.pack("ok"))]) == (200, None)
    assert state["calls"] == 2 and len(h.log.of("pack_load_failed")) == 1
    assert h.say("xin chào")[0] == 200


def test_pack_invalid_from_factory_is_422_without_retry(tmp_path):
    h = Harness(tmp_path)
    state = _fail_with(h, lambda: PackInvalid("cannot load source sentencepiece model"), fail_times=99)
    code, body = h.begin([hop(VI_EN, h.pack("ok"))])
    assert code == 422 and body["code"] == "ERR_PACK_INVALID"
    assert state["calls"] == 1 and h.log.of("pack_load_failed") == []


def test_zero_retries_means_one_attempt(tmp_path):
    h = Harness(tmp_path, config={"model_load_retries": 0})
    state = _fail_with(h, lambda: RuntimeError("x"), fail_times=99)
    assert h.begin([hop(VI_EN, h.pack("ok"))])[0] == 500 and state["calls"] == 1
    assert h.log.of("pack_load_failed")[0]["detail"].split(";")[1] == "attempt=1/1"


def test_long_error_message_is_cut_to_the_detail_limit(tmp_path):
    h = Harness(tmp_path)
    _fail_with(h, lambda: RuntimeError("x" * 5000), fail_times=99)
    h.begin([hop(VI_EN, h.pack("ok"))])
    assert all(len(e["detail"]) <= 200 for e in h.log.of("pack_load_failed"))
