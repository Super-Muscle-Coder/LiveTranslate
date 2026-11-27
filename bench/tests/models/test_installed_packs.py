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

LAYOUTS = {
    "silero_vad": ["silero_vad.onnx"],
    "sherpa_offline_transducer": ["encoder.onnx", "decoder.onnx", "joiner.onnx", "tokens.txt"],
    "ct2_seq2seq": ["model.bin", "config.json", "source.spm", "target.spm", "ct2_options.json"],
    "onnx_token_classifier": ["model.onnx", "tokenizer.json", "config.json"],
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
    ("de", "en"): ["Guten Morgen, vielen Dank, dass Sie heute gekommen sind.",
                   "Der Bericht wird bis Ende der Woche fertig sein."],
    ("en", "de"): ["Good morning, everyone, and thank you for joining us today.",
                   "The report will be ready by the end of the week."],
    ("ru", "en"): ["Доброе утро, спасибо, что пришли сегодня.",
                   "Отчёт будет готов к концу недели."],
    ("en", "ru"): ["Good morning, everyone, and thank you for joining us today.",
                   "The report will be ready by the end of the week."],
}


def packs_dir() -> Path:
    return Path(os.environ["LT_PACKS_DIR"])


def installed_manifests() -> dict[str, dict]:
    """Gói mong đợi = mọi thư mục con của LT_PACKS_DIR có manifest.json (dữ liệu, không viết cứng). Không đặt biến thì rỗng."""
    raw = os.environ.get("LT_PACKS_DIR")
    if not raw or not Path(raw).is_dir():
        return {}
    found = {}
    for child in sorted(Path(raw).iterdir()):
        manifest_path = child / "manifest.json"
        if manifest_path.is_file():
            found[child.name] = json.loads(manifest_path.read_text(encoding="utf-8"))
    return found


MANIFESTS = installed_manifests()
RAW_PACKS_DIR = os.environ.get("LT_PACKS_DIR")
PACKS_DIR_CONFIGURED = bool(RAW_PACKS_DIR) and Path(RAW_PACKS_DIR).is_dir()
NOT_CONFIGURED_REASON = "models: đặt LT_PACKS_DIR=<thư mục packs của data-root, phải tồn tại> để chạy"
# Biến không đặt hoặc thư mục không có: một ca giữ chỗ bị bỏ qua với lý do rõ, thay vì "got empty parameter set".
# Biến đã trỏ tới thư mục có thật thì danh sách ca giữ nguyên (thư mục rỗng thì test đầu đỏ).
NOT_CONFIGURED_SKIP = pytest.mark.skip(reason=NOT_CONFIGURED_REASON)
TRANSLATION_CASES = [
    (pack_id, d["source_lang"], d["target_lang"])
    for pack_id, m in MANIFESTS.items()
    if m["engine_type"] == "ct2_seq2seq"
    for d in m["directions"]
    if (d["source_lang"], d["target_lang"]) in SAMPLES
]


@pytest.mark.skipif(not PACKS_DIR_CONFIGURED, reason=NOT_CONFIGURED_REASON)
def test_packs_dir_has_at_least_one_pack():
    assert MANIFESTS, "LT_PACKS_DIR không có thư mục gói nào (thiếu manifest.json)"


PACK_ID_PARAMS = list(MANIFESTS) if PACKS_DIR_CONFIGURED else [pytest.param("none", marks=NOT_CONFIGURED_SKIP)]


@pytest.mark.parametrize("pack_id", PACK_ID_PARAMS)
def test_pack_has_every_layout_file_and_every_hash_matches(pack_id):
    manifest = MANIFESTS[pack_id]
    root = packs_dir() / pack_id
    assert manifest["pack_id"] == pack_id
    listed = {f["path"]: f for f in manifest["files"]}
    assert set(LAYOUTS[manifest["engine_type"]]) <= set(listed)
    assert manifest["license"]["license_text_file"] in listed
    for path, entry in listed.items():
        data = (root / path).read_bytes()
        assert (hashlib.sha256(data).hexdigest(), len(data)) == (entry["sha256"], entry["size_bytes"]), path


def fill(template: str, source_lang: str, target_lang: str) -> str:
    return template.replace("{source_lang}", source_lang).replace("{target_lang}", target_lang)


TRANSLATION_PARAMS = TRANSLATION_CASES if PACKS_DIR_CONFIGURED else [pytest.param("none", "none", "none", marks=NOT_CONFIGURED_SKIP)]


@pytest.mark.parametrize("pack_id,source_lang,target_lang", TRANSLATION_PARAMS)
def test_translation_pack_translates_sample_sentences(pack_id, source_lang, target_lang):
    import ctranslate2
    import sentencepiece

    root = packs_dir() / pack_id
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
