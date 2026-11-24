"""E-026 (hợp đồng 2.6.0): recognize_speech nhận recognition_begin.punct_pack: kiểm hình dạng, nạp mô hình dấu câu qua adapter (có bộ nhớ đệm).
E-027: có punct_pack thì ghép câu (test_sentence_assembly*.py); không có thì y hệt 4.0.x (test_flag_off_equivalence.py). Gói và mô hình giả."""
from __future__ import annotations

import copy

import pytest
from rs_support import FakeModel, SESSION_ID, audio, begin_payload, wait_for

from workflows.recognize_speech.adapters import OnnxPunctuator
from workflows.recognize_speech.entities import PackInvalid

LAYOUT = ["model.onnx", "tokenizer.json", "config.json"]


def length_text(seconds, n):
    return f"len{n // 16}"


def begin(h, **punct_kwargs):
    return h.router.begin_recognition(begin_payload(h.tmp_path, punct=punct_kwargs))


def test_null_punct_pack_loads_no_punct_model(make_harness):
    h = make_harness()
    assert h.begin() == (200, None)
    assert h.punct_loads == []
    assert len(h.log.of("pack_loaded")) == 1                      # chỉ mô hình nhận dạng


def test_punct_pack_loads_once_and_logs_pack_loaded(make_harness):
    h = make_harness()
    assert begin(h) == (200, None)
    assert h.punct_loads == [("punct", LAYOUT, 2)]                # recommended_threads của gói -> intra_op_num_threads
    details = [e["detail"] for e in h.log.of("pack_loaded")]
    assert details == ["pack@1", "punct@1"] and all(e["stage"] == "pack" for e in h.log.of("pack_loaded"))
    assert all(e["value_ms"] >= 0 for e in h.log.of("pack_loaded"))


def test_punct_model_is_cached_across_sessions(make_harness):
    h = make_harness()
    begin(h)
    h.end()
    begin(h)
    assert len(h.punct_loads) == 1
    assert [e["detail"] for e in h.log.of("pack_loaded")].count("punct@1") == 1


def test_threads_follow_recommended_threads_of_the_pack(make_harness):
    h = make_harness()
    assert begin(h, recommended_threads=5) == (200, None)
    assert h.punct_loads[0][2] == 5


@pytest.mark.parametrize("override", [
    {"kind": "asr"}, {"kind": "mt"},                              # không phải gói punct
    {"engine_type": "sherpa_offline_transducer"},                 # engine_type lạ với kind
    {"languages": ["xx"]},                                        # không có ngôn ngữ của làn
])
def test_wrong_shaped_punct_pack_is_422(make_harness, override):
    h = make_harness()
    code, body = begin(h, **override)
    assert code == 422 and body["code"] == "ERR_PACK_INVALID"
    assert h.punct_loads == []


def test_missing_punct_file_falls_back_without_loading(make_harness):
    # E-031 (hợp đồng 2.8.0): thiếu tệp của gói punct không còn là 422; ghi pack_load_failed, không nạp, làn chạy đường 4.0.x.
    h = make_harness()
    payload = begin_payload(h.tmp_path, punct={})
    (h.tmp_path / "punct_pack" / "tokenizer.json").unlink()
    assert h.router.begin_recognition(payload) == (200, None)
    assert h.punct_loads == []
    (event,) = h.log.of("pack_load_failed")
    assert event["detail"].startswith("punct@1;attempt=1/1;PackInvalid: missing file: tokenizer.json")


def test_punct_pack_with_bad_runtime_info_shape_is_a_value_error(make_harness):
    h = make_harness()
    good = begin_payload(h.tmp_path, punct={})
    for bad in ({**good["punct_pack"], "extra": 1}, {k: v for k, v in good["punct_pack"].items() if k != "files_dir"}, [], "punct"):
        with pytest.raises(ValueError):
            h.router.begin_recognition({**copy.deepcopy(good), "punct_pack": bad})


def test_missing_punct_pack_key_is_a_value_error(make_harness):
    h = make_harness()
    payload = begin_payload(h.tmp_path)
    del payload["punct_pack"]
    with pytest.raises(ValueError):
        h.router.begin_recognition(payload)


# ---- lỗi nạp không do gói hỏng: 500 + pack_load_failed (không bọc thành 422) ----

def test_load_error_does_not_fail_begin_and_logs_pack_load_failed(make_harness):
    h = make_harness()
    h.punct_error = RuntimeError("onnxruntime ran out of memory")
    assert begin(h) == (200, None)
    (event,) = h.log.of("pack_load_failed")
    assert event["stage"] == "pack" and event["detail"] == "punct@1;attempt=1/1;RuntimeError: onnxruntime ran out of memory" and event["session_id"] == SESSION_ID
    assert [e["detail"] for e in h.log.of("pack_loaded")] == ["pack@1"]
    # lỗi không được nhớ: phiên sau (sau khi hết lỗi) nạp lại được
    h.end()
    h.punct_error = None
    assert begin(h) == (200, None)
    assert [e["detail"] for e in h.log.of("pack_loaded")].count("punct@1") == 1


def test_long_load_error_message_is_cut_to_the_detail_limit(make_harness):
    h = make_harness()
    h.punct_error = RuntimeError("x" * 5000)
    assert begin(h) == (200, None)
    (event,) = h.log.of("pack_load_failed")
    assert len(event["detail"]) == 200 and event["detail"].startswith("punct@1;attempt=1/1;RuntimeError: xxx")


def test_pack_invalid_from_the_punct_factory_falls_back_with_pack_load_failed(make_harness):
    h = make_harness()
    h.punct_error = PackInvalid("cannot read tokenizer")
    assert begin(h) == (200, None)
    (event,) = h.log.of("pack_load_failed")
    assert event["detail"] == "punct@1;attempt=1/1;PackInvalid: cannot read tokenizer"


# ---- adapter ----

def test_adapter_picks_files_by_role_and_sets_intra_op_threads(tmp_path, monkeypatch):
    import types

    seen = {}

    class Options:
        pass

    class Session:
        def __init__(self, path, sess_options=None, providers=None):
            seen.update(path=path, threads=sess_options.intra_op_num_threads, providers=providers)

    fake_ort = types.SimpleNamespace(SessionOptions=Options, InferenceSession=Session)
    Session.get_inputs = lambda self: []
    fake_tok = types.SimpleNamespace(Tokenizer=types.SimpleNamespace(from_file=lambda p: ("tok", p)))
    monkeypatch.setitem(__import__("sys").modules, "onnxruntime", fake_ort)
    monkeypatch.setitem(__import__("sys").modules, "tokenizers", fake_tok)
    from rs_support import make_config, pack_info

    (tmp_path / "config.json").write_text('{"id2label": {"0": "0|lower", "1": ".|Cap"}, "cls_token_id": 1, "sep_token_id": 2}', encoding="utf-8")
    pack = pack_info(tmp_path, kind="punct", engine_type="onnx_token_classifier")
    from workflows.recognize_speech.entities import PackRuntimeInfo

    info = PackRuntimeInfo(**{**pack, "directions": (), "languages": ("vi",)})
    model = OnnxPunctuator.load(info, LAYOUT, 3, make_config())
    assert seen["threads"] == 3 and seen["providers"] == ["CPUExecutionProvider"] and seen["path"].endswith("model.onnx")
    assert model.tokenizer[1].endswith("tokenizer.json")
    with pytest.raises(PackInvalid):
        OnnxPunctuator.load(info, ["model.onnx"], 1, make_config())
