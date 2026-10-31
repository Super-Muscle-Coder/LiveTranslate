"""Ct2Translator.load nạp SentencePiece bằng bytes (E-009f): sentencepiece trên Windows không mở được đường dẫn có dấu."""
from __future__ import annotations

import json
import os
import sys
import zipfile
from pathlib import Path

import pytest

from tt_support import REQUIRED
from workflows.translate_text import adapters
from workflows.translate_text.adapters import Ct2Translator
from workflows.translate_text.entities import PackInvalid

SOURCE_BYTES = b"source-model-bytes"
TARGET_BYTES = b"target-model-bytes"


class FakeSpm:
    calls: list[dict] = []
    raise_on_load: Exception | None = None

    class SentencePieceProcessor:
        def __init__(self, **kwargs):
            if FakeSpm.raise_on_load is not None:
                raise FakeSpm.raise_on_load
            FakeSpm.calls.append(kwargs)


class FakeCt2:
    class Translator:
        def __init__(self, path, **kwargs):
            self.path = path


@pytest.fixture
def pack_dir(tmp_path, monkeypatch):
    FakeSpm.calls = []
    FakeSpm.raise_on_load = None
    monkeypatch.setattr(adapters, "_sentencepiece", lambda: FakeSpm)
    monkeypatch.setattr(adapters, "_ctranslate2", lambda: FakeCt2)
    d = tmp_path / "Thư mục thử nghiệm có dấu"
    d.mkdir()
    (d / "source.spm").write_bytes(SOURCE_BYTES)
    (d / "target.spm").write_bytes(TARGET_BYTES)
    return d


def _info(d: Path):
    class Info:
        files_dir = str(d)
    return Info()


def load(d: Path):
    return Ct2Translator.load(_info(d), REQUIRED, 1, 1, 8)


def test_processors_receive_file_bytes_as_model_proto(pack_dir):
    load(pack_dir)
    assert FakeSpm.calls == [{"model_proto": SOURCE_BYTES}, {"model_proto": TARGET_BYTES}]


def test_unreadable_model_file_is_pack_invalid_without_full_path(pack_dir):
    (pack_dir / "target.spm").unlink()
    with pytest.raises(PackInvalid) as err:
        load(pack_dir)
    assert str(pack_dir) not in str(err.value) and "Thư mục" not in str(err.value)
    assert "target" in str(err.value)


def test_library_rejecting_content_is_pack_invalid(pack_dir):
    FakeSpm.raise_on_load = RuntimeError("bad proto")
    with pytest.raises(PackInvalid) as err:
        load(pack_dir)
    assert "RuntimeError" in str(err.value) and str(pack_dir) not in str(err.value)


PACKS_DIR = os.environ.get("LT_PACKS_DIR")
PACK_ZIP = "mt-envit5-1.0.0.zip"


@pytest.mark.models
@pytest.mark.skipif(sys.platform != "win32", reason="accented-path failure is Windows-only")
@pytest.mark.skipif(not PACKS_DIR or not (Path(PACKS_DIR or ".") / PACK_ZIP).is_file(),
                    reason=f"set LT_PACKS_DIR to the folder that holds {PACK_ZIP}")
@pytest.mark.parametrize("source,target", [("vi", "en"), ("en", "vi")])
def test_real_pack_under_accented_path_translates(tmp_path, source, target):
    from test_translate_text_real_models import EN_SENTENCES, VI_SENTENCES, Real, hop

    root = tmp_path / "Thư mục thử nghiệm có dấu"
    root.mkdir()
    with zipfile.ZipFile(Path(PACKS_DIR) / PACK_ZIP) as archive:
        archive.extractall(root)
    (files_dir,) = [p for p in root.iterdir() if p.is_dir()]
    manifest = json.loads((files_dir / "manifest.json").read_text(encoding="utf-8"))
    keys = ("pack_id", "version", "kind", "engine_type", "directions", "languages", "commit_mode",
            "needs_punctuation", "recommended_threads", "glossary_file")
    info = {**{k: manifest[k] for k in keys}, "files_dir": str(files_dir)}
    direction = {"source_lang": source, "target_lang": target}
    real = Real()
    assert real.begin([hop(direction, info)]) == (200, None)
    code, body = real.say((VI_SENTENCES if source == "vi" else EN_SENTENCES)[0])
    assert code == 200 and body["text"].strip()
    real.end()
