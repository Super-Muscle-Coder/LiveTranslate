"""Dựng nguồn giả, lệnh giả và dịch vụ build_pack cho test (không cần mô hình thật)."""
from __future__ import annotations

import copy
import json
import tomllib
import zipfile
from pathlib import Path

from workflows.build_pack.adapters import BuildFiles, Ct2Converter, ZipArchiver, ZipInspector
from workflows.build_pack.entities import BuildPackConfig
from workflows.build_pack.routers import BuildPackRouter
from workflows.build_pack.services import BuildPackService

BENCH_DIR = Path(__file__).resolve().parents[2]

OPTIONS_JSON = {"source_prefix_template": "{source_lang}: ",
                "strip_output_prefix_templates": ["{source_lang}: ", "{target_lang}: "]}
LICENSE_TEXT = b"Test license text.\n"
GLOSSARY = [{"direction": {"source_lang": "en", "target_lang": "vi"},
             "entries": [{"source_term": "alpha", "target_term": "beta"}]}]


def load_config() -> BuildPackConfig:
    with open(BENCH_DIR / "workflows" / "build_pack" / "configs.toml", "rb") as f:
        raw = tomllib.load(f)
    with open(BENCH_DIR / "configs" / "shared_values.toml", "rb") as f:
        layouts = tomllib.load(f)["pack_file_layouts"]
    return BuildPackConfig.from_toml(raw, layouts)


class FakeConverter(Ct2Converter):
    """Thay tiến trình chuyển đổi thật: ghi ba tệp CTranslate2 giả và nhớ lần gọi."""

    def __init__(self, fail: bool = False, vocabulary: tuple[str, ...] = ("shared_vocabulary.json",)) -> None:
        super().__init__("unused", "unused")
        self.calls: list[tuple] = []
        self._fail = fail
        self._vocabulary = vocabulary

    def convert(self, module, source_dir, destination_dir, quantization, tokenizer_file, timeout_seconds):
        from workflows.build_pack.entities import ConversionFailed

        self.calls.append((module, Path(source_dir).name, quantization, tokenizer_file))
        if self._fail:
            raise ConversionFailed("boom")
        dest = Path(destination_dir)
        dest.mkdir(parents=True)
        (dest / "model.bin").write_bytes(b"fake-ct2-model" * 50)
        (dest / "config.json").write_bytes(b'{"x": 1}')
        for name in self._vocabulary:
            (dest / name).write_bytes(b'["a", "b"]')


def make_stack(converter=None, archiver=None, inspector=None, files=None):
    config = load_config()
    service = BuildPackService(config, files or BuildFiles(), archiver or ZipArchiver(),
                               inspector or ZipInspector(), converter or FakeConverter())
    return service, BuildPackRouter(service, config), config


def write_license(tmp: Path, name: str = "LICENSE.txt") -> Path:
    path = tmp / "licenses" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(LICENSE_TEXT)
    return path


def make_vad_source(tmp: Path) -> Path:
    src = tmp / "src_vad"
    src.mkdir(parents=True, exist_ok=True)
    (src / "silero_vad_v5.onnx").write_bytes(b"vad-model" * 30)
    return src


def make_sherpa_source(tmp: Path, *, both_encoder_variants: bool = True, tokens: bool = True) -> Path:
    src = tmp / "src_asr"
    (src / "test_wavs").mkdir(parents=True, exist_ok=True)
    (src / "test_wavs" / "0.wav").write_bytes(b"RIFF")
    (src / "encoder-e12.int8.onnx").write_bytes(b"encoder-int8" * 10)
    if both_encoder_variants:
        (src / "encoder-e12.onnx").write_bytes(b"encoder-fp32" * 10)
    (src / "decoder-e12.onnx").write_bytes(b"decoder-plain" * 10)
    (src / "joiner-e12.int8.onnx").write_bytes(b"joiner-int8" * 10)
    (src / "joiner-e12.onnx").write_bytes(b"joiner-fp32" * 10)
    (src / "bpe.model").write_bytes(b"bpe")
    (src / "README.md").write_bytes(b"readme")
    if tokens:
        (src / "tokens.txt").write_bytes(b"<blk> 0\n")
    return src


