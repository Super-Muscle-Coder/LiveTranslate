"""Chạy thử nhanh các gói đã nhập vào một data-root (plan B-001 Việc 5.3). Bỏ qua mặc định.

Bật:  set LT_PACKS_DIR=<data-root>\\packs   rồi   bench\\.venv\\Scripts\\python -m pytest bench\\tests\\models -q
Chỉ phát hiện sớm gói thiếu tệp hoặc dịch hỏng; kiểm sâu nhận dạng/VAD thuộc E-004/E-005 (bench venv không có sherpa-onnx).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import pytest

pytestmark = pytest.mark.models

PACK_IDS = ["vad-silero", "asr-vi-zipformer", "asr-en-parakeet", "mt-envit5"]
LAYOUTS = {
    "silero_vad": ["silero_vad.onnx"],
    "sherpa_offline_transducer": ["encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt"],
    "ct2_seq2seq": ["model.bin", "config.json", "source.spm", "target.spm", "ct2_options.json"],
}
BEAM_SIZE = 1
MAX_DECODING_LENGTH = 256
SAMPLES = {
    ("vi", "en"): ["Xin chào các bạn, hôm nay chúng ta sẽ học một bài mới.",
                   "Báo cáo sẽ được hoàn thành vào cuối tuần này.",
                   "Làm ơn nhắc lại câu hỏi chậm hơn một chút."],
    ("en", "vi"): ["Good morning, everyone, and thank you for joining us today.",
                   "The report will be ready by the end of the week.",
                   "Could you repeat the question a little more slowly?"],
}


def packs_dir() -> Path:
    return Path(os.environ["LT_PACKS_DIR"])


@pytest.fixture(scope="module")
def manifests():
    return {pid: json.loads((packs_dir() / pid / "manifest.json").read_text(encoding="utf-8")) for pid in PACK_IDS}


@pytest.mark.parametrize("pack_id", PACK_IDS)
def test_pack_has_every_layout_file_and_every_hash_matches(manifests, pack_id):
    manifest = manifests[pack_id]
    root = packs_dir() / pack_id
    listed = {f["path"]: f for f in manifest["files"]}
    assert set(LAYOUTS[manifest["engine_type"]]) <= set(listed)
    assert manifest["license"]["license_text_file"] in listed
    for path, entry in listed.items():
        data = (root / path).read_bytes()
        assert (hashlib.sha256(data).hexdigest(), len(data)) == (entry["sha256"], entry["size_bytes"]), path


def fill(template: str, source_lang: str, target_lang: str) -> str:
    return template.replace("{source_lang}", source_lang).replace("{target_lang}", target_lang)


@pytest.mark.parametrize("source_lang,target_lang", list(SAMPLES))
def test_translation_pack_translates_three_sentences(source_lang, target_lang):
    import ctranslate2
    import sentencepiece

    root = packs_dir() / "mt-envit5"
    options = json.loads((root / "ct2_options.json").read_text(encoding="utf-8"))
    translator = ctranslate2.Translator(str(root), device="cpu", compute_type="int8", intra_threads=2)
    source_model = sentencepiece.SentencePieceProcessor(model_file=str(root / "source.spm"))
    target_model = sentencepiece.SentencePieceProcessor(model_file=str(root / "target.spm"))
    for sentence in SAMPLES[(source_lang, target_lang)]:
        text = fill(options["source_prefix_template"], source_lang, target_lang) + sentence
        tokens = source_model.encode(text, out_type=str) + ["</s>"]
        result = translator.translate_batch([tokens], beam_size=BEAM_SIZE, max_decoding_length=MAX_DECODING_LENGTH)
        output = target_model.decode_pieces(result[0].hypotheses[0])
        for prefix in options["strip_output_prefix_templates"]:
            prefix = fill(prefix, source_lang, target_lang)
            if output.startswith(prefix):
                output = output[len(prefix):]
        print(f"{source_lang}->{target_lang}: {sentence!r} => {output!r}")
        assert output.strip() and output.strip() != sentence
