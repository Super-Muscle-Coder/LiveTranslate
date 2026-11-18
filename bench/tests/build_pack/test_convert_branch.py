"""D-2: convert_ct2 chọn đường chuyển đổi theo `model_type`: Marian dùng bộ chuyển chuẩn (từ vựng vocab.json), T5 dùng shim."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest

from workflows.build_pack import convert_ct2


def write_config(directory: Path, model_type: str | None) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    config = {} if model_type is None else {"model_type": model_type}
    (directory / "config.json").write_text(json.dumps(config), encoding="utf-8")
    return directory


class FakeCtranslate2:
    """ctranslate2 giả: ghi lại AutoTokenizer mà bộ chuyển thấy lúc chạy."""

    def __init__(self, transformers_module) -> None:
        self.tokenizer_seen: list[object] = []
        self.sources: list[str] = []
        outer = self

        class TransformersConverter:
            def __init__(self, source, copy_files=None):
                outer.sources.append(source)

            def convert(self, destination, quantization=None, force=False):
                outer.tokenizer_seen.append(transformers_module.AutoTokenizer)

        self.converters = types.SimpleNamespace(TransformersConverter=TransformersConverter)


@pytest.fixture
def fakes(monkeypatch):
    original = object()
    transformers_module = types.SimpleNamespace(AutoTokenizer=original)
    ct2 = FakeCtranslate2(transformers_module)
    monkeypatch.setitem(sys.modules, "transformers", transformers_module)
    monkeypatch.setitem(sys.modules, "ctranslate2", ct2)
    return types.SimpleNamespace(original=original, ct2=ct2, transformers=transformers_module)


def test_read_model_type(tmp_path):
    assert convert_ct2.read_model_type(write_config(tmp_path / "a", "marian")) == "marian"
    assert convert_ct2.read_model_type(write_config(tmp_path / "b", "t5")) == "t5"
    assert convert_ct2.read_model_type(write_config(tmp_path / "c", None)) == ""
    assert convert_ct2.read_model_type(tmp_path / "missing") == ""
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "config.json").write_text("not json", encoding="utf-8")
    assert convert_ct2.read_model_type(tmp_path / "bad") == ""


def test_marian_uses_standard_converter_without_shim(tmp_path, fakes):
    source = write_config(tmp_path / "marian", "marian")
    convert_ct2.convert(source, tmp_path / "out", "int8", "spiece.model")
    assert fakes.ct2.sources == [str(source)]
    assert fakes.ct2.tokenizer_seen == [fakes.original]  # AutoTokenizer thật còn nguyên: không có shim
    assert fakes.transformers.AutoTokenizer is fakes.original


@pytest.mark.parametrize("model_type", ["t5", None])
def test_t5_and_unknown_keep_the_shim_path(tmp_path, fakes, model_type):
    source = write_config(tmp_path / "t5", model_type)
    convert_ct2.convert(source, tmp_path / "out", "int8", "spiece.model")
    (seen,) = fakes.ct2.tokenizer_seen
    assert seen is not fakes.original  # đã thay bằng ShimAutoTokenizer
    assert seen.__name__ == "ShimAutoTokenizer"


def test_dispatch_calls_exactly_one_branch(tmp_path, monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(convert_ct2, "convert_marian", lambda *a: calls.append("marian"))
    monkeypatch.setattr(convert_ct2, "convert_with_shim", lambda *a: calls.append("shim"))
    convert_ct2.convert(write_config(tmp_path / "m", "marian"), tmp_path / "o", "int8", "x")
    convert_ct2.convert(write_config(tmp_path / "t", "t5"), tmp_path / "o", "int8", "x")
    assert calls == ["marian", "shim"]


def test_main_passes_through_to_convert(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(convert_ct2, "convert", lambda *a: seen.append(a))
    assert convert_ct2.main([str(tmp_path / "s"), str(tmp_path / "d"), "none", "spiece.model"]) == 0
    assert seen == [(tmp_path / "s", tmp_path / "d", "none", "spiece.model")]
