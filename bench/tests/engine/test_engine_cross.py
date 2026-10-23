"""Test chéo: gói do build_pack dựng phải được CHÍNH manage_packs của engine nhận (tiến trình con engine\\.venv)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BENCH_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BENCH_DIR / "tests" / "build_pack"))

from bp_support import asr_order, make_stack, mt_order, vad_order  # noqa: E402

pytestmark = pytest.mark.engine

ENGINE_DIR = BENCH_DIR.parent / "engine"
ENGINE_PYTHON = ENGINE_DIR / ".venv" / "Scripts" / "python.exe"


def import_pack(data_root: Path, decoy: Path, archive: str) -> tuple[int, dict, str]:
    env = dict(os.environ)
    env["LOCALAPPDATA"] = str(decoy)
    env.pop("PYTHONPATH", None)
    result = subprocess.run(
        [str(ENGINE_PYTHON), str(ENGINE_DIR / "main.py"), "--mode", "cli", "--data-root", str(data_root),
         "import-pack", "--archive_path", archive],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=120,
    )
    lines = result.stdout.splitlines()
    assert len(lines) == 1, (result.stdout, result.stderr)
    return result.returncode, json.loads(lines[0]), result.stderr


@pytest.fixture
def decoy(tmp_path):
    path = tmp_path / "decoy_localappdata"
    path.mkdir()
    return path


def build(order):
    _, router, _ = make_stack()
    label, body = router.build_cli(order)
    assert label == 200, body
    return body


def test_engine_python_exists():
    assert ENGINE_PYTHON.is_file(), "cần engine\\.venv (xem engine/README hoặc CLAUDE.md mục 2)"


@pytest.mark.parametrize("make_order,files", [(vad_order, 2), (asr_order, 5), (mt_order, 7)])
def test_engine_imports_every_kind_of_pack(tmp_path, decoy, make_order, files):
    archive = build(make_order(tmp_path))
    code, body, stderr = import_pack(tmp_path / "data_root", decoy, archive["zip_path"])
    assert code == 0, (body, stderr)
    assert body["pack_id"] == archive["pack_id"] and body["version"] == archive["version"]
    assert body["replaced_version"] is None
    assert body["files_verified"] == files
    installed = tmp_path / "data_root" / "packs" / archive["pack_id"]
    assert (installed / "manifest.json").is_file()


def test_engine_imports_a_pack_with_a_glossary(tmp_path, decoy):
    glossary = tmp_path / "terms.json"
    glossary.write_text(json.dumps([{"direction": {"source_lang": "en", "target_lang": "vi"}, "entries": []}]),
                        encoding="utf-8")
    archive = build(mt_order(tmp_path, glossary_source_file=str(glossary)))
    code, body, stderr = import_pack(tmp_path / "data_root", decoy, archive["zip_path"])
    assert code == 0, (body, stderr)
    assert body["files_verified"] == 8


def test_engine_imports_the_same_pack_twice_as_a_replacement(tmp_path, decoy):
    archive = build(vad_order(tmp_path))
    assert import_pack(tmp_path / "data_root", decoy, archive["zip_path"])[0] == 0
    code, body, _ = import_pack(tmp_path / "data_root", decoy, archive["zip_path"])
    assert (code, body["replaced_version"]) == (0, "1.0.0")


def test_engine_rejects_a_zip_whose_manifest_has_an_extra_key(tmp_path, decoy):
    """Chốt chặn của phép cắn 5: nếu manifest có khóa thừa, engine từ chối và test này bắt được."""
    import zipfile

    archive = build(vad_order(tmp_path))
    tampered = tmp_path / "tampered" / "demo-pack-1.0.0.zip"
    tampered.parent.mkdir()
    with zipfile.ZipFile(archive["zip_path"]) as source, zipfile.ZipFile(tampered, "w") as target:
        for info in source.infolist():
            data = source.read(info)
            if info.filename.endswith("manifest.json"):
                manifest = json.loads(data)
                manifest["surplus"] = 1
                data = json.dumps(manifest).encode("utf-8")
            target.writestr(info.filename, data)
    code, body, _ = import_pack(tmp_path / "data_root", decoy, str(tampered))
    assert code != 0 and body["code"] == "ERR_PACK_INVALID"