def make_hf_source(tmp: Path, *, spm: str = "single", options: object = OPTIONS_JSON) -> Path:
    """Nguồn dịch: thư mục HF giả (cho convert_from='ctranslate2_from_hf') hoặc CT2 giả (convert_from='none')."""
    src = tmp / "src_mt"
    src.mkdir(parents=True, exist_ok=True)
    (src / "pytorch_model.bin").write_bytes(b"torch-weights")
    if spm == "single":
        (src / "spiece.model").write_bytes(b"spm-shared")
    elif spm == "pair":
        (src / "source.spm").write_bytes(b"spm-src")
        (src / "target.spm").write_bytes(b"spm-tgt")
    elif spm == "half":
        (src / "source.spm").write_bytes(b"spm-src")
    if options is not None:
        (src / "ct2_options.json").write_text(json.dumps(options), encoding="utf-8")
    return src


def make_ct2_source(tmp: Path, vocabulary: tuple[str, ...] = ("shared_vocabulary.json",), **kw) -> Path:
    src = make_hf_source(tmp, **kw)
    (src / "model.bin").write_bytes(b"ct2-model" * 20)
    (src / "config.json").write_bytes(b"{}")
    for name in vocabulary:
        (src / name).write_bytes(b"[]")
    return src


LICENSE_FIELDS = {"name": "Test-License", "attribution_text": "Made for tests", "license_text_file": "",
                  "upstream_url": "https://example.invalid/x", "upstream_revision": "r1"}


def base_order(tmp: Path, **over) -> dict:
    order = {
        "source_dir": str(tmp / "src"), "output_dir": str(tmp / "out"), "pack_id": "demo-pack", "version": "1.0.0",
        "kind": "vad", "languages": [], "directions": [], "engine_type": "silero_vad", "commit_mode": None,
        "needs_punctuation": False, "min_tier": "minimum", "recommended_threads": 1, "min_engine_version": "0.1.0",
        "license": dict(LICENSE_FIELDS, license_text_file=str(write_license(tmp))),
        "glossary_source_file": None, "convert_from": "none", "quantization": "none",
    }
    order.update(over)
    return order


def vad_order(tmp: Path, **over) -> dict:
    fields = dict(source_dir=str(make_vad_source(tmp)))
    fields.update(over)
    return base_order(tmp, **fields)


def asr_order(tmp: Path, **over) -> dict:
    fields = dict(pack_id="demo-asr", kind="asr", languages=["vi"], engine_type="sherpa_offline_transducer",
                  commit_mode="segment_redecode", quantization="int8", source_dir=str(make_sherpa_source(tmp)))
    fields.update(over)
    return base_order(tmp, **fields)


def mt_order(tmp: Path, *, convert: bool = True, **over) -> dict:
    src = make_hf_source(tmp) if convert else make_ct2_source(tmp)
    fields = dict(pack_id="demo-mt", kind="mt", languages=["en", "vi"], engine_type="ct2_seq2seq",
                  directions=[{"source_lang": "en", "target_lang": "vi"}, {"source_lang": "vi", "target_lang": "en"}],
                  source_dir=str(src), convert_from="ctranslate2_from_hf" if convert else "none",
                  quantization="int8")
    fields.update(over)
    return base_order(tmp, **fields)


def clone(order: dict) -> dict:
    return copy.deepcopy(order)


def zip_names(path: str) -> list[str]:
    with zipfile.ZipFile(path) as archive:
        return [i.filename for i in archive.infolist()]


def zip_manifest(path: str) -> dict:
    with zipfile.ZipFile(path) as archive:
        (name,) = [i.filename for i in archive.infolist() if i.filename.endswith("/manifest.json")]
        return json.loads(archive.read(name).decode("utf-8"))


def sub(tmp: Path, name: str) -> Path:
    path = tmp / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def make_punct_source(tmp: Path, *, notice: bool = True) -> Path:
    """Nguồn punct giả: bố cục kho HF (onnx/model_quantized.onnx + onnx/model.onnx, tokenizer.json, config.json)."""
    src = tmp / "src_punct"
    (src / "onnx").mkdir(parents=True, exist_ok=True)
    (src / "onnx" / "model_quantized.onnx").write_bytes(b"punct-int8" * 40)
    (src / "onnx" / "model.onnx").write_bytes(b"punct-fp32" * 40)
    (src / "tokenizer.json").write_bytes(b"{}")
    (src / "config.json").write_bytes(b'{"id2label": {}}')
    (src / "tokenizer_config.json").write_bytes(b"{}")
    if notice:
        (src / "NOTICE").write_bytes(b"notice")
    return src


def punct_order(tmp: Path, **over) -> dict:
    fields = dict(source_dir=str(make_punct_source(tmp)), kind="punct", languages=["vi", "en"],
                  engine_type="onnx_token_classifier")
    fields.update(over)
    return base_order(tmp, **fields)
