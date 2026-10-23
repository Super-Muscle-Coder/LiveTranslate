"""P6-P8: manifest, zip (một thư mục gốc, tên mục, tái lập), kiểm lại sau khi đóng."""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

from bp_support import (FakeConverter, asr_order, make_stack, mt_order, sub, vad_order, zip_manifest, zip_names)
from workflows.build_pack.adapters import ZipArchiver, ZipInspector

MANIFEST_KEYS = [
    "manifest_version", "pack_id", "version", "kind", "languages", "directions", "engine_type", "commit_mode",
    "needs_punctuation", "min_tier", "recommended_threads", "min_engine_version", "files", "license",
    "glossary_file",
]


def build(order, **stack):
    _, router, _ = make_stack(**stack)
    return router.build_cli(order)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---- P6 manifest
def test_manifest_has_fifteen_keys_in_contract_order_and_order_values(tmp_path):
    order = asr_order(tmp_path)
    label, body = build(order)
    assert label == 200, body
    manifest = zip_manifest(body["zip_path"])
    assert list(manifest) == MANIFEST_KEYS
    assert manifest["manifest_version"] == 1
    for key in ("pack_id", "version", "kind", "languages", "directions", "engine_type", "commit_mode",
                "needs_punctuation", "min_tier", "recommended_threads", "min_engine_version"):
        assert manifest[key] == order[key], key
    assert list(manifest["license"]) == ["name", "attribution_text", "license_text_file", "upstream_url",
                                         "upstream_revision"]
    assert manifest["license"]["license_text_file"] == "LICENSE.txt"
    assert manifest["license"]["name"] == order["license"]["name"]


def test_manifest_files_are_sorted_hashed_from_the_zip_content_and_exclude_the_manifest(tmp_path):
    label, body = build(asr_order(tmp_path))
    assert label == 200
    manifest = zip_manifest(body["zip_path"])
    paths = [f["path"] for f in manifest["files"]]
    assert paths == sorted(paths)
    assert "manifest.json" not in paths
    assert sorted(paths) == ["LICENSE.txt", "decoder.onnx", "encoder.onnx", "joiner.onnx", "tokens.txt"]
    with zipfile.ZipFile(body["zip_path"]) as archive:
        for entry in manifest["files"]:
            data = archive.read("demo-asr-1.0.0/" + entry["path"])
            assert list(entry) == ["path", "sha256", "size_bytes"]
            assert (entry["sha256"], entry["size_bytes"]) == (sha(data), len(data))
            assert re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])


def test_manifest_is_utf8_without_bom_and_indented(tmp_path):
    label, body = build(vad_order(tmp_path))
    with zipfile.ZipFile(body["zip_path"]) as archive:
        raw = archive.read("demo-pack-1.0.0/manifest.json")
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert raw.decode("utf-8").startswith('{\n  "manifest_version": 1,\n')
    assert raw.endswith(b"}\n")


def test_non_ascii_attribution_is_written_unescaped(tmp_path):
    order = vad_order(tmp_path)
    order["license"]["attribution_text"] = "Tác giả: Nguyễn Văn A"
    label, body = build(order)
    with zipfile.ZipFile(body["zip_path"]) as archive:
        assert "Nguyễn Văn A" in archive.read("demo-pack-1.0.0/manifest.json").decode("utf-8")


# ---- P7 zip
def test_zip_has_one_root_directory_forward_slashes_and_no_directory_entries(tmp_path):
    label, body = build(mt_order(tmp_path))
    assert label == 200
    names = zip_names(body["zip_path"])
    assert names == sorted(names)
    assert all(n.startswith("demo-mt-1.0.0/") and "\\" not in n and not n.endswith("/") for n in names)
    assert "demo-mt-1.0.0/manifest.json" in names


def test_zip_path_and_archive_fields(tmp_path):
    label, body = build(vad_order(tmp_path))
    assert list(body) == ["zip_path", "pack_id", "version", "sha256", "size_bytes"]
    zip_path = Path(body["zip_path"])
    assert zip_path == tmp_path / "out" / "demo-pack-1.0.0.zip"
    raw = zip_path.read_bytes()
    assert (body["pack_id"], body["version"]) == ("demo-pack", "1.0.0")
    assert (body["sha256"], body["size_bytes"]) == (sha(raw), len(raw))


def test_model_files_are_stored_text_files_deflated_and_timestamps_fixed(tmp_path):
    label, body = build(asr_order(tmp_path))
    with zipfile.ZipFile(body["zip_path"]) as archive:
        kinds = {i.filename.rsplit("/", 1)[1]: i.compress_type for i in archive.infolist()}
        stamps = {i.date_time for i in archive.infolist()}
    assert kinds["encoder.onnx"] == zipfile.ZIP_STORED
    assert kinds["tokens.txt"] == zipfile.ZIP_DEFLATED
    assert kinds["manifest.json"] == zipfile.ZIP_DEFLATED
    assert stamps == {(1980, 1, 1, 0, 0, 0)}


def test_two_builds_from_the_same_sources_give_the_same_zip_hash(tmp_path):
    first = build(mt_order(tmp_path))[1]
    Path(first["zip_path"]).unlink()
    second = build(mt_order(tmp_path))[1]
    assert first["sha256"] == second["sha256"]
    other_dir = build(mt_order(tmp_path, output_dir=str(tmp_path / "elsewhere")))[1]
    assert other_dir["sha256"] == first["sha256"]


