r"""E-026: gói dấu câu THẬT (punct-horizon-small-1.0.0.zip): nhập qua manage_packs, route trả punct_pack, recognize_speech nạp bằng onnxruntime + tokenizers.

Bật: $env:LT_PACKS_DIR="E:\LiveTranslate_models\packs_v5"; engine\.venv\Scripts\python -m pytest engine\tests\recognize_speech\test_real_punct_pack.py -m models
Bỏ qua khi LT_PACKS_DIR không có tệp zip này. Nhập vào thư mục tạm; không ghi vào LT_PACKS_DIR.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ZIP_NAME = "punct-horizon-small-1.0.0.zip"
PACKS = os.environ.get("LT_PACKS_DIR")
pytestmark = [
    pytest.mark.models,
    pytest.mark.skipif(not PACKS or not (Path(PACKS) / ZIP_NAME).is_file(), reason=f"LT_PACKS_DIR has no {ZIP_NAME}"),
]

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "manage_packs"))
from mp_support import make_stack, make_pack  # noqa: E402
from rs_support import begin_payload, SESSION_ID  # noqa: E402

from workflows.recognize_speech.adapters import OnnxPunctuator  # noqa: E402


def _import_real_pack(tmp_path):
    packs_dir = tmp_path / "data_root" / "packs"
    _, router, _ = make_stack(packs_dir)
    for fake in (make_pack(tmp_path, "vad-one", "1.0.0", "vad"),
                 make_pack(tmp_path, "asr-vi", "1.0.0", "asr", languages=("vi",), commit_mode="segment_redecode"),
                 make_pack(tmp_path, "mt-vi-en", "1.0.0", "mt", directions=[("vi", "en")])):
        assert router.import_pack_http({"archive_path": str(fake.path)})[0] == 200
    label, body = router.import_pack_http({"archive_path": str(Path(PACKS) / ZIP_NAME)})
    assert label == 200, body
    return packs_dir, router


def test_real_pack_imports_and_routes_as_punct_pack(tmp_path):
    packs_dir, router = _import_real_pack(tmp_path)
    label, route = router.resolve_route({"source_lang": "vi", "target_lang": "en"})
    assert label == 200
    punct = route["punct_pack"]
    assert punct["pack_id"] == "punct-horizon-small" and punct["engine_type"] == "onnx_token_classifier" and punct["commit_mode"] is None
    assert {"vi", "en", "ru", "de"} <= set(punct["languages"])
    # gói punct không thêm ngôn ngữ nghe: chỉ vi (gói nhận dạng giả)
    assert router.get_language_support()[1]["speech_languages"] == ["vi"]


def test_real_pack_loads_with_onnxruntime_and_tokenizers(tmp_path):
    packs_dir, router = _import_real_pack(tmp_path)
    _, route = router.resolve_route({"source_lang": "vi", "target_lang": "en"})
    from rs_support import make_config
    from workflows.recognize_speech.entities import Direction, PackRuntimeInfo
    from workflows.recognize_speech.routers import RecognizeSpeechRouter

    info = RecognizeSpeechRouter._parse_pack(route["punct_pack"], "punct_pack")
    required = make_config().pack_file_layouts["onnx_token_classifier"]["required_files"]
    model = OnnxPunctuator.load(info, required, 1, make_config())
    assert model.session.get_inputs() and model.tokenizer.encode("xin chào các bạn").ids
    assert "torch" not in sys.modules and "huggingface_hub" not in sys.modules


def test_begin_recognition_loads_the_real_pack_and_logs_pack_loaded(make_harness, tmp_path):
    packs_dir, router = _import_real_pack(tmp_path)
    _, route = router.resolve_route({"source_lang": "vi", "target_lang": "en"})
    h = make_harness()
    h.router._service._punct_factory = OnnxPunctuator.load            # mô hình dấu câu THẬT; VAD và nhận dạng vẫn giả
    payload = begin_payload(h.tmp_path, punct=route["punct_pack"])
    assert h.router.begin_recognition(payload) == (200, None)
    loaded = [e["detail"] for e in h.log.of("pack_loaded")]
    assert loaded == ["pack@1", "punct-horizon-small@1.0.0"]
    assert h.log.of("pack_load_failed") == []
