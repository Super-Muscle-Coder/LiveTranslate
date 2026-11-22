from __future__ import annotations

import pytest

from mp_support import make_pack


def install(router, pack):
    label, body = router.import_pack_http({"archive_path": str(pack.path)})
    assert label == 200, body


def base_packs(router, tmp_path, **mt):
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "asr-aa", "1.0.0", "asr", languages=("aa",), commit_mode="streaming"))


def mt_pack(tmp_path, pack_id, directions, **kw):
    return make_pack(tmp_path, pack_id, "1.0.0", "mt", directions=directions, glossary=True, **kw)


def query(a, b):
    return {"source_lang": a, "target_lang": b}


def test_direct_route_and_every_field(router, packs_dir, tmp_path):
    base_packs(router, tmp_path)
    install(router, mt_pack(tmp_path, "mt-a", [("aa", "bb"), ("bb", "aa")]))
    label, route = router.resolve_route(query("aa", "bb"))
    assert label == 200
    assert list(route) == ["direction", "pivot_used", "vad_pack", "asr_pack", "punct_pack", "mt_hops"]
    assert route["direction"] == query("aa", "bb") and route["pivot_used"] is False
    assert route["vad_pack"]["pack_id"] == "vad-one" and route["asr_pack"]["pack_id"] == "asr-aa"
    (hop,) = route["mt_hops"]
    assert list(hop) == ["hop_direction", "pack"] and hop["hop_direction"] == query("aa", "bb")
    info = hop["pack"]
    assert list(info) == ["pack_id", "version", "kind", "engine_type", "directions", "languages", "commit_mode",
                          "needs_punctuation", "recommended_threads", "files_dir", "glossary_file"]
    assert info["files_dir"] == str((packs_dir / "mt-a").resolve())
    assert info["glossary_file"] == str((packs_dir / "mt-a" / "glossary.json").resolve())
    assert info["kind"] == "mt" and info["commit_mode"] is None and info["recommended_threads"] == 2
    asr = route["asr_pack"]
    assert asr["commit_mode"] == "streaming" and asr["glossary_file"] is None and asr["directions"] == []
    assert asr["languages"] == ["aa"]


def test_route_through_the_pivot_language(router, tmp_path):
    base_packs(router, tmp_path)
    install(router, mt_pack(tmp_path, "mt-in", [("aa", "en")]))
    install(router, mt_pack(tmp_path, "mt-out", [("en", "bb")]))
    _, route = router.resolve_route(query("aa", "bb"))
    assert route["pivot_used"] is True
    assert [h["hop_direction"] for h in route["mt_hops"]] == [query("aa", "en"), query("en", "bb")]
    assert [h["pack"]["pack_id"] for h in route["mt_hops"]] == ["mt-in", "mt-out"]


def test_direct_route_beats_pivot(router, tmp_path):
    base_packs(router, tmp_path)
    install(router, mt_pack(tmp_path, "mt-in", [("aa", "en")]))
    install(router, mt_pack(tmp_path, "mt-out", [("en", "bb")]))
    install(router, mt_pack(tmp_path, "mt-direct", [("aa", "bb")]))
    _, route = router.resolve_route(query("aa", "bb"))
    assert route["pivot_used"] is False and len(route["mt_hops"]) == 1


def test_subtitle_only_needs_no_translation_pack(router, tmp_path):
    base_packs(router, tmp_path)
    label, route = router.resolve_route(query("aa", "aa"))
    assert label == 200 and route["mt_hops"] == [] and route["pivot_used"] is False


def test_missing_translation_hop_is_404(router, tmp_path):
    base_packs(router, tmp_path)
    install(router, mt_pack(tmp_path, "mt-in", [("aa", "en")]))
    label, body = router.resolve_route(query("aa", "bb"))
    assert (label, body["code"]) == (404, "ERR_PACK_MISSING") and "mt" in body["details"]


def test_pivot_is_not_used_when_an_end_is_the_pivot(router, tmp_path):
    base_packs(router, tmp_path)
    install(router, mt_pack(tmp_path, "mt-x", [("aa", "bb")]))
    assert router.resolve_route(query("aa", "en"))[0] == 404


def test_missing_vad_and_asr(router, tmp_path):
    label, body = router.resolve_route(query("aa", "aa"))
    assert (label, body["code"]) == (404, "ERR_PACK_MISSING") and "vad" in body["details"]
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    label, body = router.resolve_route(query("aa", "aa"))
    assert (label, body["code"]) == (404, "ERR_PACK_MISSING") and "asr" in body["details"]
    install(router, make_pack(tmp_path, "asr-aa", "1.0.0", "asr", languages=("aa",)))
    assert router.resolve_route(query("aa", "aa"))[0] == 200
    assert router.resolve_route(query("bb", "bb"))[0] == 404


