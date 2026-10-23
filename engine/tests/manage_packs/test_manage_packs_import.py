from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

from mp_support import (
    SYMLINK_ATTR, make_manifest, make_pack, make_stack, staging_is_clean, tree, write_zip,
)
from workflows.manage_packs.adapters import PackFiles


class Raw:
    """Gói chỉ có đường dẫn zip (dùng cho zip dựng tay)."""

    def __init__(self, path: Path) -> None:
        self.path = path


def import_ok(router, pack):
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 200, body
    return body


def assert_rejected(router, packs_dir, pack, code="ERR_PACK_INVALID", label=422, order=None):
    before = tree(packs_dir)
    got_label, body = router.import_pack_http(order or {"archive_path": str(pack.path)})
    assert (got_label, body["code"]) == (label, code), body
    assert list(body) == ["code", "message", "details"]
    assert tree(packs_dir) == before
    assert staging_is_clean(packs_dir)
    return body


# ----------------------------------------------------------------------------- nhập hợp lệ
def test_import_valid_by_path(router, packs_dir, tmp_path, events):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    assert import_ok(router, pack) == {"pack_id": "vad-a", "version": "1.0.0", "replaced_version": None,
                                       "files_verified": 3}
    installed = packs_dir / "vad-a"
    assert (installed / "manifest.json").is_file()
    assert (installed / "model.bin").read_bytes() == pack.contents["model.bin"]
    assert (installed / "sub" / "extra.dat").read_bytes() == b"extra"
    assert not (packs_dir / "vad-a-1.0.0").exists()
    assert staging_is_clean(packs_dir)
    assert events.names() == ["pack_imported"]
    stage, _, fields = events.items[0]
    assert stage == "pack" and fields["detail"] == "vad-a@1.0.0" and fields["value_ms"] >= 0


def test_import_valid_by_upload(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-u", "2.1", "vad")
    label, body = router.import_pack_upload({"file_name": "Whatever.ZIP", "content": pack.path.read_bytes()})
    assert (label, body["pack_id"], body["version"]) == (200, "vad-u", "2.1")
    assert (packs_dir / "vad-u" / "model.bin").is_file()
    assert staging_is_clean(packs_dir)


def test_import_replaces_older_version(router, packs_dir, tmp_path):
    import_ok(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    newer = make_pack(tmp_path, "vad-a", "1.1.0", "vad", contents={"m2.bin": b"new", "LICENSE.txt": b"l"})
    body = import_ok(router, newer)
    assert body["replaced_version"] == "1.0.0"
    assert not (packs_dir / "vad-a" / "model.bin").exists()
    assert (packs_dir / "vad-a" / "m2.bin").read_bytes() == b"new"
    assert staging_is_clean(packs_dir)


def test_import_same_or_lower_version_is_allowed(router, tmp_path):
    import_ok(router, make_pack(tmp_path, "vad-a", "2.0.0", "vad"))
    assert import_ok(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))["replaced_version"] == "2.0.0"
    assert import_ok(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))["replaced_version"] == "1.0.0"


