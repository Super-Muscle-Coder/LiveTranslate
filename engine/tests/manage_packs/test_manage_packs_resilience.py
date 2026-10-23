"""E-002b: F1 (gói đã gỡ không sống lại), F2 (mục thư mục trong zip), khóa các phép cắn sống sót."""
from __future__ import annotations

import dataclasses
import json
import zipfile
from pathlib import Path

import pytest

from mp_support import (
    SYMLINK_ATTR, QuickClock, load_config, make_manifest, make_pack, make_stack, staging_is_clean, tree,
)
from workflows.manage_packs.adapters import PackFiles, ZipOpener
from workflows.manage_packs.entities import PackInvalidError, ZipEntryInfo
from workflows.manage_packs.services import ManagePacksService, ManifestValidator


def install(router, pack) -> dict:
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 200, body
    return body


def staging_names(packs_dir: Path) -> list[str]:
    staging = packs_dir / ".staging"
    return sorted(p.name for p in staging.iterdir()) if staging.exists() else []


class StagingRemoveFails(PackFiles):
    """remove_tree thất bại trên mọi mục gỡ/bản cũ trong .staging (antivirus giữ handle)."""

    def __init__(self) -> None:
        self.armed = True

    def remove_tree(self, path):
        p = Path(path)
        if self.armed and p.parent.name == ".staging" and p.name.endswith((".old", ".removed")):
            raise PermissionError(5, "access denied (simulated antivirus lock)")
        super().remove_tree(path)


# ----------------------------------------------------------------------------- F1
def test_removed_pack_stays_removed_after_restart(packs_dir, tmp_path, capsys):
    files = StagingRemoveFails()
    _, router, _ = make_stack(packs_dir, files=files)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "vad-b", "1.0.0", "vad"))
    assert router.remove_pack({"pack_id": "vad-a"}) == (200, None)
    assert [p["pack_id"] for p in router.list_installed_http()[1]] == ["vad-b"]
    leftovers = staging_names(packs_dir)
    assert len(leftovers) == 1 and leftovers[0].startswith("vad-a.") and leftovers[0].endswith(".removed")
    assert capsys.readouterr().err.count("\n") == 1  # một cảnh báo cho một lỗi

    files.armed = False
    _, router2, _ = make_stack(packs_dir, files=files)
    assert [p["pack_id"] for p in router2.list_installed_http()[1]] == ["vad-b"]
    assert not (packs_dir / "vad-a").exists()
    assert staging_is_clean(packs_dir)  # lần khởi tạo xóa được thì dọn


def test_removed_leftover_that_cannot_be_deleted_does_not_break_startup(packs_dir, tmp_path, capsys):
    files = StagingRemoveFails()
    _, router, _ = make_stack(packs_dir, files=files)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    router.remove_pack({"pack_id": "vad-a"})
    capsys.readouterr()
    _, router2, _ = make_stack(packs_dir, files=files)  # vẫn lỗi ở lần khởi tạo sau: không ném
    assert router2.list_installed_http() == (200, [])
    assert not (packs_dir / "vad-a").exists()
    assert capsys.readouterr().err.count("\n") >= 1
    files.armed = False
    _, router3, _ = make_stack(packs_dir, files=files)  # khi xóa được thì lần sau dọn sạch
    assert router3.list_installed_http() == (200, [])
    assert staging_is_clean(packs_dir)


def test_remove_rename_failure_keeps_pack(packs_dir, tmp_path):
    class RenameFails(PackFiles):
        def rename_dir(self, source, target):
            if str(target).endswith(".removed"):
                raise PermissionError(5, "access denied (simulated antivirus lock)")
            super().rename_dir(source, target)

    _, first, _ = make_stack(packs_dir)
    install(first, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    before = tree(packs_dir)
    _, router, _ = make_stack(packs_dir, files=RenameFails(), rename_retries=2)
    label, body = router.remove_pack({"pack_id": "vad-a"})
    assert (label, body["code"]) == (500, "ERR_INTERNAL")
    assert tree(packs_dir) == before and staging_is_clean(packs_dir)
    assert [p["pack_id"] for p in router.list_installed_http()[1]] == ["vad-a"]


def test_orphan_old_is_still_restored_but_removed_never(packs_dir, tmp_path):
    _, router, _ = make_stack(packs_dir)
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "vad-b", "1.0.0", "vad"))
    staging = packs_dir / ".staging"
    staging.mkdir(exist_ok=True)
    # nhập thay thế bị ngắt: bản cũ nằm ở .old, thư mục thật chưa có
    (packs_dir / "vad-a").rename(staging / "vad-a.0123abcd.old")
    # gỡ bị ngắt: nằm ở .removed, không được quay lại
    (packs_dir / "vad-b").rename(staging / "vad-b.0123abcd.removed")
    _, router2, _ = make_stack(packs_dir)
    assert [p["pack_id"] for p in router2.list_installed_http()[1]] == ["vad-a"]
    assert staging_is_clean(packs_dir)