def test_existing_zip_of_the_same_name_is_overwritten(tmp_path):
    order = vad_order(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    (out / "demo-pack-1.0.0.zip").write_bytes(b"old")
    label, body = build(order)
    assert label == 200
    assert zipfile.is_zipfile(body["zip_path"])


def test_build_does_not_modify_sources(tmp_path):
    order = asr_order(tmp_path)
    source = Path(order["source_dir"])
    before = {p.name: p.read_bytes() for p in source.rglob("*") if p.is_file()}
    build(order)
    assert before == {p.name: p.read_bytes() for p in source.rglob("*") if p.is_file()}


def test_different_version_gives_a_different_root_and_file(tmp_path):
    a = build(vad_order(tmp_path, version="1.0.0"))[1]
    b = build(vad_order(tmp_path, version="1.0.1"))[1]
    assert a["zip_path"] != b["zip_path"]
    assert zip_names(b["zip_path"])[0].startswith("demo-pack-1.0.1/")


# ---- P8 kiểm lại sau khi đóng
class CorruptingArchiver(ZipArchiver):
    """Sửa một byte của một tệp nguồn sau khi manifest đã băm, ngay trước khi đóng zip."""

    def write(self, zip_path, entries, timestamp):
        victim = next(e.source_path for e in entries if e.arcname.endswith("/silero_vad.onnx"))
        data = bytearray(Path(victim).read_bytes())
        data[0] ^= 0xFF
        Path(victim).write_bytes(bytes(data))
        super().write(zip_path, entries, timestamp)


class BackslashArchiver(ZipArchiver):
    """zipfile đổi '\' thành '/' khi tạo mục trên Windows; ở đây thay byte cùng độ dài sau khi ghi để có zip xấu."""

    def write(self, zip_path, entries, timestamp):
        super().write(zip_path, entries, timestamp)
        raw = Path(zip_path).read_bytes()
        Path(zip_path).write_bytes(raw.replace(b"demo-pack-1.0.0/", b"demo-pack-1.0.0\\"))


class ExtraEntryArchiver(ZipArchiver):
    def write(self, zip_path, entries, timestamp):
        super().write(zip_path, entries, timestamp)
        with zipfile.ZipFile(zip_path, "a") as archive:
            archive.writestr("demo-pack-1.0.0/extra.txt", b"x")


class WrongRootArchiver(ZipArchiver):
    def write(self, zip_path, entries, timestamp):
        from dataclasses import replace

        super().write(zip_path, [replace(e, arcname="other-root/" + e.arcname.split("/", 1)[1]) for e in entries],
                      timestamp)


def assert_failed_and_clean(tmp_path, label, body):
    assert (label, body["code"]) == (500, "ERR_INTERNAL"), body
    out = tmp_path / "out"
    assert not list(out.glob("*.zip")) and not any(out.iterdir())


def test_file_changed_after_hashing_is_caught_and_no_zip_is_left(tmp_path):
    label, body = build(vad_order(tmp_path), archiver=CorruptingArchiver())
    assert_failed_and_clean(tmp_path, label, body)
    assert "silero_vad.onnx" in body["details"]


def test_backslash_entry_names_are_caught(tmp_path):
    label, body = build(vad_order(tmp_path), archiver=BackslashArchiver())
    assert_failed_and_clean(tmp_path, label, body)


def test_extra_zip_entry_is_caught(tmp_path):
    label, body = build(vad_order(tmp_path), archiver=ExtraEntryArchiver())
    assert_failed_and_clean(tmp_path, label, body)


def test_wrong_root_directory_is_caught(tmp_path):
    label, body = build(vad_order(tmp_path), archiver=WrongRootArchiver())
    assert_failed_and_clean(tmp_path, label, body)


def test_failed_verification_keeps_an_existing_good_zip(tmp_path):
    good = build(vad_order(tmp_path))[1]
    before = Path(good["zip_path"]).read_bytes()
    label, body = build(vad_order(tmp_path), archiver=CorruptingArchiver())
    assert label == 500
    assert Path(good["zip_path"]).read_bytes() == before


def test_manifest_inside_zip_must_equal_the_one_built(tmp_path):
    class TamperedInspector(ZipInspector):
        def read_member(self, zip_path, name):
            data = json.loads(super().read_member(zip_path, name).decode("utf-8"))
            data["recommended_threads"] += 1
            return json.dumps(data).encode("utf-8")

    label, body = build(vad_order(tmp_path), inspector=TamperedInspector())
    assert_failed_and_clean(tmp_path, label, body)


def test_unexpected_exception_is_500_internal(tmp_path):
    class Exploding(ZipArchiver):
        def write(self, zip_path, entries, timestamp):
            raise RuntimeError("disk on fire")

    label, body = build(vad_order(tmp_path), archiver=Exploding())
    assert (label, body["code"]) == (500, "ERR_INTERNAL")
    assert "disk on fire" in body["message"]


def test_converter_is_not_used_for_non_translation_packs(tmp_path):
    converter = FakeConverter()
    assert build(asr_order(tmp_path), converter=converter)[0] == 200
    assert converter.calls == []
    assert build(mt_order(sub(tmp_path, "m")), converter=converter)[0] == 200
    assert len(converter.calls) == 1