def test_pack_excluded_for_old_engine_gives_422(packs_dir, tmp_path):
    from mp_support import make_stack

    # Gói nhập khi engine mới đủ; sau đó engine bị "hạ" bằng cách dựng lại workflow với engine_version thấp hơn.
    _, router, _ = make_stack(packs_dir)
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad", min_engine_version="0.1.0"))
    install(router, make_pack(tmp_path, "asr-aa", "1.0.0", "asr", languages=("aa",)))
    import tomllib

    from mp_support import ENGINE_DIR
    from workflows.manage_packs.adapters import PackFiles, ZipOpener
    from workflows.manage_packs.entities import ManagePacksConfig
    from workflows.manage_packs.routers import ManagePacksRouter
    from workflows.manage_packs.services import ManagePacksService
    from mp_support import QuickClock

    with open(ENGINE_DIR / "workflows" / "manage_packs" / "configs.toml", "rb") as f:
        raw = tomllib.load(f)
    older = ManagePacksConfig.from_toml(str(packs_dir), "0.0.9", raw)
    old_router = ManagePacksRouter(ManagePacksService(older, PackFiles(), ZipOpener(), QuickClock(), None), older)
    label, body = old_router.resolve_route(query("aa", "aa"))
    assert (label, body["code"]) == (422, "ERR_PACK_INVALID") and "vad-one" in body["details"]
    assert "older" in body["details"]


def test_pack_with_failed_hash_is_excluded_with_422(router, packs_dir, tmp_path):
    base_packs(router, tmp_path)
    (packs_dir / "asr-aa" / "model.bin").write_bytes(b"corrupted")
    assert router.resolve_route(query("aa", "aa"))[0] == 200  # chưa kiểm lại: chưa biết hỏng
    router.verify_installed()
    label, body = router.resolve_route(query("aa", "aa"))
    assert (label, body["code"]) == (422, "ERR_PACK_INVALID") and "asr-aa" in body["details"]
    assert "integrity" in body["details"]


def test_failed_translation_pack_gives_422_not_404(router, packs_dir, tmp_path):
    base_packs(router, tmp_path)
    install(router, mt_pack(tmp_path, "mt-a", [("aa", "bb")]))
    (packs_dir / "mt-a" / "model.bin").write_bytes(b"corrupted")
    router.verify_installed()
    assert router.resolve_route(query("aa", "bb"))[0] == 422


def test_removed_pack_disappears_from_routes(router, tmp_path):
    base_packs(router, tmp_path)
    router.remove_pack({"pack_id": "asr-aa"})
    assert router.resolve_route(query("aa", "aa"))[0] == 404


def test_tie_break_is_provisional_and_locked(router, tmp_path):
    """Quy tắc chọn tạm (plan D14): min_tier thấp hơn trước, rồi pack_id, rồi version cao hơn."""
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "asr-b", "1.0.0", "asr", languages=("aa",), min_tier="recommended"))
    install(router, make_pack(tmp_path, "asr-z", "1.0.0", "asr", languages=("aa",), min_tier="minimum"))
    assert router.resolve_route(query("aa", "aa"))[1]["asr_pack"]["pack_id"] == "asr-z"
    install(router, make_pack(tmp_path, "asr-a", "1.0.0", "asr", languages=("aa",), min_tier="minimum"))
    assert router.resolve_route(query("aa", "aa"))[1]["asr_pack"]["pack_id"] == "asr-a"
    install(router, make_pack(tmp_path, "asr-0", "1.0.0", "asr", languages=("aa",), min_tier="below_minimum"))
    assert router.resolve_route(query("aa", "aa"))[1]["asr_pack"]["pack_id"] == "asr-0"


def test_asr_must_hear_the_source_language(router, tmp_path):
    install(router, make_pack(tmp_path, "vad-one", "1.0.0", "vad"))
    install(router, make_pack(tmp_path, "asr-bb", "1.0.0", "asr", languages=("bb",)))
    install(router, make_pack(tmp_path, "asr-aa", "1.0.0", "asr", languages=("aa", "cc")))
    assert router.resolve_route(query("cc", "cc"))[1]["asr_pack"]["pack_id"] == "asr-aa"
    assert router.resolve_route(query("bb", "bb"))[1]["asr_pack"]["pack_id"] == "asr-bb"


@pytest.mark.parametrize("bad", [None, {}, {"source_lang": "aa"}, {"source_lang": "aa", "target_lang": "bb", "x": 1},
                                 {"source_lang": "AA", "target_lang": "bb"}, {"source_lang": 1, "target_lang": "bb"},
                                 {"source_lang": "aaa", "target_lang": "bb"}, "aa-bb"])
def test_malformed_query_is_a_programming_error(router, bad):
    with pytest.raises(ValueError):
        router.resolve_route(bad)


def test_resolve_does_not_scan_the_disk(router, packs_dir, tmp_path):
    base_packs(router, tmp_path)
    (packs_dir / "late-pack").mkdir()  # tạo sau khi nạp: không ảnh hưởng vì đọc từ bộ nhớ đệm
    assert router.resolve_route(query("aa", "aa"))[0] == 200