def test_removed_suffix_is_a_config_value():
    config = load_config(Path("unused"))
    assert config.removed_suffix == ".removed" and config.removed_suffix != config.old_suffix


# ----------------------------------------------------------------------------- F2
def test_zip_with_directory_entries_installs_like_one_without(packs_dir, tmp_path):
    _, router, _ = make_stack(packs_dir)
    plain = install(router, make_pack(tmp_path / "a", "vad-a", "1.0.0", "vad"))
    with_dirs = install(router, make_pack(tmp_path / "b", "vad-a", "1.0.0", "vad", dir_entries=True))
    assert with_dirs["files_verified"] == plain["files_verified"] == 3
    assert with_dirs == {**plain, "replaced_version": "1.0.0"}
    assert (packs_dir / "vad-a" / "sub" / "extra.dat").read_bytes() == b"extra"
    assert staging_is_clean(packs_dir)


def test_empty_directory_entry_is_not_created_on_disk(packs_dir, tmp_path):
    _, router, _ = make_stack(packs_dir)
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", dir_entries=True, extra=[("vad-a-1.0.0/empty/", b"")])
    install(router, pack)
    assert not (packs_dir / "vad-a" / "empty").exists()
    assert sorted(tree(packs_dir)) == ["vad-a", "vad-a/LICENSE.txt", "vad-a/manifest.json", "vad-a/model.bin",
                                       "vad-a/sub", "vad-a/sub/extra.dat"]


def reject(router, packs_dir, pack):
    before = tree(packs_dir)
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert (label, body["code"]) == (422, "ERR_PACK_INVALID"), body
    assert tree(packs_dir) == before and staging_is_clean(packs_dir)
    return body


@pytest.mark.parametrize("name", [
    "vad-a-1.0.0/../x/",      # zip-slip bằng mục thư mục
    "vad-a-1.0.0/a/../../x/",
    "/abs/",
    "vad-a-1.0.0//x/",
    "vad-a-1.0.0/CON/",
    "vad-a-1.0.0/tên/",
    "other-root/",             # nằm ngoài thư mục gốc (thư mục gốc thứ hai)
    "__MACOSX/",               # không được miễn trừ
    "vad-a-1.0.0/model.bin/",  # trùng tên với tệp
    "vad-a-1.0.0/MODEL.BIN/",  # trùng tên với tệp, không phân biệt hoa/thường
])
def test_hostile_directory_entries_are_rejected(router, packs_dir, tmp_path, name):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", dir_entries=True, extra=[(name, b"")])
    reject(router, packs_dir, pack)
    assert not (tmp_path / "x").exists() and not (packs_dir.parent / "x").exists()


def test_macosx_junk_files_are_not_exempt(router, packs_dir, tmp_path):
    for name in ("__MACOSX/vad-a-1.0.0/._model.bin", "vad-a-1.0.0/.DS_Store", "vad-a-1.0.0/Thumbs.db"):
        reject(router, packs_dir, make_pack(tmp_path, "vad-a", "1.0.0", "vad", dir_entries=True, extra=[(name, b"x")]))


class TamperedOpener(ZipOpener):
    """Mở zip thật nhưng sửa thông tin mục (thay cho việc tự dựng byte zip sai chuẩn)."""

    def __init__(self, **changes_by_name) -> None:
        self._changes = changes_by_name

    def open(self, path):
        source = super().open(path)
        original = source.entries
        changes = self._changes

        def entries():
            return [dataclasses.replace(e, **changes[e.name]) if e.name in changes else e for e in original()]

        source.entries = entries
        return source


def stack_with_opener(packs_dir, opener):
    config = load_config(packs_dir)
    service = ManagePacksService(config, PackFiles(), opener, QuickClock(), None)
    from workflows.manage_packs.routers import ManagePacksRouter

    return ManagePacksRouter(service, config)