def test_imported_pack_is_ok_in_this_process(router, tmp_path):
    import_ok(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    (item,) = router.list_installed_http()[1]
    assert item["integrity"] == "ok"


# ----------------------------------------------------------------------------- 400, 404
@pytest.mark.parametrize("order", [
    {}, {"archive_path": "x", "extra": 1}, {"path": "x"}, {"archive_path": ""}, {"archive_path": "  "},
    {"archive_path": 5}, {"archive_path": None}, "x", None, ["a"],
])
def test_import_order_validation(router, order):
    label, body = router.import_pack_http(order)
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert router.import_pack_cli(order)[0] == 400


def test_missing_archive_is_404(router, tmp_path):
    label, body = router.import_pack_http({"archive_path": str(tmp_path / "nope.zip")})
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")
    assert str(tmp_path) not in json.dumps(body)
    label, _ = router.import_pack_http({"archive_path": str(tmp_path)})
    assert label == 404


@pytest.mark.parametrize("upload", [
    {}, {"file_name": "a.zip"}, {"file_name": "a.zip", "content": b"x", "extra": 1},
    {"file_name": "", "content": b"x"}, {"file_name": "a/b.zip", "content": b"x"},
    {"file_name": "a\\b.zip", "content": b"x"}, {"file_name": "a.txt", "content": b"x"},
    {"file_name": "a.zip", "content": b""}, {"file_name": "a.zip", "content": "text"},
    {"file_name": 3, "content": b"x"}, None,
])
def test_upload_validation(router, packs_dir, upload):
    label, body = router.import_pack_upload(upload)
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert staging_is_clean(packs_dir)


# ----------------------------------------------------------------------------- 422: không phải zip, cấu trúc
def test_not_a_zip(router, packs_dir, tmp_path):
    bad = tmp_path / "bad.zip"
    bad.write_bytes(b"this is not a zip")
    assert_rejected(router, packs_dir, Raw(bad))
    label, body = router.import_pack_upload({"file_name": "bad.zip", "content": b"not a zip either"})
    assert (label, body["code"]) == (422, "ERR_PACK_INVALID")
    assert staging_is_clean(packs_dir)


def test_empty_zip(router, packs_dir, tmp_path):
    path = tmp_path / "empty.zip"
    zipfile.ZipFile(path, "w").close()
    assert_rejected(router, packs_dir, Raw(path))


@pytest.mark.parametrize("root", ["", "wrong-name", "vad-a-9.9.9", "other"])
def test_root_directory_must_match_pack_id_and_version(router, packs_dir, tmp_path, root):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", root=root)
    assert_rejected(router, packs_dir, pack)


def test_two_root_directories(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", extra=[("another-root/file.txt", b"x")])
    assert_rejected(router, packs_dir, pack)


def test_entry_outside_the_root(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", extra=[("stray.txt", b"x")])
    assert_rejected(router, packs_dir, pack)


def test_manifest_in_wrong_place(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    moved = tmp_path / "moved.zip"
    with zipfile.ZipFile(pack.path) as src, zipfile.ZipFile(moved, "w") as dst:
        for info in src.infolist():
            name = info.filename.replace("vad-a-1.0.0/manifest.json", "vad-a-1.0.0/sub/manifest.json")
            dst.writestr(name, src.read(info.filename))
    assert_rejected(router, packs_dir, Raw(moved))


def test_missing_manifest(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    stripped = tmp_path / "nomanifest.zip"
    with zipfile.ZipFile(pack.path) as src, zipfile.ZipFile(stripped, "w") as dst:
        for info in src.infolist():
            if not info.filename.endswith("manifest.json"):
                dst.writestr(info.filename, src.read(info.filename))
    assert_rejected(router, packs_dir, Raw(stripped))


# ----------------------------------------------------------------------------- 422: nội dung
def test_wrong_hash_one_byte(router, packs_dir, tmp_path, events):
    data = bytearray(make_pack(tmp_path, "z", kind="vad").contents["model.bin"])
    data[0] ^= 1
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", tamper={"model.bin": bytes(data)})
    body = assert_rejected(router, packs_dir, pack)
    assert "SHA-256" in body["message"]
    assert events.names() == ["pack_rejected"]
    assert events.items[0][2]["detail"] == "ERR_PACK_INVALID vad-a"


def test_wrong_size_in_manifest(router, packs_dir, tmp_path):
    def mutate(m):
        m["files"][0]["size_bytes"] += 1

    assert_rejected(router, packs_dir, make_pack(tmp_path, "vad-a", "1.0.0", "vad", mutate=mutate))


def test_missing_file_in_zip(router, packs_dir, tmp_path):
    assert_rejected(router, packs_dir, make_pack(tmp_path, "vad-a", "1.0.0", "vad", omit=("sub/extra.dat",)))


def test_extra_file_in_zip(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", extra=[("vad-a-1.0.0/surplus.bin", b"x")])
    assert_rejected(router, packs_dir, pack)


def test_license_file_must_be_listed_in_files(router, packs_dir, tmp_path):
    def mutate(m):
        m["files"] = [f for f in m["files"] if f["path"] != "LICENSE.txt"]

    assert_rejected(router, packs_dir, make_pack(tmp_path, "vad-a", "1.0.0", "vad", mutate=mutate))


def test_engine_too_old(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", min_engine_version="0.2.0")
    assert "older" in assert_rejected(router, packs_dir, pack)["message"]
    assert import_ok(router, make_pack(tmp_path, "vad-b", "1.0.0", "vad", min_engine_version="0.1"))


@pytest.mark.parametrize("pack_id", ["Bad_ID", ".hidden", "a b", "x" * 65, "con", "ends.", "", "a/b", "../x"])
def test_bad_pack_id(router, packs_dir, tmp_path, pack_id):
    contents = {"m.bin": b"1", "LICENSE.txt": b"l"}
    manifest = make_manifest(pack_id, "1.0.0", "vad", contents)
    path = tmp_path / "bad_id.zip"
    write_zip(path, manifest, contents, root=f"{pack_id}-1.0.0".replace("/", "_"))
    assert_rejected(router, packs_dir, Raw(path))


# ----------------------------------------------------------------------------- manifest sai hình dạng
def drop(key):
    return lambda m: m.pop(key)


def put(key, value):
    return lambda m: m.__setitem__(key, value)


MANIFEST_BREAKERS = {
    "missing key": drop("min_tier"),
    "extra key": put("surprise", 1),
    "missing license key": lambda m: m["license"].pop("upstream_url"),
    "extra license key": lambda m: m["license"].__setitem__("extra", "x"),
    "manifest_version": put("manifest_version", 2),
    "manifest_version bool": put("manifest_version", True),
    "kind enum": put("kind", "other"),
    "engine_type enum": put("engine_type", "other"),
    "kind/engine_type mismatch": put("engine_type", "ct2_seq2seq"),
    "min_tier enum": put("min_tier", "huge"),
    "commit_mode enum": put("commit_mode", "weird"),
    "vad with commit_mode": put("commit_mode", "streaming"),
    "vad with languages": put("languages", ["aa"]),
    "needs_punctuation type": put("needs_punctuation", "yes"),
    "recommended_threads zero": put("recommended_threads", 0),
    "recommended_threads type": put("recommended_threads", "2"),
    "min_engine_version text": put("min_engine_version", "abc"),
    "version type": put("version", 1),
    "version with slash": put("version", "1/0"),
    "files empty": put("files", []),
    "files not a list": put("files", {}),
    "file sha upper": lambda m: m["files"][0].__setitem__("sha256", m["files"][0]["sha256"].upper()),
    "file sha short": lambda m: m["files"][0].__setitem__("sha256", "ab"),
    "file size negative": lambda m: m["files"][0].__setitem__("size_bytes", -1),
    "file extra key": lambda m: m["files"][0].__setitem__("note", "x"),
    "file path dotdot": lambda m: m["files"][0].__setitem__("path", "../x"),
    "file path dup": lambda m: m["files"].append(dict(m["files"][0])),
    "file path case dup": lambda m: m["files"].append({**m["files"][0], "path": m["files"][0]["path"].upper()}),
    "file path vs dir": lambda m: m["files"].append({**m["files"][0], "path": "model.bin/inner"}),
    "file is manifest": lambda m: m["files"].append({**m["files"][0], "path": "manifest.json"}),
    "license name type": lambda m: m["license"].__setitem__("name", 3),
    "license attribution empty": lambda m: m["license"].__setitem__("attribution_text", ""),
    "license file empty": lambda m: m["license"].__setitem__("license_text_file", ""),
    "glossary not listed": put("glossary_file", "missing.json"),
    "glossary absolute": put("glossary_file", "/etc/x"),
}


@pytest.mark.parametrize("name", sorted(MANIFEST_BREAKERS))
def test_manifest_shape_violations(router, packs_dir, tmp_path, name):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", mutate=MANIFEST_BREAKERS[name])
    assert_rejected(router, packs_dir, pack)


@pytest.mark.parametrize("payload", [b"{not json", b"[1,2]", b"\xff\xfe"])
def test_manifest_not_json_or_not_object(router, packs_dir, tmp_path, payload):
    path = tmp_path / "m.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("vad-a-1.0.0/manifest.json", payload)
    assert_rejected(router, packs_dir, Raw(path))


def test_manifest_with_bom_is_accepted(router, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    bom = tmp_path / "bom.zip"
    with zipfile.ZipFile(pack.path) as src, zipfile.ZipFile(bom, "w") as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            dst.writestr(info.filename, b"\xef\xbb\xbf" + data if info.filename.endswith("manifest.json") else data)
    assert router.import_pack_http({"archive_path": str(bom)})[0] == 200


@pytest.mark.parametrize("kwargs", [
    dict(kind="asr", languages=()),
    dict(kind="asr", languages=("aa",), directions=[("aa", "bb")]),
    dict(kind="mt"),
    dict(kind="mt", directions=[("aa", "aa")]),
    dict(kind="mt", directions=[("aaa", "bb")]),
    dict(kind="mt", directions=[("aa", "bb")], languages=("aa",)),
    dict(kind="mt", directions=[("aa", "bb")], languages=("aa", "bb", "cc")),
])
def test_kind_specific_rules(router, packs_dir, tmp_path, kwargs):
    assert_rejected(router, packs_dir, make_pack(tmp_path, "pk", "1.0.0", **kwargs))


def test_kind_specific_valid_examples(router, tmp_path):
    for pack in (
        make_pack(tmp_path, "asr-a", "1.0.0", "asr", languages=("aa",), commit_mode="streaming"),
        make_pack(tmp_path, "mt-a", "1.0.0", "mt", directions=[("aa", "bb"), ("bb", "aa")], glossary=True),
    ):
        assert import_ok(router, pack)


def test_asr_without_commit_mode_rejected(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "asr-a", "1.0.0", "asr", languages=("aa",), mutate=put("commit_mode", None))
    assert_rejected(router, packs_dir, pack)


# ----------------------------------------------------------------------------- an toàn giải nén
@pytest.mark.parametrize("name", [
    "vad-a-1.0.0/../x", "/x", "C:/x", "vad-a-1.0.0\\a", "vad-a-1.0.0/a:b", "vad-a-1.0.0//x", "vad-a-1.0.0/./x",
    "vad-a-1.0.0/CON.txt", "vad-a-1.0.0/nul", "vad-a-1.0.0/trailing.", "vad-a-1.0.0/t\u00ean.bin",
])
def test_zip_slip_and_hostile_names(router, packs_dir, tmp_path, name):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", extra=[(name, b"x")])
    assert_rejected(router, packs_dir, pack)
    assert not (tmp_path / "x").exists() and not (packs_dir.parent / "x").exists()


def test_case_insensitive_duplicate_names(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", extra=[("vad-a-1.0.0/MODEL.BIN", b"y")])
    assert_rejected(router, packs_dir, pack)


def test_symbolic_link_entry(router, packs_dir, tmp_path):
    link = zipfile.ZipInfo("vad-a-1.0.0/link")
    link.create_system = 3
    link.external_attr = SYMLINK_ATTR
    assert_rejected(router, packs_dir, make_pack(tmp_path, "vad-a", "1.0.0", "vad", extra=[link]))


def test_directory_entry(router, packs_dir, tmp_path):
    # E-002b (F2): đổi từ "bị từ chối" sang "được bỏ qua" — zip thật (Explorer, 7-Zip, zip -r) có mục thư mục.
    import_ok(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad", extra=[("vad-a-1.0.0/dir/", b"")]))
    assert not (packs_dir / "vad-a" / "dir").exists()


def test_zip_bomb_by_compression_ratio(router, packs_dir, tmp_path):
    big = b"\0" * (3 * 1024 * 1024)
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", contents={"zeros.bin": big, "LICENSE.txt": b"l"})
    assert "ratio" in assert_rejected(router, packs_dir, pack)["message"]


def test_size_limits_are_judged_on_real_bytes(packs_dir, tmp_path):
    big = b"\0" * (3 * 1024 * 1024)
    _, router, _ = make_stack(packs_dir, max_file_mb=1, max_compression_ratio=10**9)
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", contents={"zeros.bin": big, "LICENSE.txt": b"l"})
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert (label, body["code"]) == (422, "ERR_PACK_INVALID") and "larger" in body["message"]
    assert staging_is_clean(packs_dir)


def test_total_size_limit(packs_dir, tmp_path):
    data = {f"f{i}.bin": bytes([i]) * 700_000 for i in range(3)} | {"LICENSE.txt": b"l"}
    _, router, _ = make_stack(packs_dir, max_total_uncompressed_mb=1, max_compression_ratio=10**9)
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", contents=data)
    assert router.import_pack_http({"archive_path": str(pack.path)})[0] == 422
    assert staging_is_clean(packs_dir)


def test_too_many_entries(router, packs_dir, tmp_path):
    data = {f"f{i}.txt": b"x" for i in range(200)} | {"LICENSE.txt": b"l"}
    assert_rejected(router, packs_dir, make_pack(tmp_path, "vad-a", "1.0.0", "vad", contents=data))


def test_corrupt_member_crc(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", contents={"m.bin": b"A" * 200, "LICENSE.txt": b"l"})
    raw = bytearray(pack.path.read_bytes())
    raw[60] ^= 0xFF  # một byte trong tiêu đề hoặc dữ liệu nén của thành viên đầu tiên
    pack.path.write_bytes(bytes(raw))
    before = tree(packs_dir)
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 422 and body["code"] == "ERR_PACK_INVALID"
    assert tree(packs_dir) == before and staging_is_clean(packs_dir)


# ----------------------------------------------------------------------------- nguyên tử
class RenameFails(PackFiles):
    def __init__(self, packs_dir: Path) -> None:
        self._packs = Path(packs_dir)

    def rename_dir(self, source, target):
        # bước đưa bản mới (từ .staging/<uuid>, không phải .old) vào thư mục thật
        if Path(target).parent == self._packs and not str(source).endswith(".old"):
            raise PermissionError(5, "access denied (simulated antivirus lock)")
        super().rename_dir(source, target)


def test_rename_failure_keeps_old_version_and_cleans_staging(packs_dir, tmp_path):
    _, first_router, _ = make_stack(packs_dir)
    first_router.import_pack_http({"archive_path": str(make_pack(tmp_path, "vad-a", "1.0.0", "vad").path)})
    before = tree(packs_dir)
    _, router, _ = make_stack(packs_dir, files=RenameFails(packs_dir), rename_retries=2)
    newer = make_pack(tmp_path, "vad-a", "2.0.0", "vad", contents={"other.bin": b"o", "LICENSE.txt": b"l"})
    label, body = router.import_pack_http({"archive_path": str(newer.path)})
    assert (label, body["code"]) == (500, "ERR_INTERNAL")
    assert tree(packs_dir) == before
    assert staging_is_clean(packs_dir)
    (item,) = router.list_installed_http()[1]
    assert item["version"] == "1.0.0"


def test_rename_is_retried(packs_dir, tmp_path):
    calls = {"n": 0}

    class Flaky(PackFiles):
        def rename_dir(self, source, target):
            calls["n"] += 1
            if calls["n"] < 3:
                raise PermissionError(5, "busy")
            super().rename_dir(source, target)

    _, router, _ = make_stack(packs_dir, files=Flaky(), rename_retries=5)
    assert router.import_pack_http({"archive_path": str(make_pack(tmp_path, "vad-a", "1.0.0", "vad").path)})[0] == 200
    assert calls["n"] == 3


def test_nothing_is_written_to_the_real_pack_dir_before_checks_finish(packs_dir, tmp_path):
    seen = []

    class Spy(PackFiles):
        def open_writer(self, path):
            seen.append(Path(path))
            return super().open_writer(path)

    _, router, _ = make_stack(packs_dir, files=Spy())
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", tamper={"model.bin": b"wrong"})
    assert router.import_pack_http({"archive_path": str(pack.path)})[0] == 422
    assert seen and all((packs_dir / ".staging") in p.parents for p in seen)
    assert not (packs_dir / "vad-a").exists()


def test_initialize_cleans_leftover_staging(packs_dir, tmp_path):
    _, first_router, _ = make_stack(packs_dir)
    first_router.import_pack_http({"archive_path": str(make_pack(tmp_path, "vad-a", "1.0.0", "vad").path)})
    staging = packs_dir / ".staging"
    (staging / "deadbeef" / "sub").mkdir(parents=True)
    (staging / "deadbeef" / "sub" / "x").write_text("half")
    (staging / "cafe.upload.zip").write_bytes(b"x")
    (staging / "vad-a.0123abcd.old").mkdir()
    (staging / "lost-pack.0123abcd.old").mkdir()
    (staging / "lost-pack.0123abcd.old" / "manifest.json").write_text("{}")
    make_stack(packs_dir)
    assert staging_is_clean(packs_dir)
    assert (packs_dir / "vad-a" / "model.bin").is_file()
    assert (packs_dir / "lost-pack").is_dir()  # bản cũ mồ côi được khôi phục vì thư mục thật không tồn tại


def test_manifest_cannot_smuggle_a_parent_path_that_the_zip_also_contains(router, packs_dir, tmp_path):
    """Manifest và zip cùng khai '../evil.bin' (hash đúng): vẫn phải bị từ chối, không có tệp nào thoát khỏi staging."""
    from mp_support import sha

    contents = {"../evil.bin": b"escape", "LICENSE.txt": b"l"}
    manifest = make_manifest("vad-a", "1.0.0", "vad", contents)
    path = tmp_path / "evil.zip"
    write_zip(path, manifest, contents, root="vad-a-1.0.0")
    assert_rejected(router, packs_dir, Raw(path))
    assert not (packs_dir / "evil.bin").exists() and not (packs_dir / ".staging" / "evil.bin").exists()
    assert sha(b"escape")  # chỉ để dùng chung hàm băm với mp_support
