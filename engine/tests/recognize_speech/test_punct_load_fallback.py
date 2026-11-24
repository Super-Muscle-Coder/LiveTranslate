"""E-031 (hợp đồng 2.8.0): gói punct nạp lỗi KHÔNG chặn begin_recognition. Ghi pack_load_failed, làn chạy như punct_pack = null (đường 4.0.x).

Tiêm lỗi qua adapter THẬT (OnnxPunctuator.load_checked) với onnxruntime/tokenizers giả hoặc hỏng; golden = golden_flag_off.json (cờ tắt, 4.0.x)."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest
from rs_support import SESSION_ID, FakeModel, Harness, audio, begin_payload, wait_for

import rs_support
from flag_off_scenarios import SCENARIOS
from workflows.recognize_speech.adapters import OnnxPunctuator

GOLDEN = json.loads((Path(__file__).with_name("golden_flag_off.json")).read_text(encoding="utf-8"))
CONFIG_JSON = '{"id2label": {"0": "0|lower", "1": ".|Cap"}, "cls_token_id": 1, "sep_token_id": 2}'


def _fake_tokenizers(monkeypatch):
    encoding = types.SimpleNamespace(ids=[5], offsets=[(0, 5)])
    tokenizer = types.SimpleNamespace(encode=lambda text, add_special_tokens=False: encoding)
    monkeypatch.setitem(sys.modules, "tokenizers", types.SimpleNamespace(Tokenizer=types.SimpleNamespace(from_file=lambda p: tokenizer)))


def _fake_ort(monkeypatch, *, session_error=None, run_error=None):
    class Options:
        pass

    class Session:
        def __init__(self, path, sess_options=None, providers=None):
            if session_error is not None:
                raise session_error

        def get_inputs(self):
            return []

        def run(self, names, feeds):
            if run_error is not None:
                raise run_error
            raise AssertionError("not reached in these tests")

    monkeypatch.setitem(sys.modules, "onnxruntime", types.SimpleNamespace(SessionOptions=Options, InferenceSession=Session))


def _real_factory(h: Harness) -> None:
    """Mô hình dấu câu qua adapter THẬT (nạp + chạy thử); VAD và nhận dạng vẫn giả."""
    h.router._service._punct_factory = OnnxPunctuator.load_checked


def _write_valid_config(h: Harness) -> None:
    h.valid_config = True  # _run_and_check ghi config.json hợp lệ SAU khi begin_payload dựng thư mục gói (nó ghi b"x" cho mọi tệp)


def _run_and_check(h: Harness, expected_detail_prefix: str) -> None:
    payload = begin_payload(h.tmp_path, punct={}, partials=True, pmin=300, pmax=800)
    (h.tmp_path / "punct_pack" / "config.json").write_text(CONFIG_JSON, encoding="utf-8")
    if getattr(h, "drop_tokenizer", False):
        (h.tmp_path / "punct_pack" / "tokenizer.json").unlink()
    code_body = h.router.begin_recognition(payload)
    assert code_body == (200, None)
    h.feed(audio(4000, [(300, 3300)], amp=3000))
    h.end()
    assert h.failures == [] and h.finals
    (event,) = h.log.of("pack_load_failed")
    assert event["stage"] == "pack" and event["session_id"] == SESSION_ID
    assert event["detail"].startswith(expected_detail_prefix), event["detail"]
    assert h.log.of("sentence_committed") == [] and h.log.of("punct_applied") == []
    assert [e["detail"] for e in h.log.of("pack_loaded")] == ["pack@1"]


# ---- tiêm lỗi: mỗi loại một test ----

def test_corrupt_model_onnx_falls_back(make_harness):
    pytest.importorskip("onnxruntime")
    pytest.importorskip("tokenizers")
    h = make_harness(script=[(300, 3300)], model=FakeModel())
    _write_valid_config(h)  # model.onnx = b"x": onnxruntime thật từ chối khi tạo phiên
    _real_factory(h)
    _run_and_check(h, "punct@1;attempt=1/1;")


def test_missing_tokenizer_falls_back(make_harness):
    h = make_harness(script=[(300, 3300)], model=FakeModel())
    _write_valid_config(h)
    h.drop_tokenizer = True
    _real_factory(h)
    _run_and_check(h, "punct@1;attempt=1/1;PackInvalid: missing file: tokenizer.json")


def test_onnxruntime_import_error_falls_back(make_harness, monkeypatch):
    monkeypatch.setitem(sys.modules, "onnxruntime", None)  # import onnxruntime -> ImportError
    _fake_tokenizers(monkeypatch)
    h = make_harness(script=[(300, 3300)], model=FakeModel())
    _write_valid_config(h)
    _real_factory(h)
    _run_and_check(h, "punct@1;attempt=1/1;ModuleNotFoundError")


def test_session_creation_error_falls_back(make_harness, monkeypatch):
    _fake_ort(monkeypatch, session_error=RuntimeError("cannot create session"))
    _fake_tokenizers(monkeypatch)
    h = make_harness(script=[(300, 3300)], model=FakeModel())
    _write_valid_config(h)
    _real_factory(h)
    _run_and_check(h, "punct@1;attempt=1/1;RuntimeError: cannot create session")


def test_first_run_error_falls_back_from_the_start_of_the_session(make_harness, monkeypatch):
    _fake_ort(monkeypatch, run_error=RuntimeError("first run exploded"))
    _fake_tokenizers(monkeypatch)
    h = make_harness(script=[(300, 3300)], model=FakeModel())
    _write_valid_config(h)
    _real_factory(h)
    _run_and_check(h, "punct@1;attempt=1/1;RuntimeError: first run exploded")


def test_failed_load_is_not_remembered_next_session_retries(make_harness):
    h = make_harness()
    h.punct_error = RuntimeError("boom")
    assert h.begin(punct={}) == (200, None)
    h.end()
    assert h.punct_loads and len(h.log.of("pack_load_failed")) == 1
    assert h.begin(punct={}) == (200, None)
    assert len(h.log.of("pack_load_failed")) == 2 and len(h.punct_loads) == 2


# ---- golden: gói hỏng + cờ bật = đầu ra của cờ tắt (4.0.x) ----

@pytest.mark.parametrize("name", sorted(SCENARIOS))
def test_broken_punct_pack_output_equals_flag_off_golden(name, tmp_path, monkeypatch):
    original_begin = Harness.begin

    def begin_with_broken_punct(self, **kwargs):
        self.punct_error = RuntimeError("punct pack broken")
        return original_begin(self, **{**kwargs, "punct": {}})

    monkeypatch.setattr(Harness, "begin", begin_with_broken_punct)
    result = json.loads(json.dumps(SCENARIOS[name](tmp_path), ensure_ascii=False))
    golden = GOLDEN[name]
    failed = [e for e in result["events"] if e["event"] == "pack_load_failed"]
    assert len(failed) == 1
    assert result["failures"] == [] and result["finals"] == golden["finals"] and result["partials"] == golden["partials"]
    assert [e for e in result["events"] if e["event"] != "pack_load_failed"] == golden["events"]


# ---- hai test phân biệt ----

def test_asr_and_vad_errors_keep_their_codes_even_with_a_broken_punct_pack(make_harness):
    h = make_harness()
    h.punct_error = RuntimeError("punct broken")

    def broken_model(*args):
        raise RuntimeError("asr broken")

    h.router._service._model_factory = broken_model
    code, body = h.begin(punct={})
    assert code == 422 and body["code"] == "ERR_PACK_INVALID"

    h2 = make_harness()
    h2.punct_error = RuntimeError("punct broken")
    h2.router._service._load_model = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("asr internal"))
    code, body = h2.begin(punct={})
    assert code == 500 and body["code"] == "ERR_INTERNAL"


def test_healthy_punct_pack_still_assembles_sentences(make_harness):
    from rs_support import FakePunct

    h = make_harness(script=[(300, 3300)], model=FakeModel(), punct_model=FakePunct({}),
                     cfg={"assembly_min_meaning_words": 0, "assembly_forced_cut_confirm": False})
    assert h.begin(punct={}, partials=True, pmin=300, pmax=800) == (200, None)
    h.feed(audio(4000, [(300, 3300)], amp=3000))
    h.end()
    assert h.log.of("pack_load_failed") == []
    assert h.log.of("sentence_committed") and h.log.of("punct_applied")