@pytest.mark.parametrize("change", [
    {"file_size": 5},          # mục thư mục có dữ liệu
    {"encrypted": True},       # mã hóa
    {"is_symlink": True},      # symlink
])
def test_directory_entry_with_data_encryption_or_symlink_is_rejected(packs_dir, tmp_path, change):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", dir_entries=True)
    router = stack_with_opener(packs_dir, TamperedOpener(**{"vad-a-1.0.0/sub/": change}))
    reject(router, packs_dir, pack)


def test_directory_entry_symlink_by_zip_attribute(router, packs_dir, tmp_path):
    link = zipfile.ZipInfo("vad-a-1.0.0/lnk/")
    link.create_system = 3
    link.external_attr = SYMLINK_ATTR
    reject(router, packs_dir, make_pack(tmp_path, "vad-a", "1.0.0", "vad", dir_entries=True, extra=[link]))


def test_max_entries_counts_directory_entries(packs_dir, tmp_path):
    # 3 tệp + manifest = 4 mục; có mục thư mục: gốc + sub = 6
    _, router, _ = make_stack(packs_dir, max_entries=5)
    reject(router, packs_dir, make_pack(tmp_path / "a", "vad-a", "1.0.0", "vad", dir_entries=True))
    install(router, make_pack(tmp_path / "b", "vad-a", "1.0.0", "vad"))


def test_import_pack_subprocess_with_directory_entries(run_main, data_root, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", dir_entries=True)
    result = run_main("--mode", "cli", "--data-root", str(data_root), "import-pack", "--archive_path", str(pack.path))
    assert result.returncode == 0, result.stderr
    (line,) = result.stdout.splitlines()
    assert json.loads(line) == {"pack_id": "vad-a", "version": "1.0.0", "replaced_version": None, "files_verified": 3}
    assert (data_root / "packs" / "vad-a" / "sub" / "extra.dat").is_file()


# ----------------------------------------------------------------------------- khóa phép cắn: symlink, casefold
def with_attr(src: Path, name: str, attr: int) -> None:
    """Ghi lại zip, đặt external_attr cho một mục (nội dung giữ nguyên)."""
    out = src.with_suffix(".tmp")
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == name:
                info.create_system = 3
                info.external_attr = attr
            zout.writestr(info, data)
    out.replace(src)


def test_symlink_entry_that_is_otherwise_a_perfect_member(router, packs_dir, tmp_path):
    """Mục symlink được khai đủ trong manifest, hash đúng: chỉ có kiểm symlink mới chặn được."""
    contents = {"model.bin": b"m", "LICENSE.txt": b"l", "link": b"target"}
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad", contents=contents)
    with_attr(pack.path, "vad-a-1.0.0/link", SYMLINK_ATTR)
    assert "symbolic" in reject(router, packs_dir, pack)["message"]


def test_check_entries_rejects_symlink_and_symlink_directory(stack):
    service = stack[0]
    base = dict(file_size=0, compress_size=0, is_dir=False, encrypted=False, is_symlink=False)
    ok = ZipEntryInfo("r/manifest.json", **base)
    for bad in (ZipEntryInfo("r/l", **{**base, "is_symlink": True}),
                ZipEntryInfo("r/d/", **{**base, "is_symlink": True, "is_dir": True})):
        with pytest.raises(PackInvalidError, match="symbolic"):
            service._check_entries([ok, bad])


def test_check_entries_rejects_case_insensitive_duplicates(stack):
    service = stack[0]
    base = dict(file_size=1, compress_size=1, is_dir=False, encrypted=False, is_symlink=False)
    names = ("r/Model.bin", "r/model.BIN")
    with pytest.raises(PackInvalidError, match="duplicate"):
        service._check_entries([ZipEntryInfo(n, **base) for n in names])
    with pytest.raises(PackInvalidError, match="duplicate"):  # tệp và thư mục trùng tên
        service._check_entries([ZipEntryInfo("r/a", **base),
                                ZipEntryInfo("r/A/", **{**base, "is_dir": True, "file_size": 0})])


def test_manifest_validator_rejects_case_insensitive_duplicate_paths(packs_dir):
    validator = ManifestValidator(load_config(packs_dir))
    contents = {"a.bin": b"1", "A.bin": b"2", "LICENSE.txt": b"l"}
    with pytest.raises(PackInvalidError, match="duplicate"):
        validator.validate(make_manifest("vad-a", "1.0.0", "vad", contents))
    contents.pop("A.bin")
    validator.validate(make_manifest("vad-a", "1.0.0", "vad", contents))  # đối chứng: hợp lệ
