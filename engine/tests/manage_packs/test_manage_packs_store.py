from __future__ import annotations

import os

import pytest

from mp_support import make_pack, make_stack, staging_is_clean, tree


def install(router, pack):
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 200, body


def fresh_router(packs_dir, **kwargs):
    return make_stack(packs_dir, **kwargs)[1]


# ----------------------------------------------------------------------------- liệt kê
def test_list_is_sorted_and_bundled_is_always_false(router, tmp_path):
    install(router, make_pack(tmp_path, "zeta", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "alpha", "1.0.0", "mt", directions=[("aa", "bb")]))
    label, body = router.list_installed_http()
    assert label == 200 and [p["pack_id"] for p in body] == ["alpha", "zeta"]
    assert all(p["bundled"] is False for p in body)
    assert router.list_installed_local() == (label, body)
    alpha = body[0]
    assert list(alpha) == ["pack_id", "version", "kind", "languages", "directions", "engine_type", "min_tier",
                           "size_bytes", "integrity", "license_name", "bundled"]
    assert alpha["languages"] == ["aa", "bb"]
    assert alpha["directions"] == [{"source_lang": "aa", "target_lang": "bb"}]
    assert alpha["license_name"] == "Test-License"


def test_size_bytes_is_files_plus_manifest(router, packs_dir, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    install(router, pack)
    expected = sum(len(b) for b in pack.contents.values()) + (packs_dir / "vad-a" / "manifest.json").stat().st_size
    assert router.list_installed_http()[1][0]["size_bytes"] == expected


def test_integrity_is_not_verified_after_restart(packs_dir, tmp_path):
    install(fresh_router(packs_dir), make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    assert fresh_router(packs_dir).list_installed_http()[1][0]["integrity"] == "not_verified"


def test_broken_manifest_is_not_listed_and_not_invented(packs_dir, tmp_path):
    router = fresh_router(packs_dir)
    install(router, make_pack(tmp_path, "good", "1.0.0", "vad"))
    (packs_dir / "bad").mkdir()
    (packs_dir / "bad" / "manifest.json").write_text("{broken")
    (packs_dir / "nomanifest").mkdir()
    (packs_dir / "stray-file.txt").write_text("x")
    router = fresh_router(packs_dir)
    assert [p["pack_id"] for p in router.list_installed_http()[1]] == ["good"]


def test_manifest_with_wrong_pack_id_for_directory_is_broken(packs_dir, tmp_path):
    router = fresh_router(packs_dir)
    install(router, make_pack(tmp_path, "good", "1.0.0", "vad"))
    os.rename(packs_dir / "good", packs_dir / "renamed")
    router = fresh_router(packs_dir)
    assert router.list_installed_http()[1] == []
    report = {r["pack_id"]: r for r in router.verify_installed()[1]}
    assert report["renamed"]["ok"] is False and "directory" in report["renamed"]["reason"]


# ----------------------------------------------------------------------------- kiểm lại
def test_verify_good_pack(router, tmp_path, events):
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    label, body = router.verify_installed()
    assert label == 200
    assert body == [{"pack_id": "vad-a", "ok": True, "files_checked": 3, "files_failed": [], "reason": None}]
    assert list(body[0]) == ["pack_id", "ok", "files_checked", "files_failed", "reason"]
    assert events.items[-1][1:] == ("pack_verified", {**events.items[-1][2]})
    assert events.items[-1][2]["detail"] == "vad-a ok"


def test_verify_detects_one_flipped_byte(router, packs_dir, tmp_path, events):
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    target = packs_dir / "vad-a" / "model.bin"
    data = bytearray(target.read_bytes())
    data[3] ^= 1
    target.write_bytes(bytes(data))
    _, body = router.verify_installed()
    assert body[0]["ok"] is False and body[0]["files_failed"] == ["model.bin"] and body[0]["files_checked"] == 3
    assert body[0]["reason"]
    assert router.list_installed_http()[1][0]["integrity"] == "failed"
    assert events.items[-1][2]["detail"] == "vad-a failed"


def test_verify_detects_missing_file(router, packs_dir, tmp_path):
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    (packs_dir / "vad-a" / "sub" / "extra.dat").unlink()
    _, body = router.verify_installed()
    assert body[0]["files_failed"] == ["sub/extra.dat"]


def test_verify_marks_good_pack_ok_after_restart(packs_dir, tmp_path):
    install(fresh_router(packs_dir), make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    router = fresh_router(packs_dir)
    router.verify_installed()
    assert router.list_installed_http()[1][0]["integrity"] == "ok"


def test_verify_reports_broken_manifest(router, packs_dir, tmp_path):
    install(router, make_pack(tmp_path, "good", "1.0.0", "vad"))
    (packs_dir / "bad").mkdir()
    (packs_dir / "bad" / "manifest.json").write_text("{broken")
    _, body = router.verify_installed()
    assert [r["pack_id"] for r in body] == ["bad", "good"]
    assert body[0]["ok"] is False and body[0]["files_checked"] == 0 and body[0]["reason"]
    assert body[1]["ok"] is True


# ----------------------------------------------------------------------------- giấy phép
def test_licenses(router, packs_dir, tmp_path):
    install(router, make_pack(tmp_path, "b-pack", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "a-pack", "1.0.0", "vad"))
    label, body = router.list_licenses()
    assert label == 200 and [e["pack_id"] for e in body] == ["a-pack", "b-pack"]
    assert list(body[0]) == ["pack_id", "component_name", "license_name", "attribution_text", "license_text",
                             "upstream_url"]
    assert body[0]["component_name"] == "a-pack" and body[0]["license_text"] == "License text. é"
    assert body[0]["attribution_text"] == "Made for tests" and body[0]["upstream_url"] == "https://example.invalid/x"


def test_license_text_is_truncated_and_missing_file_gives_empty_text(packs_dir, tmp_path):
    router = fresh_router(packs_dir, max_license_text_kb=1)
    big = {"model.bin": b"m", "LICENSE.txt": b"x" * 5000}
    install(router, make_pack(tmp_path, "big", "1.0.0", "vad", contents=big))
    install(router, make_pack(tmp_path, "gone", "1.0.0", "vad"))
    (packs_dir / "gone" / "LICENSE.txt").unlink()
    entries = {e["pack_id"]: e for e in router.list_licenses()[1]}
    assert entries["big"]["license_text"] == "x" * 1024 + "\n[truncated]"
    assert entries["gone"]["license_text"] == ""


# ----------------------------------------------------------------------------- gỡ
def test_remove_pack(router, packs_dir, tmp_path, events):
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "vad-b", "1.0.0", "vad"))
    assert router.remove_pack({"pack_id": "vad-a"}) == (200, None)
    assert not (packs_dir / "vad-a").exists() and (packs_dir / "vad-b").is_dir()
    assert [p["pack_id"] for p in router.list_installed_http()[1]] == ["vad-b"]
    assert staging_is_clean(packs_dir)
    assert events.items[-1][1] == "pack_removed" and events.items[-1][2]["detail"] == "vad-a"


def test_remove_missing_is_404_and_never_409(router):
    label, body = router.remove_pack({"pack_id": "nope"})
    assert (label, body["code"]) == (404, "ERR_NOT_FOUND")


@pytest.mark.parametrize("order", [{}, {"pack_id": "a", "x": 1}, {"pack_id": ""}, {"pack_id": "../x"},
                                   {"pack_id": "A"}, {"pack_id": 3}, {"pack_id": ".staging"}, None, "a"])
def test_remove_validation(router, packs_dir, tmp_path, order):
    install(router, make_pack(tmp_path, "vad-a", "1.0.0", "vad"))
    before = tree(packs_dir)
    label, body = router.remove_pack(order)
    assert (label, body["code"]) == (400, "ERR_VALIDATION")
    assert tree(packs_dir) == before


def test_remove_then_import_again(router, tmp_path):
    pack = make_pack(tmp_path, "vad-a", "1.0.0", "vad")
    install(router, pack)
    router.remove_pack({"pack_id": "vad-a"})
    assert router.import_pack_http({"archive_path": str(pack.path)})[1]["replaced_version"] is None
